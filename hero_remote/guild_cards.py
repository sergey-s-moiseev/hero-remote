"""Ночная карточная партия с передачей ставки между участниками."""
from dataclasses import asdict
from random import Random

from .inventory import GEAR, add, can_add, count, gear_price, remove, take_equipment
from .gear_scars import add_scar
from .seasons import festival_at
from .world import TICK_SECONDS


ACTION = "guild_cards"
BOARD = "guild_board"
DURATION = int(10 / TICK_SECONDS)
GOLD_STAKE = 2
DECK = tuple((rank, suit) for suit in range(4) for rank in range(2, 15))


def _wagers(first, second):
    bets = {}
    if all(c.world.hero.gold >= c.world.balance.tavern_rest_cost + GOLD_STAKE for c in (first, second)):
        bets["cards_gold"] = GOLD_STAKE
    if all(count(c.backpack, "junk") > (c.auction["quantity"] if c.auction else 0)
           and can_add(c.backpack, "junk") for c in (first, second)):
        bets["cards_trophy"] = "junk"
    spare_first = [stack for stack in first.backpack if stack.item in GEAR and stack.durability != 0
                   and (stack.uid is None or stack.uid != first.keepsake_uid)]
    spare_second = [stack for stack in second.backpack if stack.item in GEAR and stack.durability != 0
                    and (stack.uid is None or stack.uid != second.keepsake_uid)]
    pairs = [(a, b) for a in spare_first for b in spare_second
             if abs(gear_price(a) - gear_price(b)) <= 2
             and can_add(first.backpack, b.item) and can_add(second.backpack, a.item)]
    if pairs:
        bets["cards_gear"] = min(pairs, key=lambda pair: (abs(gear_price(pair[0]) - gear_price(pair[1])),
                                                         gear_price(pair[0]) + gear_price(pair[1])))
    return bets


def _active_game(campaign):
    activity = campaign.pastime
    return activity and activity["action"] == ACTION and campaign.world.tick < activity["until"]


def _available(campaign):
    world = campaign.world
    return (not world.combat and not world.recovery_end_tick and not campaign.rest_until
            and not campaign.retreating and world.hero.hp * 5 >= world.hero.max_hp * 3
            and world.tick >= campaign.life_state.get("no_cards_until", 0)
            and not campaign._night_leisure().get("played_cards"))


def _ready(campaign):
    return (campaign.location == BOARD and not campaign.travel and _available(campaign)
            and (not campaign.pastime or campaign.pastime["action"] == "guild_chat"
                 or campaign.pastime["until"] <= campaign.world.tick))


def _card_night(campaign):
    leisure = campaign._night_leisure()
    festival = festival_at(campaign._surface_tick())
    return ((festival and festival.id == "cards" or bool((campaign.seed + leisure["cycle"]) % 2))
            and not leisure.get("played_cards"))


def plan_card_visit(campaign):
    return (not campaign.solo_adventurer and campaign.world.night_ticks_left >= DURATION + int(35 / TICK_SECONDS)
            and _card_night(campaign) and _available(campaign))


def _opponents(host):
    for member, solo in host.solo_worlds.items():
        stock = host.adventurer_stock[member]
        if member not in host.party and (stock.get("outing") or stock.get("night_social")) and _ready(solo):
            yield member, solo


def _reserved_opponent(host):
    left = host.world.night_ticks_left
    going_to_guild = host.pastime and host.pastime["action"] == "guild_chat"
    visitor_expected = (left >= DURATION and host.world.hero.hp > 0 and not host.world.recovery_end_tick
                        and not host._night_leisure().get("played_cards")
                        and (going_to_guild or left >= DURATION + int(20 / TICK_SECONDS)))
    if _ready(host) or visitor_expected:
        return next((solo for _, solo in _opponents(host) if _wagers(host, solo)), None)
    return None


def start_game(campaign):
    host = campaign._surface_host
    if campaign.world.night_ticks_left < DURATION or not _ready(campaign):
        return False
    occupied = {actor.pastime["table"] for actor in (host, *host.solo_worlds.values()) if _active_game(actor)}
    host_chat = (host is not campaign and host.location == BOARD and host.pastime
                 and host.pastime["action"] == "guild_chat" and host.pastime["until"] > host.world.tick)
    if host_chat:
        occupied.add(int(host.pastime.get("speaker_id") == "party_vara"))
    table = next((index for index in range(3) if index not in occupied), None)
    if table is None:
        return False
    reserved = _reserved_opponent(host) if campaign is not host else None
    if reserved is campaign:
        return False
    offers = {}
    for member, solo in _opponents(host):
        if solo in (campaign, reserved) or (host_chat and host.pastime.get("speaker_id") == member):
            continue
        for action, bet in _wagers(campaign, solo).items():
            offers.setdefault(action, (solo, bet))
    if not offers:
        return False

    cycle = campaign._night_leisure()["cycle"]
    actions = tuple(offers)
    preferred = actions[(campaign.seed + cycle) % len(actions)]
    choice = campaign._select("hero", ACTION, "night_leisure", {"preferred_stake": preferred}, actions, (BOARD,))
    if not choice:
        return False
    action = choice.action_id
    opponent, bet = offers[action]
    _play(host, campaign, opponent, action, bet, table)
    return True


def _play(host, first, second, action, bet, table):
    players = (first, second)
    actors = [player._surface_actor for player in players]
    rng = Random(f"guild-cards:{host.seed}:{host.world.tick}:{':'.join(actors)}")
    cards = rng.sample(DECK, 2)
    first_rank, second_rank = cards[0][0], cards[1][0]
    winner = None if first_rank == second_rank else int(second_rank > first_rank)
    stakes = {"gold": bet} if action == "cards_gold" else (
        {"item": bet} if action == "cards_trophy" else
        {"gear": [dict(asdict(stack), scars=list(stack.scars)) for stack in bet]})
    if winner is not None:
        victor, loser = players[winner], players[1 - winner]
        victor.world.apply_life_status("inspired", "cards_won")
        festival = festival_at(host._surface_tick())
        if festival and festival.id == "cards":
            victor.world.change_gold(4, "festival")
            victor.world.apply_status("drink", "tipsy", "hero", reason="festival_cards")
            loser.world.apply_life_status("card_loss", "festival_cards")
            victor.world.record("festival_cards_won", "hero", gold=4)
        if action == "cards_gold":
            loser.world.change_gold(-bet, "cards")
            victor.world.change_gold(bet, "cards")
        elif action == "cards_trophy":
            remove(loser.backpack, bet)
            add(victor.backpack, bet)
            loser.world.apply_life_status("card_loss", "cards_lost")
        else:
            stack = bet[1 - winner]
            scars = add_scar(stack.scars, "card_crease")
            if victor._add_pack_item(stack.item, stack.durability, stack.rarity,
                                     scars=scars, acquisition="card", new_scar=scars != stack.scars,
                                     property_ids=stack.property_ids):
                take_equipment(loser.backpack, stack)
                loser._forget_item(stack.uid)
                loser.world.apply_life_status("card_loss", "cards_lost")
    event = host.world.record(ACTION, actors[0], location=BOARD, actors=actors, cards=cards,
                              winner=actors[winner] if winner is not None else None, **stakes)
    for index, player in enumerate(players):
        actor = actors[index]
        if actor != "hero":
            host.adventurer_stock[actor]["gold"] = player.world.hero.gold
        leisure = player._night_leisure()
        leisure["played_cards"] = True
        leisure["last"] = ACTION
        player.pastime = {"action": ACTION, "target": BOARD, "night": True, "game": event.seq,
                          "started": player.world.tick, "until": player.world.tick + DURATION,
                          "host_started": host.world.tick,
                          "table": table, "seat": index, "cards": cards, "speaker_id": actors[1 - index]}
        outcome = "cards_draw" if winner is None else "cards_won" if index == winner else "cards_lost"
        player.minds["hero"].remember(f"cards:{event.seq}:{actor}", outcome, (BOARD, actors[1 - index]))
