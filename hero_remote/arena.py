"""Изолированный поединок с фиксированным снаряжением участников."""

from copy import deepcopy
from dataclasses import asdict, dataclass, field
from random import Random

from .combat_resources import resource_status, spend_resource
from .equipment import RECIPE_CATALOG, RECIPE_ORIGINS, random_recipe, random_set_item, recipe_id, recipe_pool
from .inventory import GEAR, contextual_rating, gear_allowed, item_rarity
from .progression import ability_wait
from .spellbook import spell_bonus
from .world import ATTACKS, DIRECTIONS, Actor, Combat, World, TICK_SECONDS


ARENA_PRANA = 75
ARENA_COOLDOWN_SECONDS = 3 * 60 * 60
ARENA_TRUST_COST = 15
ARENA_SEARCH_TICKS = int(4 / TICK_SECONDS)
ARENA_ROUND_TICKS = int(3 / TICK_SECONDS)
ARENA_MAX_ROUNDS = 12


def equipment_score(equipment, rarities, specialization):
    return max(1, sum(contextual_rating(item, item_rarity(item, rarities.get(slot)), specialization)[0]
                      for slot, item in equipment.items() if item in GEAR and gear_allowed(item, specialization)))


def comparable(first_level, first_score, second_level, second_score):
    return abs(first_level - second_level) <= 3 and max(first_score, second_score) <= 1.5 * min(first_score, second_score)


def arena_prize(seed, level, specialization):
    rng = Random(f"arena-prize:{seed}")
    roll = rng.random()
    if roll >= .17:
        return None
    if roll < .02:
        return {"item": random_set_item(rng, specialization, prefer_class=True), "rarity": "gold"}
    options = [(origin, pairs) for origin in RECIPE_ORIGINS
               if (pairs := recipe_pool(origin, specialization=specialization))]
    origin, pairs = rng.choice(options)
    recipe = RECIPE_CATALOG[random_recipe(rng, origin, level, pairs=pairs)]
    return {"item": recipe_id(recipe.base, recipe.conversion, origin, min(4, recipe.tier)), "rarity": "purple"}


def freeze_fighter(campaign, actor_id, name, *, player):
    actor = deepcopy(campaign.world.hero)
    actor.actor_id = actor_id
    actor.next_ability_round = 0
    actor.distraction = 0
    actor.potions = 0
    return {"id": actor_id, "player": player, "name": name, "actor": asdict(actor), "entry_hp": actor.hp,
            "score": equipment_score(campaign.equipment, campaign.equipment_rarity, actor.specialization),
            "gender": campaign.hero_gender, "appearance": campaign.appearance.copy(),
            "equipment": campaign.equipment.copy(), "equipment_details": campaign._equipped_details()}


@dataclass
class ArenaMatch:
    id: str
    fighters: list[dict]
    transfer_tick: int
    phase: str = "search"
    next_round_tick: int = 0
    rounds: list[dict] = field(default_factory=list)
    spectators: list[dict] = field(default_factory=list)
    outcome: str | None = None
    resources: dict = field(default_factory=dict)

    def __post_init__(self):
        if self.phase not in {"search", "fight"} or len(self.fighters) != 2 or len(self.rounds) > ARENA_MAX_ROUNDS:
            raise ValueError("Состояние поединка повреждено")
        if self.fighters[0]["id"] == self.fighters[1]["id"] or not self.players:
            raise ValueError("Участники поединка повреждены")
        for row in self.fighters:
            row["actor"].pop("requested_spell", None)
            Actor(**row["actor"])

    @property
    def players(self):
        return tuple(fighter["id"] for fighter in self.fighters if fighter["player"])

    def opponent(self, actor_id):
        return next(row for row in self.fighters if row["id"] != actor_id)

    def snapshot(self, actor_id, *, position):
        opponent = self.opponent(actor_id)
        stats = opponent["actor"]
        hero = next(row["actor"] for row in self.fighters if row["id"] == actor_id)
        return {"id": self.id, "phase": self.phase, "round": len(self.rounds) + int(self.phase == "fight"),
                "hero_hp": hero["hp"], "hero_max_hp": hero["max_hp"],
                "hero_resource": resource_status(Actor(**hero), len(self.rounds) + 1, self.resources),
                "spectators": self.spectators,
                "opponent": {**{key: opponent[key] for key in ("id", "name", "gender", "appearance", "equipment",
                                                               "equipment_details")},
                             "level": stats["level"], "hp": stats["hp"], "max_hp": stats["max_hp"],
                             "position": position}}

    def resolve(self, decide):
        if self.outcome is not None:
            return self.rounds[-1]
        round_id = len(self.rounds) + 1
        fighters = [Actor(**row["actor"]) for row in self.fighters]
        model = World()
        previous = self.rounds[-1]["choices"] if self.rounds else {}
        model.combat = Combat("", 0, round_id, 0, 0, previous_actions=previous, resources=self.resources)
        estimates = {}
        for index, actor in enumerate(fighters):
            opponent = fighters[1 - index]
            model.hero = actor
            model.combat.enemy_id = opponent.actor_id
            actions = ("attack", "defend")
            if actor.next_ability_round <= round_id:
                actions += tuple(ability for ability in model.ready_class_abilities()
                                 if ability != "first_aid" or actor.hp < self.fighters[index]["entry_hp"])
            attacks = {action: model.attack_damage(actor, opponent, action) for action in actions if action in ATTACKS}
            guarded = {action: model.attack_damage(actor, opponent, action, defending=not actor.distraction)
                       for action in attacks}
            estimates[actor.actor_id] = (actions, attacks, guarded)
        choices, spell_styles = {}, {}
        for index, actor in enumerate(fighters):
            opponent = fighters[1 - index]
            model.hero = actor
            model.combat.enemy_id = opponent.actor_id
            actions, attacks, guarded = estimates[actor.actor_id]
            incoming = max(estimates[opponent.actor_id][1].values())
            facts = {"hp": actor.hp, "max_hp": actor.max_hp, "enemy_hp": opponent.hp,
                     "enemy_max_hp": opponent.max_hp, "enemy_kind": "arena", "enemy_damage": opponent.damage,
                     "potions": 0, "level": actor.level, "enemy_level": opponent.level,
                     "specialization": actor.specialization,
                     "resource": model.combat_resource(), "resource_costs": model.resource_costs(actions, incoming=incoming),
                     "attack_damage": attacks, "guarded_damage": guarded, "incoming_damage": incoming,
                     "first_aid_health": min(self.fighters[index]["entry_hp"] - actor.hp, model.first_aid_health()),
                     "first_aid_incoming": model.ability_guard(actor, "first_aid", incoming),
                     "previous_action": previous.get(actor.actor_id),
                     "opponent_previous_action": previous.get(opponent.actor_id),
                     "opening": bool(actor.distraction)}
            choice = decide(actor.actor_id, facts, actions)
            choices[actor.actor_id] = choice if choice in actions else "attack"
            if "spell_variety" in facts:
                spell_styles[actor.actor_id] = facts["spell_variety"]
        opening = {actor.actor_id: bool(actor.distraction) for actor in fighters}
        damage, care, spells = {}, {}, []
        book_casts, abilities, healing = {}, {}, {}
        for index, actor in enumerate(fighters):
            model.hero = actor
            action = choices[actor.actor_id]
            opponent = fighters[1 - index]
            model.combat.enemy_id = opponent.actor_id
            defending = choices[opponent.actor_id] == "defend" and not opening[actor.actor_id]
            previous_spell = next((casts[actor.actor_id] for row in reversed(self.rounds)
                                   if actor.actor_id in (casts := row.get("spellbook_casts", {}))), None)
            spell = model.hero_spell(action, guarded=defending, variety=spell_styles.get(actor.actor_id),
                                     previous=previous_spell)
            abilities[actor.actor_id] = spell
            actor.distraction = 0
            if action in (*DIRECTIONS, "first_aid"):
                actor.next_ability_round = round_id + (spell.rounds if spell else ability_wait(actor, action))
            if spell:
                book_casts[actor.actor_id] = spell.id
            if action == "distract":
                actor.distraction = 1
            if action == "first_aid":
                healed = min(self.fighters[index]["entry_hp"] - actor.hp, model.first_aid_health())
                actor.hp += healed
                healing[actor.actor_id] = healed
                care[actor.actor_id] = model.care_visual()
            if action == "magic" and actor.specialization == "class_knight":
                spells.append({"actor": actor.actor_id, "object": "knight_spark"})
            if action in ATTACKS:
                hit = model.attack_damage(actor, opponent, action, defending, opening=opening[actor.actor_id], spell=spell)
                damage[opponent.actor_id] = model.ability_guard(opponent, choices[opponent.actor_id], hit)
        defeated = []
        resources_spent, guarded = {}, {}
        for index, actor in enumerate(fighters):
            model.hero = actor
            if choices[actor.actor_id] == "defend" and (
                    ward := model.hero_spell("defend", incoming=damage.get(actor.actor_id, 0))):
                absorbed = min(damage[actor.actor_id] - 1, ward.power + spell_bonus(actor, ward))
                damage[actor.actor_id] -= absorbed
                guarded[actor.actor_id] = absorbed
                actor.next_ability_round = round_id + ward.rounds
                book_casts[actor.actor_id] = ward.id
                abilities[actor.actor_id] = ward
            cost = model.hero_ability_cost(choices[actor.actor_id], abilities[actor.actor_id])
            if spent := spend_resource(self.resources, actor.actor_id, round_id, model.combat_resource(), cost):
                resources_spent[actor.actor_id] = spent
            actor.hp -= damage.get(actor.actor_id, 0)
            if actor.hp <= 1:
                actor.hp = 1
                defeated.append(actor.actor_id)
            self.fighters[index]["actor"] = asdict(actor)
        if len(defeated) == 1:
            self.outcome = next(actor.actor_id for actor in fighters if actor.actor_id not in defeated)
        elif defeated or round_id >= ARENA_MAX_ROUNDS:
            self.outcome = "draw"
        facts = {"round_id": round_id, "choices": choices, "damage": damage, "care": care, "spell": spells,
                 "spellbook_casts": book_casts, "resources_spent": resources_spent,
                 "healing": healing, "guarded": guarded,
                 "defeated": defeated, "hp": {actor.actor_id: actor.hp for actor in fighters}}
        self.rounds.append(facts)
        return facts
