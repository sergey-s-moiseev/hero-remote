"""Run the guild adventurers through their own campaigns."""

from random import Random

from .campaign_map import ARRIVALS, GUILD_PLACES, PLACES, SAFE_ZONES, UNDERGROUND
from .equipment import ammunition_for, item_id
from .inventory import GEAR, add, count, gear_allowed, remove
from .progression import allocate_aptitudes, next_level_xp, preferred_adventurer_class
from .world import RECOVERY_DESTINATION, RECOVERY_TICKS, TICK_SECONDS


BOARD = "guild_board"
HISTORY_LIMIT = 128
WAIT_RANGE = (260, 520)
GUILD_WAIT_CYCLE = int(26 / TICK_SECONDS)
GUILD_WAIT_STOPS = ("guild_reception", "guild_training", "guild_office")
PATRONS = {"party_taya": "Хранительнице звёзд", "party_klim": "Тихой Свече",
           "party_vara": "Кузнецу грома", "party_miron": "Стражу рассвета", "party_lada": "Покровительнице троп"}
STARTER_FAMILIES = {
    "mage_staff": "staff", "healer_staff": "staff", "mage_robe": "spell_robe", "healer_robe": "spell_robe",
    "war_axe": "wood_axe", "longsword": "long_sword", "plate_armor": "full_plate",
    "paladin_plate": "full_plate", "steel_shield": "kite_shield", "hunting_bow": "bow", "leather_armor": "rogue_leather",
}


def next_outing_tick(seed, member, tick, trips=0):
    rng = Random(f"solo-duty:{seed}:{member}:{trips}")
    return tick + rng.randrange(*WAIT_RANGE)


def _start(campaign, member, adventurer, stock):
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
    hero.aptitudes = allocate_aptitudes(solo.minds["hero"], hero.level)
    for item in adventurer.equipment.values():
        if item in STARTER_FAMILIES:
            item = item_id(STARTER_FAMILIES[item], 1, 2)
        if item in GEAR and gear_allowed(item, hero.specialization):
            solo._equip_upgrade(item)
    if hero.specialization == "class_hunter":
        ammunition = ammunition_for(solo.equipment["main_hand"])
        solo.ammunition[ammunition or "arrow"] = 8
        if ammunition is None:
            solo._equip_upgrade(item_id("bow", 1, 2))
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
                if not add(solo.backpack, item, rarity=rarity if item in GEAR else None):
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
        if member in campaign.party:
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

        # Old saves can contain a private-room visit from before it was reserved for the hero.
        if solo.travel and solo.travel.destination == "tavern_upper":
            solo.travel = None
        if solo.location == "tavern_upper" and not solo.travel:
            solo.rest_until = solo.rest_paid = 0
            solo._move("tavern")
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


def outing_snapshot(solo):
    from .campaign import Travel

    location = solo.location
    travel = solo._travel_snapshot(solo.travel)
    # A generated underground instance has a different layout from the player's floor.
    if location in UNDERGROUND:
        return {"location": location, "position": None, "travel": None, "tick": solo.world.tick}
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
            completed.append(solo._travel_snapshot(Travel(origin, destination, event.details["start_tick"], event.tick,
                                                          event.details.get("approach", ()))))

    fight = solo.world.combat
    opponent = solo.world.actors[fight.enemy_id].kind if fight else None
    return {"location": location, "position": ARRIVALS[location], "travel": travel,
            "pursuit": solo._pursuit(), "opponent": opponent,
            "completed": list(reversed(completed)), "tick": solo.world.tick,
            "pastime": {key: value for key, value in solo.pastime.items() if key != "social_contact"}
            if solo.pastime else None,
            "fighting": solo.world.combat is not None, "praying": solo.world.tick < solo.prayer_until}
