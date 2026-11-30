"""Видимые следы, оставленные событиями на экипировке."""

from .enemy_tags import ENEMY_TAGS
from .local_quests import SURFACE_QUESTS


_VICTORY = {
    "beast": "fang_mark", "vermin": "claw_mark", "undead": "bone_scratch",
    "construct": "dent", "bureaucrat": "ink_stain", "mimic": "mimic_bite",
}
_BY_EVENT = {
    "quest_reward": ("outfit", "surrender_stamp"),
    "defeat": ("outfit", "stretcher_dent"),
    "tavern_drink": ("outfit", "mug_ring"),
    "prayer": ("accessory", "wax_drop"),
}
_LOCAL = {
    "sea_pier": ("off_hand", "salt_bloom"), "trade_port": ("off_hand", "salt_bloom"),
    "quarry_office": ("main_hand", "stone_chip"), "west_post": ("outfit", "resin_smear"),
    "forest_camp": ("outfit", "resin_smear"), "east_post": ("outfit", "resin_smear"),
    "charcoal_camp": ("outfit", "resin_smear"),
}


def add_scar(scars, mark):
    scars = tuple(scars)
    return scars + (mark,) if mark and mark not in scars and len(scars) < 3 else scars


def _marks_for(event):
    if event.kind == "victory":
        enemy = event.details["enemy"].partition("-")[0]
        tags = ENEMY_TAGS.get(enemy, ())
        mark = "forge_scorch" if enemy in ("forge_sentinel", "furnace_keeper") else _VICTORY.get(tags[0]) if tags else None
        return (("main_hand", mark),)
    if event.kind == "gear_repaired":
        return tuple((row["slot"], "semen_patch") for row in event.details["items"] if row.get("scar_repair"))
    if event.kind == "local_quest_reward":
        quest = SURFACE_QUESTS.get(event.details.get("target"))
        office = quest.office if quest else None
        return (_LOCAL[office],) if office in _LOCAL else ()
    if event.kind in _BY_EVENT:
        return (_BY_EVENT[event.kind],)
    return ()


def add_scars(campaign, events):
    for event in events:
        for slot, mark in _marks_for(event):
            if campaign.equipment[slot] and mark:
                previous = campaign.equipment_scars.get(slot, ())
                scars = add_scar(previous, mark)
                if scars != previous:
                    campaign.equipment_scars[slot] = scars
                    source = event.details.get("enemy", "").partition("-")[0] or event.kind
                    stack = campaign._worn_stack(slot)
                    campaign._item_episode(stack, "item_scarred", 3, event=event, source=source)
                    if campaign._known_silhouette(stack.item):
                        campaign._discover_item(stack)
