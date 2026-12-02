"""Run the guild adventurers through their own campaigns."""

from functools import cache
from itertools import chain
from math import cos, dist, sin, tau
from random import Random

from .campaign_map import (
    ARRIVALS, GUILD_INTERIOR, GUILD_PLACES, PLACES, POSITIONS, SAFE_ZONES, SURFACE, UNDERGROUND, VISITS,
)
from .equipment import GEAR_CONTENT, ammunition_for
from .inventory import GEAR, add, count, gear_allowed, remove
from .progression import (CLASSES, MASTERY_THRESHOLDS, PREFERRED_SKILLS, SPELL_LESSONS, allocate_aptitudes,
                          class_combat_abilities, next_level_xp, preferred_adventurer_class)
from .terrain import ENCOUNTERS, TOWN_BUILDINGS
from .world import RECOVERY_DESTINATION, RECOVERY_TICKS, TICK_SECONDS


BOARD = "guild_board"
HISTORY_LIMIT = 128
WAIT_RANGE = (260, 520)
GUILD_WAIT_CYCLE = int(26 / TICK_SECONDS)
GUILD_WAIT_STOPS = ("guild_reception", "guild_training", "guild_office")
# Keep the notice board's front edge open. The tavern's offsets are in its front aisle.
BOARD_STANDING = ((-1.13, .55), (-.80, 1.87), (.62, 1.72), (1.46, .46), (2.65, 1.32),
                  (6.1, 0), (6.3, 1.6), (6.6, 3.4))
RECEPTION_STANDING = ((-.75, 1), (.75, 1), (0, 2), (-2, 1), (-1.25, 2.25),
                      (.75, 3), (-.5, 3.25), (-2.5, 2.25))
TAVERN_STANDING = ((-1.0, -2.65), (-.70, -3.90), (-.85, -1.35), (1.9, -3.45), (.48, -1.13),
                   (-2.2, -3.6), (1.8, -2.05), (3.3, -3.5))
# The market has fixed vendor posts and a narrow approach from the square.
MARKET_STANDING = ((2.15, 0), (-2.728, -1.575), (0, -3.15), (-4.1, 0), (-2.05, -3.551),
                   (2.0, -2.25), (4.0, -1.0), (1.75, -4.5))
# Door-local visitor positions, in front of service furniture and outside the doorway.
OFFICE_STANDING = {
    "town_hall": ((-.92, -2.1), (.86, -2.1), (-2.10, -2.1), (2.10, -1.55), (-3.28, -2.1)),
    "temple": ((-1.04, -2.10), (1.28, -1.67), (-2.25, -2.10), (2.52, -1.67)),
    "smithy": ((-.98, -2.10), (1.17, -1.54), (-2.19, -2.1), (2.39, -1.54)),
    "hospital": ((-.61, -2.70), (.91, -1.85), (-1.83, -2.45), (2.15, -1.67)),
    "ferry": ((-1.03, -1.72), (1.05, -1.56), (-1.75, -2.75)),
    "quarry_office": ((-1.04, -1.72), (1.05, -1.53), (-2.25, -1.72), (2.26, -1.53)),
}
PATRONS = {"party_taya": "Хранительнице звёзд", "party_klim": "Тихой Свече",
           "party_vara": "Кузнецу грома", "party_miron": "Стражу рассвета", "party_lada": "Покровительнице троп",
           "party_neveya": "Тихой Свече", "party_velmir": "Хранительнице звёзд", "party_zlata": "Стражу рассвета"}
PATRON_NAMES = {
    "Хранительнице звёзд": "Хранительница звёзд", "Тихой Свече": "Тихая Свеча",
    "Кузнецу грома": "Кузнец грома", "Стражу рассвета": "Страж рассвета",
    "Покровительнице троп": "Покровительница троп",
}


def next_outing_tick(seed, member, tick, trips=0):
    rng = Random(f"solo-duty:{seed}:{member}:{trips}")
    return tick + rng.randrange(*WAIT_RANGE)


def _start(campaign, member, adventurer, stock):
    from .campaign import LESSONS

    seed = Random(f"solo-campaign:{campaign.seed}:{member}").getrandbits(63)
    solo = type(campaign)(seed, solo_adventurer=True)
    solo._surface_host, solo._surface_actor = campaign, member
    solo.world.phase_clock = campaign.world
    if shared := getattr(campaign, "shared_world", None):
        solo.shared_world, solo.shared_actor_id = shared, member
        solo._surface_host = shared.host
        solo.world.phase_clock = shared.phase
    solo.minds["hero"] = campaign.minds[member]
    solo.location = BOARD
    hero = solo.world.hero
    hero.specialization = preferred_adventurer_class(solo.minds["hero"], adventurer.specialization)
    hero.level = stock["level"]
    hero.hp = hero.max_hp = 100 + 5 * (hero.level - 1)
    if adventurer.starting_level > 1:
        hero.specialization = adventurer.specialization
        profile = CLASSES[hero.specialization]
        mind = solo.minds["hero"]
        mind.preferences.setdefault(PREFERRED_SKILLS[profile.ability], 80)
        hero.aptitudes = allocate_aptitudes(mind, hero.level, focus=profile.aptitude)
        hero.guild_training = len(LESSONS)
        lessons = SPELL_LESSONS.get(hero.specialization, ())
        hero.learned_spells = [lesson.id for lesson in lessons]
        rank = adventurer.starting_level // 20
        hero.skill_experience = dict.fromkeys(
            (profile.ability, *(lesson.action for lesson in lessons)), MASTERY_THRESHOLDS[rank - 1])
        solo.practiced_abilities.update(class_combat_abilities(hero))
    else:
        hero.aptitudes = allocate_aptitudes(solo.minds["hero"], hero.level)
    for item in adventurer.equipment.values():
        item = GEAR_CONTENT["adventurers"].get(item, item)
        if item in GEAR and gear_allowed(item, hero.specialization):
            solo._equip_upgrade(item, rarity=adventurer.starting_rarity)
    if hero.specialization == "class_hunter":
        ammunition = ammunition_for(solo.equipment["main_hand"])
        solo.ammunition[ammunition or "arrow"] = 8
        if ammunition is None:
            solo._equip_upgrade(GEAR_CONTENT["adventurers"]["hunter_fallback"])
    for stack in solo.backpack:
        solo._forget_item(stack.uid)
    solo.backpack.clear()
    hero.potions = 0
    return solo


def independent_campaign(campaign, member, adventurer):
    if member not in campaign.solo_worlds:
        stock = campaign.adventurer_stock[member]
        campaign.solo_worlds[member] = _start(campaign, member, adventurer, stock)
    return campaign.solo_worlds[member]


def end_hire(campaign, member, adventurer):
    solo = independent_campaign(campaign, member, adventurer)
    stock = campaign.adventurer_stock[member]
    if solo.world.hero.hp <= 0:
        solo.location = RECOVERY_DESTINATION
        solo.world.recovery_end_tick = solo.world.tick + RECOVERY_TICKS
        stock["outing"], stock["return_to_board"] = True, True
        return
    solo.location = campaign.location
    solo.travel = None
    solo.pastime = None
    stock["return_to_board"] = True


def _load_earnings(solo, stock):
    hero = solo.world.hero
    if hero.level != stock["level"]:
        hero.max_hp += 5 * (stock["level"] - hero.level)
    hero.gold, hero.level, hero.xp = stock["gold"], stock["level"], stock.get("level_xp", 0)
    existing = count(solo.backpack, "potion")
    for _ in range(existing - stock["potions"]):
        remove(solo.backpack, "potion")
    for _ in range(stock["potions"] - existing):
        if not add(solo.backpack, "potion"):
            break
    hero.potions = count(solo.backpack, "potion")
    for item, qualities in tuple(stock.get("loot", {}).items()):
        for rarity, quantity in tuple(qualities.items()):
            stored = 0
            for _ in range(quantity):
                if not solo._add_pack_item(item, rarity=rarity if item in GEAR else None, acquisition="loot"):
                    break
                stored += 1
            if stored == quantity:
                del qualities[rarity]
            else:
                qualities[rarity] -= stored
        if not qualities:
            del stock["loot"][item]


def _record_progress(campaign, member, solo, stock, previous, level, xp, potions):
    hero = solo.world.hero
    stock["level"], stock["level_xp"], stock["gold"] = hero.level, hero.xp, hero.gold
    stock["potions"] += count(solo.backpack, "potion") - potions
    gained = hero.xp - xp + sum(next_level_xp(rank) for rank in range(level, hero.level))
    stock["xp"] += max(0, gained)
    for event in solo.world.events[max(0, previous - solo.world.event_offset):]:
        details = event.details
        if event.kind in ("quest_accepted", "local_quest_accepted"):
            campaign.world.record("adventurer_solo_accepted", member, target=details["target"],
                                  quest_level=details["level"], level=level, quest_id=details["quest_id"])
        elif event.kind in ("quest_reward", "local_quest_reward"):
            campaign.world.record("adventurer_solo_reward", member, target=details["target"],
                                  xp=details["xp"], gold=details["gold"], level=hero.level, quest_id=details["quest_id"])
        elif event.kind == "victory":
            campaign.world.record("adventurer_solo_victory", member, enemy=details["enemy"].split("-", 1)[0],
                                  location=solo.location)
        elif event.kind == "defeat":
            campaign.world.record("adventurer_solo_defeat", member, lost_gold=details["lost_gold"])
        elif event.kind == "combat_practice":
            campaign.world.record("adventurer_solo_practice", member, **details)
        elif event.kind == "prayer":
            campaign.world.record("adventurer_solo_prayer", member, patron=PATRONS[member])
        elif event.kind == "tavern_drink":
            campaign.world.record("adventurer_solo_tavern_drink", member)
    excess = len(solo.world.events) - HISTORY_LIMIT
    if excess > 0:
        del solo.world.events[:excess]
        solo.world.event_offset += excess


def _guild_wait_destination(solo, tick):
    cycle, phase = divmod(tick + solo.seed % GUILD_WAIT_CYCLE, GUILD_WAIT_CYCLE)
    if phase < GUILD_WAIT_CYCLE // 3:
        return GUILD_WAIT_STOPS[(solo.seed + cycle) % len(GUILD_WAIT_STOPS)]
    return BOARD


def advance_outings(campaign, roster, now):
    tick = campaign._surface_tick()
    night = bool(campaign.world.night_ticks_left)
    for member, adventurer in roster.items():
        if member in campaign.party or campaign._arena_reserved(member):
            continue
        stock = campaign.adventurer_stock[member]
        solo = campaign.solo_worlds.get(member)
        if not night and stock.pop("night_social", False) and not stock.get("outing"):
            stock["return_to_board"] = True
        if not any(stock.get(key) for key in ("outing", "return_to_board", "night_social")):
            reserved = (not night and campaign.location == BOARD and campaign._can_check_party()
                        and member in campaign._group_candidates())
            waiting = not night and (tick < stock["next_outing_tick"] or reserved)
            if waiting:
                if solo is None:
                    solo = independent_campaign(campaign, member, adventurer)
                    _load_earnings(solo, stock)
                if solo.location not in GUILD_PLACES:
                    continue
                destination = BOARD if reserved else _guild_wait_destination(solo, tick)
                solo.world.set_paused(False, now)
                solo.advance(now, guild_wait_target=destination)
                continue
            if solo is None:
                solo = independent_campaign(campaign, member, adventurer)
            _load_earnings(solo, stock)
            stock["night_social" if night else "outing"] = True

        solo.world.set_paused(False, now)
        hero = solo.world.hero
        # Новый отрезок отсчитываем по seq: за время advance история могла обрезаться.
        previous = solo.world.event_offset + len(solo.world.events)
        level, xp, trips = hero.level, hero.xp, hero.trips
        potions = count(solo.backpack, "potion")
        if (not night and stock.get("return_to_board") and not solo.world.recovery_end_tick and not solo.rest_until
                and not solo.travel and not solo.world.combat and PLACES[solo.location].zone in SAFE_ZONES):
            if solo.location == BOARD:
                stock.pop("outing", None)
                stock.pop("return_to_board", None)
                stock["next_outing_tick"] = next_outing_tick(campaign.seed, member, tick, trips)
                continue
            solo._move(BOARD)
        solo.advance(now)
        if hero.trips > trips:
            stock["return_to_board"] = True
            if stock.get("pet"):
                stock["pet_expeditions"] = stock.get("pet_expeditions", 0) + hero.trips - trips
        _record_progress(campaign, member, solo, stock, previous, level, xp, potions)


@cache
def _standing_slots(location, count):
    """Stable visual positions reachable from a shared stop's arrival point."""
    if location == "tavern":
        x, z = POSITIONS[location]
        return tuple((x + dx, z + dz) for dx, dz in TAVERN_STANDING[:count])
    if location in OFFICE_STANDING:
        x, z = POSITIONS[location]
        yaw = TOWN_BUILDINGS[location][2]
        c, s = cos(yaw), sin(yaw)
        return tuple((round(x + dx*c + dz*s, 3), round(z - dx*s + dz*c, 3))
                     for dx, dz in OFFICE_STANDING[location][:count])
    if (location in VISITS or location in ENCOUNTERS or PLACES[location].zone == "dungeon"
            or location in {"guild_gate", "guild_kennel", "fortress_gate"}):
        return ()

    arrival = ARRIVALS[location]
    x, z = arrival
    terrain = GUILD_INTERIOR if location in GUILD_PLACES else SURFACE
    generated = (
        (radius * cos(index * tau / 12), radius * sin(index * tau / 12))
        for radius in (1.45, 2.70, 3.5, 4.65) for index in range(12)
    )
    authored = {BOARD: BOARD_STANDING, "guild_reception": RECEPTION_STANDING}
    offsets = MARKET_STANDING if location == "market" else chain(authored.get(location, ()), generated)
    slots = []
    reserved = _standing_slots(BOARD, count) if location in GUILD_PLACES and location != BOARD else ()
    for dx, dz in offsets:
        position = (round(x + dx, 3), round(z + dz, 3))
        if location == "guild_reception" and dx < 0 and abs(dz) < .85:
            continue
        if all(dist(position, other) >= 1.20 for other in (*reserved, *slots)) and terrain.clear(arrival, position):
            slots.append(position)
            if len(slots) == count:
                break
    return tuple(slots)


def standing_position(location, member, roster):
    slots = _standing_slots(location, len(roster))
    index = roster.index(member)
    return slots[index] if index < len(slots) else None


def outing_snapshot(solo, standing_roster=()):
    from .campaign import Travel

    location = solo.location
    travel = solo._travel_snapshot(solo.travel)
    # A generated underground instance has a different layout from the player's floor.
    if location in UNDERGROUND:
        return {"location": location, "position": None, "travel": None, "tick": solo.world.tick}

    def standing_at(site):
        return standing_position(site, solo._surface_actor, standing_roster)

    def standing_leg(leg):
        path = leg["path"]
        if not standing_roster or not path or leg.get("heights"):
            return leg
        # Approach routes for encounters can have bespoke endpoints.
        for key, site, endpoint in (("standing_start", leg["origin"], path[0]),
                                    ("standing_end", leg["destination"], path[-1])):
            if tuple(endpoint) == ARRIVALS[site] and (point := standing_at(site)):
                leg[key] = point
        return leg

    completed = []
    for event in reversed(solo.world.events):
        if event.tick < solo.world.tick - 20 or event.kind == "defeat":
            break
        if event.kind != "arrived":
            continue
        origin, destination = event.details["origin"], event.details["destination"]
        if origin in UNDERGROUND or destination in UNDERGROUND:
            break
        if "start_tick" in event.details:
            completed.append(standing_leg(solo._travel_snapshot(
                Travel(origin, destination, event.details["start_tick"], event.tick, event.details.get("approach", ()),
                       tavern_bed=event.details.get("tavern_bed"))
            )))

    fight = solo.world.combat
    opponent = solo.world.actors[fight.enemy_id].kind if fight else None
    standing = standing_at(location) if standing_roster and not travel and not fight else None
    return {"location": location, "position": ARRIVALS[location], "standing_position": standing,
            "rest_bed": solo._sleeping_bed(),
            "hospital_bed": solo.hospital_bed if solo._recovering_at_hospital() else None,
            "travel": standing_leg(travel) if travel else None,
            "pursuit": solo._pursuit(), "opponent": opponent,
            "completed": list(reversed(completed)), "tick": solo.world.tick,
            "pastime": {key: value for key, value in solo.pastime.items() if key != "social_contact"}
            if solo.pastime else None,
            "fighting": solo.world.combat is not None, "praying": solo.world.tick < solo.prayer_until}
