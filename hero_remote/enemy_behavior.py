"""Проверяемые склонности противников в пределах уже разрешённых действий."""

from .monster_roster import MONSTERS

SPECIES_TEMPER = {
    "forest": 8, "boar": 26, "fungus": -2,
    "dungeon": -6, "mimic": 29, "bat": -17, "rat": -20,
    "seal_guard": -16, "boss": 2, "warden": -11, "overseer": 15,
    "sporeling": -2, "crawler": 10, "dwarf_guard": -9, "forge_sentinel": -13,
    "fortress_castellan": 10, "bastion_captain": 15, "furnace_keeper": -12,
}
SPECIES_TEMPER.update({kind: SPECIES_TEMPER.get(mob.body, 8 if mob.body == "worm" else 0)
                      for kind, mob in MONSTERS.items()})


def temperament(kind, mind):
    pressure = SPECIES_TEMPER[kind] + mind.traits.bravery - mind.outlook.prudence
    if pressure >= 23:
        return "presses_a_weak_opponent"
    if pressure <= -23:
        return "protects_itself_under_pressure"
    return "follows_openings"


def preferred_action(facts, actions):
    hp = facts["hp"] / facts["max_hp"]
    enemy_hp = facts["enemy_hp"] / facts["enemy_max_hp"]
    injured = facts["previous_damage_taken"] > 0
    pressing = facts["temperament"] == "presses_a_weak_opponent"
    wary = facts["temperament"] == "protects_itself_under_pressure"
    if "attack" in actions and (facts["can_finish_opponent"] or pressing and enemy_hp <= .4):
        return "attack"
    if "flee" in actions and wary and hp <= .25 and enemy_hp > .5 and injured:
        return "flee"
    if "defend" in actions and facts["previous_action"] == "attack" and injured:
        if facts["elite_skill"] == "mend" and hp <= .6 and not pressing:
            return "defend"
        if (wary and hp <= .55 and facts["previous_damage_taken"] >= .17 * facts["max_hp"]
                and facts["opponent_previous_action"] in ("strike", "magic")):
            return "defend"
        if (facts["creature"] == "boss" and facts["previous_losses"] and hp <= .5
                and facts["opponent_previous_action"] in ("strike", "magic")):
            return "defend"
    return None
