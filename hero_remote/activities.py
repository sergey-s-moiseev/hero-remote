"""Занятость персонажей для снимка мира."""

from zlib import crc32

from .guild_cards import ACTION as CARDS_ACTION


ACTIVITIES = frozenset({
    "idle", "walk", "run", "combat", "hunt", "chest", "pray", "sleep", "recover",
    "sit", "drink", "cards", "talk", "listen", "social", "cower", "serve", "errand",
    "hammer", "sweep", "tend_bar", "write", "pull", "point", "scan", "salute",
    "wave", "beckon", "dig", "chop", "harvest", "pet", "inspect", "drill",
})
NPC_WORK = {
    "blacksmith": ("hammer",),
    "clerk": ("write",),
    "guild_registrar": ("write",),
    "guild_ranker": ("write",),
    "quarry_master": ("write", "hammer"),
    "harbor_master": ("pull", "point", "write"),
    "innkeeper": ("tend_bar", "sweep"),
    "tavern_server": ("serve",),
    "guild_server": ("serve",),
    "ferryman": ("pull", "beckon"),
    "dockworker": ("pull", "hammer"),
    "guard": ("scan", "salute"),
    "west_ranger": ("scan", "salute"),
    "east_lookout": ("wave", "point"),
    "charcoal_burner": ("dig", "chop"),
    "forest_keeper": ("harvest", "scan"),
    "caretaker": ("pray",),
    "physician": ("write", "inspect"),
    "guild_instructor": ("point", "drill"),
    "guild_pet_trainer": ("pet",),
    "auctioneer": ("write", "hammer"),
    "arrow_merchant": ("inspect",),
    "herbalist": ("inspect", "serve"),
    "fishmonger": ("serve",),
    "potter": ("inspect",),
}
WORK_PHASE_TICKS = 96
TALK_TURN_TICKS = 24
TABLE_ACTIVITIES = {"tavern_drink": "drink", CARDS_ACTION: "cards",
                    "guild_chat": "talk", "tavern_chat": "talk", "meet": "talk"}


def _table_activity(campaign):
    pastime = campaign.pastime or {}
    if (pastime.get("target") == campaign.location
            and campaign.world.tick < pastime.get("until", 0)):
        return TABLE_ACTIVITIES.get(pastime.get("action"))
    return None


def _talk_activity(campaign, partner):
    actor = campaign._social_actor_id()
    first_turn = campaign._surface_tick() // TALK_TURN_TICKS % 2 == 0
    return "talk" if first_turn == (actor < partner) else "listen"


def hero_activity(campaign, speaker=None):
    from .campaign import HUNT_ACTIONS

    world = campaign.world
    if world.combat:
        return "combat"
    if world.tick < world.recovery_end_tick:
        return "recover"
    if world.tick < campaign.prayer_until:
        return "pray"
    if world.tick < campaign.rest_until:
        return "sleep"
    if campaign._chest_visit():
        return "chest"
    if campaign.travel:
        return "run" if campaign.travel.reason in {"night_escape", "impulse_hunt"} else "walk"
    pastime = campaign.pastime or {}
    if pastime.get("action") in HUNT_ACTIONS and pastime.get("target") == campaign.location:
        return "hunt"
    if activity := _table_activity(campaign):
        if activity != "talk":
            return activity
        partner = pastime.get("speaker_id") or ("tavern_server" if campaign.location == "tavern" else "guild_server")
        return _talk_activity(campaign, partner)
    if campaign.location == "guild_board":
        actor = campaign._social_actor_id()
        for initiator, partner in campaign._guild_conversations():
            if partner == actor and campaign._speaker_nearby(initiator._social_actor_id()):
                return _talk_activity(campaign, initiator._social_actor_id())
    if speaker is None:
        speaker = (campaign._conversation() or {}).get("npc")
    return "talk" if speaker == "hero" else "idle"


def party_activity(campaign):
    if campaign.world.combat:
        return "combat"
    if campaign.travel:
        return "walk"
    return "sit" if _table_activity(campaign) else "idle"


def npc_activity(campaign, actor, speaker):
    actor_id, job = actor["id"], actor["job"]
    tick = campaign._surface_tick()
    if injury := campaign.npc_injuries.get(actor_id):
        if injury["attacked"] <= tick < injury["flee"]:
            return "cower"
        if injury["flee"] <= tick < injury["until"]:
            return "recover"
    routine = actor.get("routine")
    if routine == "walk":
        return "walk"
    if routine == "sleep":
        return "sleep"
    if speaker == actor_id:
        return "talk"
    if routine in ("tavern", "meal"):
        return "sit"
    if routine == "patrol":
        return "scan"
    if job == "work":
        movements = NPC_WORK.get(actor_id, ("idle",))
        phase = tick // WORK_PHASE_TICKS + crc32(actor_id.encode())
        return movements[phase % len(movements)]
    return "social" if job == "take_break" and actor["location"] == "tavern" else "idle"
