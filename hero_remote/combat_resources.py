"""Mana and might are independent pools scoped to a single encounter."""

RESOURCE_KINDS = {
    "class_mage": "mana", "class_healer": "mana",
    "class_knight": "might", "class_hunter": "might", "class_trickster": "might",
}
CLASS_COSTS = {
    "class_mage": {"magic": 7},
    "class_healer": {"first_aid": 7},
    "class_knight": {"strike": 6, "magic": 8, "first_aid": 9},
    "class_hunter": {"distract": 6},
}
SUPPORT_COSTS = {"assist_spell": 6, "assist_heal": 6, "assist_bless": 8, "assist_focus": 8}


def resource_status(actor, round_id=1, balances=None, *, member=None):
    kind = RESOURCE_KINDS.get(actor.specialization)
    if not kind:
        return None
    maximum, recovery = (24 + actor.level // 2, 2) if kind == "mana" else (16 + actor.level // 3, 1)
    balance, last_round = (balances or {}).get(member or actor.actor_id, (maximum, round_id))
    current = min(maximum, balance + max(0, round_id - last_round) * recovery)
    return {"kind": kind, "current": current, "max": maximum}


def spend_resource(balances, member, round_id, resource, cost):
    if cost and resource and resource["current"] >= cost:
        balances[member] = (resource["current"] - cost, round_id)
        return cost
    return 0
