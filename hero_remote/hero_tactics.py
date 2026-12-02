"""Тактические реакции героев на наблюдаемые приёмы противника."""

from dataclasses import dataclass

from .decisions import prior_scores
from .learning import MAX_DELTA, PRIOR_SCORE_SCALE


@dataclass(frozen=True)
class PendingCombatDecision:
    row_id: tuple[str, int]
    token: tuple[int, int, int]
    action: str
    practice: bool


def combat_prior(observation, baseline):
    scores = prior_scores(observation)
    action = baseline.action_id
    # Plans and learned tactics may select a different action from the linear scores.
    scores[action] = max(scores[action], max(scores.values()) + .01)
    attacks = observation.facts.get("attack_damage", {})
    if action in attacks:
        # A demonstrably weaker strike must not displace a tactical upgrade.
        safe_margin = 2 * MAX_DELTA * PRIOR_SCORE_SCALE + .01
        for alternative, damage in attacks.items():
            if alternative in scores and attacks[action] > damage:
                scores[alternative] = min(scores[alternative], scores[action] - safe_margin)
    return scores


def preferred_action(facts, actions, lessons):
    own_health = facts["hp"]
    incoming = facts["incoming_damage"]
    attacks = facts["attack_damage"]
    if not attacks:
        return None
    best_attack = max(attacks, key=attacks.get)
    if own_health > incoming and (attacks[best_attack] >= facts["enemy_hp"]
                                 or facts["opening"] and own_health > incoming + facts["reserve_hp"]):
        return best_attack
    if "defend" in actions and "quake" in lessons and facts["elite_skill"] == "quake" and not facts["covered"]:
        return "defend"
    if ("defend" in actions and facts.get("spell_ward") and facts["previous_action"] != "defend"
            and not facts["covered"] and incoming < own_health <= incoming * 2):
        return "defend"
    if ("defend" in actions and facts["previous_action"] != "defend" and not facts["covered"]
            and "heavy_hit" in lessons and facts["previous_damage_taken"] * 5 >= facts["max_hp"]
            and incoming < own_health <= incoming * 2):
        return "defend"
    if ("distract" in actions and "guard" in lessons and facts["opponent_previous_action"] == "defend"
            and own_health > incoming + facts["reserve_hp"]):
        return "distract"
    if "magic" in actions and facts.get("specialization") == "class_mage" and own_health > incoming:
        guarded = facts.get("guarded_damage", {})
        if guarded and guarded["magic"] > guarded.get("attack", 0):
            return "magic"
    if (best_attack != "attack" and "attack" in attacks and own_health > incoming
            and attacks[best_attack] >= attacks["attack"] + 2):
        return best_attack
    return None


def observed_lessons(details, enemy_id, max_hp, damage_taken):
    if details["escaped"]:
        return ()
    lessons = []
    if details["choices"].get(enemy_id) == "defend":
        lessons.append("guard")
    if damage_taken * 5 >= max_hp:
        lessons.append("heavy_hit")
    skill = details.get("elite_skill")
    if skill == "quake":
        lessons.append("quake")
    elif skill in ("mend", "mend_interrupted"):
        lessons.append("mend")
    return lessons
