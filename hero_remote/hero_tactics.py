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


def combat_style_scores(observation):
    facts = observation.facts
    attacks = facts["attack_damage"]
    if facts["opponent_previous_action"] == "defend" and not facts["opening"]:
        attacks = facts.get("guarded_damage") or attacks
    best = max(attacks.values())
    preferences = observation.preferences
    traits = observation.traits
    courage = traits.bravery + (observation.confidence - observation.fear) / 2
    prudence = observation.outlook.prudence
    style = {"attack": (courage - 50) / 6,
             "strike": (courage + preferences.get("melee", 50) - 100) / 5,
             "magic": (traits.curiosity + preferences.get("magic", 50) - 100) / 5}
    scores = {action: style[action] - 3 * (best - damage)
              for action, damage in attacks.items() if best - damage <= max(2, best / 4)}
    incoming = facts["incoming_damage"]
    under_pressure = (observation.situation == "arena_combat" or facts["previous_damage_taken"] * 8 >= facts["max_hp"])
    if ("defend" in observation.actions and incoming and under_pressure
            and facts["previous_action"] != "defend" and not facts["opening"]):
        pressure = min(15, 45 * incoming / max(1, facts["hp"]))
        scores["defend"] = -18 + (prudence - courage) / 4 + pressure
    if "distract" in observation.actions and not facts["opening"]:
        opening_bonus = 13 if facts["opponent_previous_action"] == "defend" else 0
        scores["distract"] = -16 + (traits.curiosity + preferences.get("cunning", 50) - 100) / 5 + opening_bonus
    if ("first_aid" in observation.actions and observation.situation == "arena_combat"
            and facts["first_aid_health"] > facts["first_aid_incoming"]):
        scores["first_aid"] = -13 + (prudence - 50) / 5 + min(12, facts["first_aid_health"] - incoming)
    resource = facts.get("resource")
    if resource:
        for action in scores:
            cost = facts["resource_costs"].get(action, 0)
            scores[action] -= (12 if resource["current"] - cost < resource["max"] / 3 else 5) * cost / resource["max"]
    return scores


def conserve_resource(facts, lessons):
    resource = facts.get("resource")
    attacks = facts.get("attack_damage", {})
    if not resource or "attack" not in attacks or facts["hp"] <= facts["incoming_damage"] * 2:
        return None
    best = max(attacks, key=attacks.get)
    cost = facts.get("resource_costs", {}).get(best, 0)
    learned = "conserve_resource" in lessons
    if (cost and resource["current"] - cost < resource["max"] / (2 if learned else 3)
            and attacks[best] - attacks["attack"] <= (4 if learned else 2)):
        return "attack"
    return None


def remember_resource(mind, event_id, enemy, action, spent, benefit):
    if not spent:
        return
    if benefit is None:
        mind.remember(event_id, "resource_committed", (enemy, action))
        return
    effective = benefit > spent / 3
    mind.remember(event_id, "resource_used_well" if effective else "resource_wasted", (enemy, action))
    if not effective:
        mind.combat_lessons.setdefault(enemy, set()).add("conserve_resource")


def resource_benefit(details, actor, enemy):
    assists = details.get("assistance", {})
    action = details["choices"].get(actor) or assists.get(actor)
    attacks = {"attack", "strike", "magic", "assist_attack", "assist_spell", "assist_shoot", "assist_hunt"}
    if action in attacks:
        damage = details["damage"].get(enemy, 0)
        participants = (details["choices"].get("hero"), *assists.values())
        return min(damage, details.get("enemy_hp_before", damage)) / max(1, sum(move in attacks for move in participants))
    if action == "first_aid":
        return details.get("healing", {}).get(actor, details.get("first_aid", 0)) + details.get("ability_guard", 0)
    if action == "defend":
        return details.get("guarded", {}).get(actor, details.get("ability_guard", 0))
    if action == "assist_heal":
        return details.get("party_healing", 0) / sum(move == action for move in assists.values())
    if action == "assist_guard":
        return details.get("party_guard", 0) / sum(move == action for move in assists.values())
    return None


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
    if action := conserve_resource(facts, lessons):
        return action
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
