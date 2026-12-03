"""Deterministic, single-owner world for the local simulation bench.

Call advance once per active tick with monotonic seconds (a virtual clock works).
Decision tokens refer to a combat snapshot, independent of the journal cursor.
"""

from dataclasses import dataclass, field, replace
from random import Random

from .monster_roster import MONSTERS
from .balance import DEFAULT_BALANCE
from .combat_resources import CLASS_COSTS, SUPPORT_COSTS, resource_status, spend_resource
from .equipment import PROJECTILE_BASES
from .gear_rules import GearModifiers
from .local_quests import scale_reward
from .progression import ability_wait, class_candidates, class_combat_abilities, next_level_xp, skill_rank
from .spellbook import ATTACK_EFFECTS, CATALOGUE as SPELLS, HEAL_EFFECTS, WARD_EFFECTS, best_spell, spell_bonus
from .status_effects import (ActiveEffect, BOSS_CURSES, EFFECTS, LIFE_EFFECTS, MAX_INCOMING_REDUCTION,
                             PARTY_BLESSINGS, STATUS_BONUS_LIMITS)

TICK_SECONDS = 0.25
DAWN_HOUR = 5
DUSK_HOUR = 23
DAY_CYCLE_TICKS = int(600 / TICK_SECONDS)
DAYLIGHT_TICKS = DAY_CYCLE_TICKS * (DUSK_HOUR - DAWN_HOUR) // 24
NIGHT_MOB_ATTACK_PERCENT = 25
FATIGUE_ATTACK_PERCENT = -25
FATIGUE_INCOMING_PERCENT = 50
NIGHT_RECOVERY_PERCENT = 15
RECOVERY_DESTINATION = "hospital"
RECOVERY_TICKS = int(60 / TICK_SECONDS)
HEALING_COOLDOWN_TICKS = int(DEFAULT_BALANCE.healing_cooldown_seconds / TICK_SECONDS)
SIGN_COOLDOWN_TICKS = int(15 * 60 / TICK_SECONDS)
ROUND_TICKS = 6
RAGE_TICKS = 20
ROUND_TIMEOUT = 3.0
ENEMIES = {"training": (30, 0), "forest": (45, 7), "boar": (42, 8), "fungus": (48, 6),
           "dungeon": (55, 9), "mimic": (42, 7), "bat": (33, 6), "rat": (37, 7),
           "seal_guard": (50, 8), "boss": (140, 12), "warden": (86, 9),
           "overseer": (112, 10), "sporeling": (34, 6), "crawler": (40, 7),
           "dwarf_guard": (64, 11), "forge_sentinel": (76, 12), "fortress_castellan": (126, 15),
           "bastion_captain": (97, 13), "furnace_keeper": (108, 13)}
ENEMY_MOVESETS = {
    "forest": "blunt", "boar": "blunt", "fungus": "blunt", "dungeon": "slash", "mimic": "blunt",
    "bat": "blunt", "rat": "blunt", "seal_guard": "blunt", "boss": "blunt", "warden": "cast",
    "overseer": "blunt", "sporeling": "blunt", "crawler": "thrust", "dwarf_guard": "slash",
    "forge_sentinel": "slash", "fortress_castellan": "two_handed", "bastion_captain": "slash",
    "furnace_keeper": "slash",
}
ENEMY_LEVELS = {"training": 1, "forest": 2, "boar": 2, "fungus": 3, "dungeon": 3,
                "mimic": 3, "bat": 4, "rat": 5, "seal_guard": 4, "boss": 5, "warden": 5, "overseer": 5, "sporeling": 4, "crawler": 4,
                "dwarf_guard": 11, "forge_sentinel": 12, "fortress_castellan": 13,
                "bastion_captain": 11, "furnace_keeper": 12}
ENEMIES.update({kind: (mob.hp, mob.attack) for kind, mob in MONSTERS.items()})
ENEMY_LEVELS.update({kind: mob.level for kind, mob in MONSTERS.items()})
ENEMY_MOVESETS.update({kind: mob.moveset for kind, mob in MONSTERS.items()})
ELITE_SKILLS = {"boss": ("quake", 4), "warden": ("mend", 3),
                "seal_guard": ("mend", 4), "overseer": ("quake", 3),
                "bastion_captain": ("quake", 4), "furnace_keeper": ("mend", 3),
                "fortress_castellan": ("quake", 3)}
FORTRESS_ENEMIES = frozenset(("dwarf_guard", "forge_sentinel", "fortress_castellan"))
DIRECTIONS = ("strike", "magic", "distract")
ATTACKS = ("attack", "strike", "magic")
SIGN_DAMAGE = {"ward": -4, "frailty": 3, "foe_barrier": -4, "foe_exposed": 3}


def scale_divine_effect(amount, trust):
    return (amount * trust + 99) // 100


@dataclass
class Actor:
    actor_id: str
    kind: str
    hp: int
    max_hp: int
    damage: int
    armor: int = 0
    potions: int = 0
    gold: int = 0
    level: int = 1
    xp: int = 0
    trips: int = 0
    specialization: str | None = None
    class_deferrals: int = 0
    next_ability_round: int = 0
    guild_training: int = 0
    distraction: float = 0.0
    skill_bonuses: dict = field(default_factory=dict)
    aptitudes: dict = field(default_factory=dict)
    last_respec_at: float | None = None
    skill_experience: dict[str, int] = field(default_factory=dict)
    learned_spells: list[str] = field(default_factory=list)
    last_spell_lesson_tick: int | None = None
    pet: str | None = None
    pet_rank: int = 0
    pet_training_trip: int | None = None

    @property
    def next_level_xp(self) -> int | None:
        return next_level_xp(self.level)


@dataclass(frozen=True)
class Event:
    seq: int
    tick: int
    kind: str
    actor_id: str
    details: dict
    occurred_at_ms: int | None = None


@dataclass
class Combat:
    enemy_id: str
    encounter_id: int
    round_id: int
    start_tick: int
    deadline: float
    revision: int = 0
    choices: dict = field(default_factory=dict)
    assistance: dict = field(default_factory=dict)
    group_required: bool = False
    room_slot: int | None = None
    sign_effects: dict = field(default_factory=dict)
    pet_support: dict = field(default_factory=dict)
    healer_support: dict = field(default_factory=dict)
    reward_level_cap: int | None = None
    reward_scale: tuple[int, int] | None = None
    companions: tuple[str, ...] = ()
    bounty: int = 0
    previous_actions: dict = field(default_factory=dict)
    previous_damage: dict = field(default_factory=dict)
    movesets: dict[str, str] = field(default_factory=dict)
    caster_support: dict[str, str] = field(default_factory=dict)
    support_spell_ready: dict[str, int] = field(default_factory=dict)
    resources: dict = field(default_factory=dict)
    support_resource_costs: dict = field(default_factory=dict)
    rear_line: list[str] = field(default_factory=list)
    spell_variety: tuple | None = None
    previous_spell: str | None = None


class World:
    SIGNS_LIMIT = 256  # максимум запомненных знаков; самые старые вытесняются

    def sign_disposition(self):
        recent = list(self._signs.values())[-32:]
        if len(recent) < 3:
            return "unknown"
        helpful = sum(event.details["kind_of_sign"] == "positive" for event in recent)
        if helpful * 3 >= len(recent) * 2:
            return "helpful"
        if helpful * 3 <= len(recent):
            return "harsh"
        return "mixed"

    def __init__(self, seed=0):
        self.balance = DEFAULT_BALANCE
        self.rng = Random(seed)
        self.tick = 0
        self.phase_clock: World | None = None
        self.hero = Actor("hero", "hero", 100, 100, 8, armor=1, gold=self.balance.starting_gold, potions=1)
        self.gear = GearModifiers()
        self.actors = {"hero": self.hero}
        self.events: list[Event] = []
        self.event_offset = 0
        self.event_clock = None
        self.gold_changed = None
        self.archive_events = None
        self.season_event = None
        self.combat: Combat | None = None
        self.rage = None
        self.paused = False
        self.location = "town"
        self.underground = False
        self.encounters = 0
        self.boss_rewarded = False
        self.prana = 100
        self.sign_ready_tick = 0
        self.pending_sign: Event | None = None
        self.sign_effects = {}
        self.status_effects: dict[str, ActiveEffect] = {}
        self.life_event = None
        self._signs: dict[str, Event] = {}
        self.recovery_end_tick = 0
        self.healing_ready_tick = 0
        self.regeneration_ready_tick = None
        self._class_offer_trip = 0

    @property
    def night_ticks_left(self):
        tick = self.phase_clock.tick if self.phase_clock is not None else self.tick
        phase = tick % DAY_CYCLE_TICKS
        return DAY_CYCLE_TICKS - phase if phase >= DAYLIGHT_TICKS else 0

    @property
    def local_night_ticks_left(self):
        return 0 if self.underground else self.night_ticks_left

    def record(self, kind, actor_id, **details):
        occurred_at_ms = int(self.event_clock() * 1000) if self.event_clock is not None else None
        event = Event(self.event_offset + len(self.events) + 1, self.tick, kind, actor_id, details, occurred_at_ms)
        self.events.append(event)
        if self.season_event:
            self.season_event(event)
        return event

    def start_combat(self, kind="training", now=0.0, *, level=None, stats=None, group_required=False,
                     room_slot=None, reward_level_cap=None, reward_scale=None, companions=(), bounty=0):
        if self.paused or self.combat or self.recovery_end_tick or self.hero.hp <= 0:
            raise ValueError("encounter unavailable")
        hp, damage = stats or ENEMIES[kind]
        self.encounters += 1
        enemy_id = "boss" if kind == "boss" else f"{kind}-{self.encounters}"
        self.actors[enemy_id] = Actor(enemy_id, kind, hp, hp, damage, level=level or ENEMY_LEVELS[kind])
        self.location = kind
        self.hero.distraction = 0
        self.hero.next_ability_round = 0
        self.combat = Combat(enemy_id, self.encounters, 1, self.tick, now + ROUND_TIMEOUT,
                             group_required=group_required, room_slot=room_slot, reward_level_cap=reward_level_cap,
                             reward_scale=reward_scale, companions=tuple(companions), bounty=bounty)
        self.record("encounter_started", enemy_id, encounter_id=self.encounters, level=self.actors[enemy_id].level)
        return enemy_id

    def _opponent(self, actor_id):
        if not self.combat or actor_id not in ("hero", self.combat.enemy_id):
            raise ValueError("actor outside combat")
        return self.actors[self.combat.enemy_id] if actor_id == "hero" else self.hero

    def combat_facts(self, actor_id):
        enemy = self._opponent(actor_id)
        actor = self.actors[actor_id]
        return dict(hp=actor.hp, max_hp=actor.max_hp, enemy_hp=enemy.hp, resource=self.combat_resource(actor),
                    enemy_max_hp=enemy.max_hp, enemy_kind=enemy.kind,
                    potions=actor.potions, exit_available="flee" in self.combat_options(actor_id))

    def enemy_combat_facts(self):
        fight = self.combat
        actor = self.actors[fight.enemy_id]
        return {
            **self.combat_facts(actor.actor_id),
            "creature": actor.kind,
            "round": fight.round_id,
            "previous_action": fight.previous_actions.get(actor.actor_id),
            "opponent_previous_action": fight.previous_actions.get("hero"),
            "previous_damage_taken": fight.previous_damage.get(actor.actor_id, 0),
            "elite_skill": self.elite_skill(),
            "can_finish_opponent": self.hero.hp <= self.attack_damage(actor, self.hero, "attack"),
        }

    def combat_options(self, actor_id):
        opponent = self._opponent(actor_id)
        actor = self.actors[actor_id]
        if actor.kind == "training":
            return ()
        if actor is self.hero and self.rage_active:
            return ("attack",)
        actions = ["attack", "defend"]
        if opponent.kind != "training" and (actor is self.hero or (
                actor.kind not in FORTRESS_ENEMIES and actor.kind != "boss" and not self.combat.group_required)):
            actions.append("flee")
        if actor.potions and self.potion_health(actor):
            actions.append("potion")
        if actor is self.hero and self.combat.round_id >= actor.next_ability_round:
            if actor.specialization:
                actions.extend(self.ready_class_abilities())
            elif self.location == "training":
                actions.extend(action for action in DIRECTIONS if action != "magic")
        return tuple(actions)

    def combat_token(self, actor_id):
        self._opponent(actor_id)
        fight = self.combat
        return (fight.encounter_id, fight.round_id, fight.revision, actor_id)

    def submit(self, actor_id, token, action, now):
        fight = self.combat
        if self.paused or not fight or now >= fight.deadline or actor_id in fight.choices:
            return False
        if actor_id not in ("hero", fight.enemy_id) or token != self.combat_token(actor_id):
            return False
        if action not in self.combat_options(actor_id):
            return False
        fight.choices[actor_id] = action
        return True

    def set_paused(self, paused, now):
        if self.paused == paused:
            return
        self.paused = paused
        if self.combat:
            self._invalidate_combat()
            if not paused:
                self.combat.deadline = now + ROUND_TIMEOUT

    def _invalidate_combat(self):
        self.combat.revision += 1
        self.combat.spell_variety = None
        self.combat.choices.clear()
        self.combat.assistance.clear()
        self.combat.pet_support.clear()
        self.combat.healer_support.clear()
        self.combat.caster_support.clear()
        self.combat.support_resource_costs.clear()
        self.combat.rear_line.clear()

    def combat_resource(self, actor=None, *, member=None):
        actor = actor or self.hero
        fight = self.combat
        return resource_status(actor, fight.round_id, fight.resources, member=member) if fight else resource_status(actor)

    def hero_ability_cost(self, action, spell=None):
        if spell:
            return spell.mana_cost
        if self.hero.specialization == "class_mage" and action == "magic" and "household_spell" not in self.hero.learned_spells:
            return None
        return CLASS_COSTS.get(self.hero.specialization, {}).get(action)

    def ready_class_abilities(self):
        resource = self.combat_resource()
        if not resource:
            return ()
        return tuple(action for action in class_combat_abilities(self.hero)
                     if (cost := self.hero_ability_cost(action, self.hero_spell(action))) is not None
                     and cost <= resource["current"] and (action != "first_aid" or self.first_aid_health()))

    def resource_costs(self, actions, *, incoming=0):
        return {action: cost for action in actions
                if (cost := self.hero_ability_cost(action, self.hero_spell(action, incoming=incoming)))}

    def hero_spell(self, action, *, guarded=None, incoming=0, variety=None, previous=None):
        fight = self.combat
        resource = self.combat_resource() if fight else None
        if not resource or resource["kind"] != "mana":
            return None
        mana = resource["current"]
        if action == "magic":
            guarded = fight.previous_actions.get(fight.enemy_id) == "defend" if guarded is None else guarded
            return best_spell(self.hero, ATTACK_EFFECTS, guarded=guarded, interrupt=self.elite_skill() == "mend",
                              mana=mana, variety=variety, previous=previous)
        if action == "first_aid":
            return best_spell(self.hero, HEAL_EFFECTS, deficit=self.hero.max_hp - self.hero.hp, mana=mana)
        if action == "defend" and incoming > 1 and fight.round_id >= self.hero.next_ability_round:
            return best_spell(self.hero, WARD_EFFECTS, incoming=incoming, mana=mana)
        return None

    def support_spell(self, member, caster, action):
        fight = self.combat
        resource = self.combat_resource(caster, member=member)
        if not resource or resource["kind"] != "mana" or fight.round_id < fight.support_spell_ready.get(member, 0):
            return None
        mana = resource["current"]
        if action == "assist_heal":
            return best_spell(caster, HEAL_EFFECTS, deficit=self.hero.max_hp - self.hero.hp, mana=mana)
        if action == "assist_guard":
            return best_spell(caster, WARD_EFFECTS, incoming=self.actors[fight.enemy_id].damage, mana=mana)
        if action in ("assist_attack", "assist_spell"):
            enemy_action = fight.choices.get(fight.enemy_id, fight.previous_actions.get(fight.enemy_id))
            return best_spell(caster, ATTACK_EFFECTS, guarded=enemy_action == "defend",
                              interrupt=self.elite_skill() == "mend", mana=mana)
        return None

    def support_offer(self, member, caster, action):
        spell = self.support_spell(member, caster, action)
        return spell, spell.mana_cost if spell else SUPPORT_COSTS.get(action, 0)

    def support_costs(self, member, caster, actions):
        return {action: cost for action in actions if (cost := self.support_offer(member, caster, action)[1])}

    def set_support_spell(self, member, caster, action, *, lessons=()):
        spell, cost = self.support_offer(member, caster, action)
        if cost:
            resource = self.combat_resource(caster, member=member)
            if not resource or resource["current"] < cost:
                return "assist_attack" if action in {"assist_attack", "assist_spell", "assist_focus"} else "assist_guard"
            if ("conserve_resource" in lessons and action in {"assist_attack", "assist_spell"}
                    and resource["current"] - cost < resource["max"] / 3
                    and self.elite_skill() != "mend" and self.actors[self.combat.enemy_id].hp > cost):
                return "assist_attack"
            self.combat.support_resource_costs[member] = (resource, cost)
        if spell:
            self.combat.caster_support[member] = spell.id
            return "assist_spell" if spell.effect in ATTACK_EFFECTS else action
        return action

    @property
    def rage_active(self):
        return bool(self.rage and self.combat and self.rage["encounter_id"] == self.combat.encounter_id
                    and self.tick < self.rage["until_tick"])

    def start_rage(self):
        fight = self.combat
        enemy = self.actors[fight.enemy_id]
        self._invalidate_combat()
        self.rage = {"encounter_id": fight.encounter_id, "enemy": enemy.kind, "until_tick": self.tick + RAGE_TICKS,
                     "outgoing_bonus": max(10, round(.6 * self.hero.damage)),
                     "incoming_bonus": max(5, round(.6 * enemy.damage)), "rounds": 0, "damage_taken": 0}

    def apply_status(self, slot, effect_id, source, *, replace_existing=False, reason=None):
        if slot in self.status_effects and not replace_existing:
            return
        effect = EFFECTS[effect_id]
        expires = None if effect.seconds is None else self.tick + int(effect.seconds / TICK_SECONDS)
        previous = self.status_effects.get(slot)
        if previous and previous.effect_id in LIFE_EFFECTS and previous.effect_id != effect_id:
            self.remove_status(slot, reason="replaced")
        self.status_effects[slot] = ActiveEffect(effect_id, source, expires, effect.level, self.tick, reason)
        if not previous or previous.effect_id != effect_id or effect_id not in LIFE_EFFECTS:
            details = {"reason": reason, "level": effect.level} if effect_id in LIFE_EFFECTS else {}
            event = self.record("status_applied", source, effect_id=effect_id, slot=slot, expires_tick=expires, **details)
            if details and self.life_event:
                self.life_event(event)

    def apply_life_status(self, effect_id, reason):
        effect = LIFE_EFFECTS[effect_id]
        self.apply_status(effect.slot, effect_id, "hero", replace_existing=True, reason=reason)

    def remove_status(self, slot, *, reason, effects=None):
        active = self.status_effects.get(slot)
        if active and (effects is None or active.effect_id in effects):
            del self.status_effects[slot]
            if active.effect_id in LIFE_EFFECTS:
                event = self.record("status_removed", "hero", effect_id=active.effect_id, slot=slot, reason=reason)
                if self.life_event:
                    self.life_event(event)
            return active
        return None

    def set_status_timer(self, slot, seconds):
        if active := self.status_effects.get(slot):
            expires = self.tick + int(seconds / TICK_SECONDS) if seconds is not None else None
            self.status_effects[slot] = replace(active, expires_tick=expires)

    def drink_tavern_beer(self):
        before = self.status_effects.get("drink")
        level = before.level if before else None
        if level == 3:
            return False
        self.apply_life_status(("tipsy", "drunk", "legless")[level or 0], "tavern_drink")
        return True

    @property
    def intoxication(self):
        drink = self.status_effects.get("drink")
        return (drink.level or 0) if drink else 0

    def effect_modifier(self, stat, *related):
        names = (stat, *related)
        total = sum(EFFECTS[active.effect_id].bonus(name) for _, active in self.local_status_effects()
                    for name in names)
        if stat == "incoming":
            return max(-MAX_INCOMING_REDUCTION, total)
        limit = STATUS_BONUS_LIMITS.get(stat)
        return min(limit, total) if limit is not None else total

    def local_status_effects(self):
        return ((slot, active) for slot, active in self.status_effects.items()
                if not self.underground or active.effect_id != "sleepless")

    def travel_multiplier(self, weather_speed):
        weather = self.status_effects.get("weather")
        wet_delay = LIFE_EFFECTS["soaked"].bonus("travel_time") if weather and weather.effect_id == "soaked" else 0
        if wet_delay:
            weather_speed = max(.7, weather_speed / (1 + wet_delay / 100))
        other_delay = self.effect_modifier("travel_time") - wet_delay
        return (1 + other_delay / 100) / weather_speed

    def _tick_status_effects(self):
        self._tick_regeneration()
        for slot, active in tuple(self.status_effects.items()):
            if active.expires_tick is None:
                continue
            remaining = active.expires_tick - self.tick
            if remaining >= 0 and self.hero.hp > 0 and not self.recovery_end_tick:
                effect = EFFECTS[active.effect_id]
                if effect.stat == "burn" and remaining % int(15 / TICK_SECONDS) == 0:
                    self.hero.hp = max(1, self.hero.hp - self.hero.max_hp * effect.modifier // 100)
            if remaining <= 0:
                self.remove_status(slot, reason="expired")
                if active.effect_id in ("drunk", "legless"):
                    self.apply_life_status("hangover", "after_drinking")

    def _tick_regeneration(self):
        active = [status for status in self.status_effects.values()
                  if EFFECTS[status.effect_id].bonus("regeneration") > 0
                  and (status.expires_tick is None or self.tick <= status.expires_tick)]
        if not (active or self.gear.regen):
            self.regeneration_ready_tick = None
            return
        interval = int(60 / TICK_SECONDS)
        if self.regeneration_ready_tick is None:
            start = min((status.granted_tick for status in active), default=self.tick - 1)
            elapsed = max(0, self.tick - start - 1)
            self.regeneration_ready_tick = start + (elapsed // interval + 1) * interval
        if self.tick < self.regeneration_ready_tick:
            return
        self.regeneration_ready_tick = self.tick + interval
        if self.hero.hp > 0 and not self.recovery_end_tick:
            modifier = min(STATUS_BONUS_LIMITS["regeneration"],
                           sum(EFFECTS[status.effect_id].bonus("regeneration") for status in active))
            self.hero.hp = min(self.hero.max_hp, self.hero.hp + self.hero.max_hp * (modifier + self.gear.regen) // 100)

    def advance(self, now):
        if self.paused:
            return
        self.tick += 1
        self._tick_status_effects()
        if self.recovery_end_tick and self.tick >= self.recovery_end_tick:
            self.recovery_end_tick = 0
            self.hero.hp = max(1, self.hero.hp)
            self.record("recovered", "hero", hp=self.hero.hp, location=RECOVERY_DESTINATION)
        fight = self.combat
        if not fight or self.tick - fight.start_tick < ROUND_TICKS:
            return
        if (len(fight.choices) == 2 or now >= fight.deadline
                or ("hero" in fight.choices and self.actors[fight.enemy_id].kind == "training")):
            self._resolve_round(now)

    def elite_skill(self):
        fight = self.combat
        if fight is None or not fight.group_required:
            return None
        special = ELITE_SKILLS.get(self.actors[fight.enemy_id].kind)
        if special is None:
            return None
        skill, interval = special
        return skill if fight.round_id % interval == 0 else None

    def attack_damage(self, actor, target, action, defending=False, *, guarding=False, opening=None, spell=None):
        if actor.kind == "training":
            return 0
        mastery = skill_rank(actor.skill_experience.get(action, 0))
        opening = bool(actor.distraction) if opening is None else opening
        strength = actor.damage + actor.guild_training + actor.aptitudes.get("brawn", 0) // 2
        if action == "strike":
            strength = (12 if actor.specialization else 8) + actor.aptitudes.get("brawn", 0)
        elif action == "magic":
            strength = (10 if actor.specialization else 6) + actor.aptitudes.get("magic", 0)
            if actor.specialization == "class_knight":
                strength = 6 + actor.aptitudes.get("magic", 0) // 2
            elif actor is self.hero and (spell := spell or self.hero_spell(action, guarded=defending or None)):
                strength = spell.power + spell_bonus(actor, spell) + actor.level // 3
        strength += actor.skill_bonuses.get(action, 0) + mastery
        if actor.specialization == "class_hunter" and opening:
            strength += 2 + 2 * skill_rank(actor.skill_experience.get("distract", 0))
            defending = False
        if actor is self.hero:
            strength += self.gear.vs_kind.get(target.kind, 0)
            if action in ATTACKS:
                strength += getattr(self.gear, action)
            strength += self.effect_modifier("damage", "magic" if action == "magic" else "physical")
        else:
            strength = self._night_scale(strength, NIGHT_MOB_ATTACK_PERCENT)
        if defending:
            if not (spell and spell.effect == "pierce") and (
                    action != "magic" or actor.specialization != "class_mage" or mastery < 3):
                strength = (strength * (4 + mastery) // 7 if action == "magic" and actor.specialization == "class_mage"
                            else strength // 2)
                strength -= int(target.guild_training >= 2) + target.skill_bonuses.get("defend", 0)
                if target is self.hero:
                    strength += self.effect_modifier("guard")
        armor = target.armor + (self.gear.guard if target is self.hero and guarding else 0)
        if action == "strike" and actor.specialization == "class_knight":
            armor -= min(max(0, armor), 2 + mastery)
        damage = max(1, strength - armor)
        if actor is self.hero:
            damage = self._night_scale(damage, FATIGUE_ATTACK_PERCENT)
            if self.rage_active:
                damage += self.rage["outgoing_bonus"]
        return damage

    def hero_damage_taken(self, damage):
        bonus = self.rage["incoming_bonus"] if self.rage_active else 0
        return max(1, damage + self.effect_modifier("incoming") + bonus - self.gear.incoming) if damage else 0

    @staticmethod
    def ability_guard(actor, action, damage):
        if action == "first_aid" and actor.specialization == "class_healer":
            return damage - damage // 2
        if action == "distract" and actor.specialization == "class_hunter":
            return damage - damage // 4
        return damage

    def fatigue_damage_taken(self, damage):
        return self._night_scale(damage, FATIGUE_INCOMING_PERCENT)

    def recover_at_night(self, actor):
        remaining = self.local_night_ticks_left
        if not remaining or not 0 < actor.hp < actor.max_hp:
            return
        night_length = DAY_CYCLE_TICKS - DAYLIGHT_TICKS
        elapsed = night_length - remaining
        budget = actor.max_hp * NIGHT_RECOVERY_PERCENT // 100
        amount = budget * (elapsed + 1) // night_length - budget * elapsed // night_length
        actor.hp = min(actor.max_hp, actor.hp + amount)

    def quake_damage(self, enemy):
        return self._night_scale(8 + enemy.level, NIGHT_MOB_ATTACK_PERCENT)

    def _night_scale(self, amount, modifier):
        return max(1, self._scale(amount, modifier)) if amount > 0 and self.local_night_ticks_left else amount

    def _round_spell_objects(self, fight):
        casters = sorted({actor for actor, action in fight.choices.items() if action == "magic"} |
                         {actor for actor, action in fight.assistance.items() if action == "assist_spell"})
        if not casters:
            return []
        recent = {actor: [] for actor in casters}
        for event in reversed(self.events):
            if event.kind != "round_resolved":
                continue
            if event.details.get("encounter_id") != fight.encounter_id:
                break
            for spell in event.details.get("spell", ()):
                if (seen := recent.get(spell["actor"])) is not None and len(seen) < 2:
                    seen.append(spell["object"])
            if all(len(seen) == 2 for seen in recent.values()):
                break
        # Presentation samples from the battle's state without advancing its RNG.
        visual_rng = Random(0)
        visual_rng.setstate(self.rng.getstate())
        return [{"actor": actor, "object": "arcane_bolt" if actor in fight.caster_support else
                 "knight_spark" if actor == "hero" and self.hero.specialization == "class_knight" else
                 visual_rng.choice([item for item in PROJECTILE_BASES if item not in recent[actor]])}
                for actor in casters]

    def _round_presentation(self, fight, enemy, escaped):
        movesets = {actor: fight.movesets.get(actor, "blunt")
                    for actor in ("hero", *fight.companions, *fight.assistance)}
        if moveset := ENEMY_MOVESETS.get(enemy.kind):
            movesets[enemy.actor_id] = moveset
        care = {actor: self.care_visual() for actor, action in fight.choices.items() if action == "first_aid"}
        if not escaped:
            care.update({actor: "bandage" for actor, action in fight.assistance.items() if action == "assist_heal"})
        return {"movesets": movesets, "spell": [] if escaped else self._round_spell_objects(fight), "care": care}

    def _resolve_round(self, now):
        fight = self.combat
        hero_hp_before = self.hero.hp
        participants = (self.hero, self.actors[fight.enemy_id])
        choices = fight.choices
        raging = self.rage_active
        if raging:
            choices["hero"] = "attack"
        for actor in participants:
            if actor.kind == "training":
                choices[actor.actor_id] = "idle"
            elif actor.actor_id not in choices:
                choices[actor.actor_id] = "defend"
                self.record("decision_timeout", actor.actor_id)
        escaped = []
        first_aid = 0
        hero_drank_potion = False
        hero_opening = bool(self.hero.distraction)
        hero_spell = self.hero_spell(choices["hero"], guarded=choices[fight.enemy_id] == "defend" and not hero_opening,
                                     variety=fight.spell_variety, previous=fight.previous_spell)
        enemy_hp_before = self.actors[fight.enemy_id].hp
        spells_cast = {}
        resources_spent = {}
        for actor in participants:
            action = choices[actor.actor_id]
            bonus = actor.distraction
            actor.distraction = 0.0
            if action == "potion":
                if self.drink_potion(actor) and actor is self.hero:
                    hero_drank_potion = True
            if action == "first_aid":
                first_aid = self._apply_healing(actor, self.first_aid_health())
            if action in (*DIRECTIONS, "first_aid"):
                spell = hero_spell if actor is self.hero else None
                wait = spell.rounds if spell else ability_wait(actor, action)
                actor.next_ability_round = fight.round_id + wait + self.effect_modifier("ability_wait")
                if action == "distract":
                    actor.distraction = 1.0 if actor.specialization else 0.8
            if action == "flee":
                chance = bonus or .6 + .05 * actor.aptitudes.get("agility", 0)
                if actor is self.hero:
                    chance += (self.effect_modifier("escape") + self.gear.flee) / 100
                if self.rng.random() < chance:
                    escaped.append(actor.actor_id)
        damage = {}
        skill = None
        party_healing = 0
        uncovered_damage = 0
        opening_exploited = False
        if not escaped:
            for actor in participants:
                action = choices[actor.actor_id]
                if action not in ATTACKS:
                    continue
                target = self._opponent(actor.actor_id)
                target_action = choices[target.actor_id]
                defending = target_action == "defend"
                if actor is self.hero and hero_opening and defending:
                    opening_exploited = True
                    defending = False
                damage[target.actor_id] = self.attack_damage(
                    actor, target, action, defending, guarding=target_action in ("defend", "flee"),
                    opening=actor is self.hero and hero_opening, spell=hero_spell if actor is self.hero else None)
            attack_power = {"assist_attack": 2, "assist_spell": 3, "assist_shoot": 3, "assist_hunt": 4}
            support = {member: SPELLS[spell] for member, spell in fight.caster_support.items()
                       if member in fight.assistance}
            for member, spell in support.items():
                fight.support_spell_ready[member] = fight.round_id + spell.rounds
                spells_cast[member] = spell.id
            for member, (resource, cost) in fight.support_resource_costs.items():
                if member in fight.assistance:
                    if spent := spend_resource(fight.resources, member, fight.round_id, resource, cost):
                        resources_spent[member] = spent
            attacks = sum(attack_power.get(action, 0) for action in fight.assistance.values())
            attacks += sum(max(1, spell.power // 4) for spell in support.values() if spell.effect in ATTACK_EFFECTS)
            guards = sum(action == "assist_guard" for action in fight.assistance.values())
            guards += sum(spell.power // 2 for spell in support.values() if spell.effect in WARD_EFFECTS)
            healing = sum(fight.healer_support.get(member, 3) for member, action in fight.assistance.items()
                          if action == "assist_heal")
            healing += sum(spell.power // 2 for spell in support.values() if spell.effect in HEAL_EFFECTS)
            if attacks:
                attacks = max(1, attacks + self.effect_modifier("party_damage"))
                attacks = self._night_scale(attacks, FATIGUE_ATTACK_PERCENT)
                guarded = choices[fight.enemy_id] == "defend"
                pet_damage = fight.pet_support.get("rat", 0) + (fight.pet_support.get("bat", 0) if guarded else 0)
                piercing = sum(max(1, spell.power // 4) for spell in support.values() if spell.effect == "pierce")
                damage[fight.enemy_id] = damage.get(fight.enemy_id, 0) + pet_damage + (
                    max(1, (attacks - piercing) // 2) + piercing if guarded else attacks)
            elif choices["hero"] in ATTACKS:
                pet_damage = fight.pet_support.get("rat", 0)
                if choices[fight.enemy_id] == "defend":
                    pet_damage += fight.pet_support.get("bat", 0)
                if pet_damage:
                    damage[fight.enemy_id] += pet_damage
            if "hero" in damage:
                pet_guard = fight.pet_support.get("boar", 0)
                uncovered_damage = max(1, damage["hero"] - pet_guard)
                damage["hero"] = max(1, damage["hero"] - guards - pet_guard)
            party_healing = self.restore_health(self.hero, percent=28 if fight.healer_support else 5, amount=healing)
            enemy = participants[1]
            # Elite wards need a companion's intervention to break each round.
            if fight.group_required and not fight.assistance:
                damage.pop(enemy.actor_id, None)
                opening_exploited = False
            skill = self.elite_skill()
            if skill == "quake":
                burst = self.quake_damage(enemy)
                uncovered_damage += burst // 3 if choices["hero"] == "defend" else burst
                if guards or choices["hero"] == "defend":
                    burst //= 3
                damage["hero"] = damage.get("hero", 0) + burst
            elif skill == "mend":
                if attacks or (hero_spell and hero_spell.effect == "interrupt"):
                    skill = "mend_interrupted"
                else:
                    enemy.hp = min(enemy.max_hp, enemy.hp + 7 + 2 * enemy.level)
        if "hero" in damage:
            damage["hero"] = self.hero_damage_taken(damage["hero"])
        if uncovered_damage:
            uncovered_damage = max(1, self.hero_damage_taken(uncovered_damage)
                                   + sum(effect["modifier"] for effect in self.sign_effects.values()))
        self._apply_sign_damage(damage, "hero", self.sign_effects)
        self._apply_sign_damage(damage, fight.enemy_id, fight.sign_effects)
        companion_damage = {}
        allies = tuple(member for member in fight.companions if member in fight.assistance
                       and (skill == "quake" or member not in fight.rear_line))
        hero_rear = "hero" in fight.rear_line
        if allies and damage.get("hero") and (skill == "quake" or hero_rear or fight.round_id % 3 == 0):
            member = allies[(fight.round_id // 3 - 1) % len(allies)]
            amount = max(1, damage["hero"] * (2 if hero_rear and skill != "quake" else 1)
                         // (3 if hero_rear and skill != "quake" else 2))
            companion_damage[member] = self.fatigue_damage_taken(amount)
            damage["hero"] = max(0, damage["hero"] - amount)
            uncovered_damage -= max(1, uncovered_damage // 2)
        if "hero" in damage:
            damage["hero"] = self.fatigue_damage_taken(damage["hero"])
        party_guard = max(0, min(self.hero.hp, self.fatigue_damage_taken(uncovered_damage))
                          - min(self.hero.hp, damage.get("hero", 0)))
        ability_guard = 0
        if "hero" in damage and (choices["hero"] != "first_aid" or first_aid):
            guarded = self.ability_guard(self.hero, choices["hero"], damage["hero"])
            ability_guard = damage["hero"] - guarded
            damage["hero"] = guarded
        if not escaped:
            if choices["hero"] == "defend" and (ward := self.hero_spell("defend", incoming=damage.get("hero", 0))):
                hero_spell = ward
                absorbed = min(max(0, damage["hero"] - 1), ward.power + spell_bonus(self.hero, ward))
                damage["hero"] -= absorbed
                ability_guard += absorbed
                self.hero.next_ability_round = fight.round_id + ward.rounds
        if hero_spell and (not escaped or choices["hero"] == "first_aid"):
            spells_cast["hero"] = hero_spell.id
        if (not escaped or choices["hero"] in {"first_aid", "distract"}) and (
                cost := self.hero_ability_cost(choices["hero"], hero_spell)):
            if spent := spend_resource(fight.resources, "hero", fight.round_id, self.combat_resource(), cost):
                resources_spent["hero"] = spent
        for actor_id, amount in damage.items():
            target = self.actors[actor_id]
            target.hp = max(0, target.hp - amount)
        if raging:
            self.rage["rounds"] += 1
            self.rage["damage_taken"] += min(hero_hp_before, damage.get("hero", 0))
        enemy = participants[1]
        if not escaped and self.hero.hp:
            for member, action in fight.assistance.items():
                if action in PARTY_BLESSINGS:
                    self.apply_status("party", action, member)
                    break
            if (enemy.kind in ELITE_SKILLS and choices[enemy.actor_id] in ATTACKS and damage.get("hero")
                    and "boss" not in self.status_effects and self.rng.randrange(4) == 0):
                self.apply_status("boss", self.rng.choice(tuple(BOSS_CURSES)), enemy.actor_id)
        presentation = self._round_presentation(fight, enemy, escaped)
        if hero_spell and hero_spell.effect in ATTACK_EFFECTS:
            for visual in presentation["spell"]:
                if visual["actor"] == "hero":
                    visual["object"] = "arcane_bolt"
        self.record("round_resolved", "hero", encounter_id=fight.encounter_id, enemy_id=fight.enemy_id,
                    round_id=fight.round_id, choices=dict(choices), damage=damage, escaped=escaped,
                    assistance=dict(fight.assistance), elite_skill=skill, room_slot=fight.room_slot,
                    enemy_defeated=enemy.hp == 0, hero_defeated=self.hero.hp == 0, hero_hp_before=hero_hp_before,
                    **({"enemy_hp_before": enemy_hp_before} if resources_spent else {}),
                    **presentation,
                    **({"potion_used": True} if hero_drank_potion else {}),
                    **({"opening_exploited": True} if opening_exploited else {}),
                    **({"companion_damage": companion_damage} if companion_damage else {}),
                    **({"party_healing": party_healing} if party_healing else {}),
                    **({"party_guard": party_guard} if party_guard else {}),
                    **({"ability_guard": ability_guard} if ability_guard else {}),
                    **({"spellbook_casts": spells_cast} if spells_cast else {}),
                    **({"resources_spent": resources_spent} if resources_spent else {}),
                    **({"first_aid": first_aid} if first_aid else {}))
        if escaped or self.hero.hp == 0 or enemy.hp == 0:
            self.combat = None
            if enemy.hp == 0:
                self._victory(enemy, fight.reward_level_cap, fight.companions, fight.bounty, fight.reward_scale)
            if self.hero.hp == 0:
                loss = self.hero.gold // 10
                self.change_gold(-loss, "defeat")
                self.recovery_end_tick = self.tick + RECOVERY_TICKS
                self.return_to_town()
                self.record("defeat", "hero", lost_gold=loss, destination=RECOVERY_DESTINATION)
            if enemy.kind != "boss":
                del self.actors[enemy.actor_id]
        else:
            fight.round_id += 1
            fight.start_tick = self.tick
            fight.deadline = now + ROUND_TIMEOUT
            fight.previous_actions = dict(choices)
            fight.previous_damage = dict(damage)
            fight.previous_spell = spells_cast.get("hero", fight.previous_spell)
            fight.spell_variety = None
            fight.choices.clear()
            fight.assistance.clear()
            fight.pet_support.clear()
            fight.healer_support.clear()
            fight.caster_support.clear()
            fight.support_resource_costs.clear()

    @staticmethod
    def sign_modifier(signs, name):
        return signs[name]["modifier"] if name in signs else 0

    def _apply_sign_damage(self, damage, target, signs):
        if target not in damage:
            return
        modifier = 0
        for name, effect in list(signs.items()):
            modifier += effect["modifier"]
            effect["hits"] -= 1
            if not effect["hits"]:
                del signs[name]
        damage[target] = max(1, damage[target] + modifier)

    def _victory(self, enemy, reward_level_cap=None, companions=(), bounty=0, reward_scale=None):
        if reward_level_cap is not None and self.hero.level > reward_level_cap:
            self.record("victory", "hero", enemy=enemy.actor_id, level=enemy.level, xp=0, gold=0,
                        rewards_suppressed=True)
            return
        xp = 10 + 2 * (enemy.level - ENEMY_LEVELS[enemy.kind])
        if enemy.kind == "boss":
            xp += 40
        elif enemy.kind in ELITE_SKILLS:
            xp += 15
        xp = max(4, xp)
        gold = self.balance.first_boss_gold if enemy.kind == "boss" and not self.boss_rewarded else 0
        if enemy.kind in ELITE_SKILLS and enemy.kind != "boss":
            gold = 5 + 2 * enemy.level
        if enemy.kind in FORTRESS_ENEMIES:
            gold = 6
        if enemy.kind != "training":
            gold += self.effect_modifier("monster_gold")
        if enemy.kind == "boss":
            self.boss_rewarded = True
        gold += bounty
        if reward_scale is not None:
            xp_multiplier, gold_multiplier = reward_scale
            xp = scale_reward(50 if enemy.kind in ELITE_SKILLS else 10, xp_multiplier)
            gold = scale_reward(gold, gold_multiplier)
        reward = self.distribute_rewards(xp, gold, companions)
        self.record("victory", "hero", enemy=enemy.actor_id, level=enemy.level,
                    max_hp=enemy.max_hp, attack=enemy.damage, **reward)

    def change_gold(self, amount, source):
        self.hero.gold += amount
        if amount and self.gold_changed is not None:
            self.gold_changed(source, amount)

    def distribute_rewards(self, xp, gold, companions, *, source="combat"):
        if companions:
            size = 1 + len(companions)
            xp, extra_xp = divmod(xp, size)
            gold, extra_gold = divmod(gold, size)
            shares = {member: {"xp": xp + int(index < extra_xp), "gold": gold + int(index < extra_gold)}
                      for index, member in enumerate(companions)}
        self.change_gold(gold, source)
        xp = self.award_xp(xp)
        return {"xp": xp, "gold": gold, **({"shares": shares} if companions else {})}

    def award_xp(self, xp):
        xp = self.adjusted_xp(xp)
        self._add_xp(xp)
        return xp

    def adjusted_xp(self, xp):
        if self.hero.next_level_xp is None:
            return 0
        modifier = self.effect_modifier("xp")
        return xp * (100 + modifier) // 100 if modifier > 0 else self._scale(xp, modifier)

    def _add_xp(self, xp):
        self.hero.xp += xp
        while (threshold := self.hero.next_level_xp) is not None and self.hero.xp >= threshold:
            self.hero.xp -= threshold
            self.hero.level += 1
            self.hero.max_hp += 5

    @staticmethod
    def _scale(amount, modifier):
        return (amount * (100 + modifier) + 50) // 100

    def return_to_town(self):
        if self.paused or self.combat:
            raise ValueError("cannot return during pause or combat")
        if self.location != "town":
            self.hero.trips += 1
            self.location = "town"
            self.record("trip_finished", "hero", trips=self.hero.trips)

    def class_options(self, *, animals=0):
        hero = self.hero
        if (self.paused or self.combat or self.recovery_end_tick or self.location != "town"
                or hero.specialization or hero.trips < self._class_offer_trip
                or (hero.level < 3 and hero.trips < 3)):
            return ()
        return class_candidates(hero.aptitudes, animals=animals) + (("defer_class",) if hero.class_deferrals < 2 else ())

    def select_class(self, action, *, animals=0):
        if action not in self.class_options(animals=animals):
            return False
        if action == "defer_class":
            self.hero.class_deferrals += 1
            self._class_offer_trip = self.hero.trips + 1
        else:
            self.hero.specialization = action
        self.record("class_decision", "hero", action=action)
        return True

    def first_aid_health(self):
        hero = self.hero
        mastery = skill_rank(hero.skill_experience.get("first_aid", 0))
        if hero.specialization == "class_knight":
            magic = hero.aptitudes.get("magic", 0)
            return self._healing_gain(hero, 8, 3 + magic // 2 + mastery)
        care = hero.aptitudes.get("care", 0)
        bonus = hero.skill_bonuses.get("healing", 0)
        if hero.specialization == "class_healer":
            spell = self.hero_spell("first_aid")
            learned = (spell.power + spell_bonus(hero, spell)) // 2 if spell else 0
            return self._healing_gain(hero, 28, hero.max_hp * (14 + 3 * mastery) // 100 + care + bonus + learned)
        medicine = 5 + care + bonus + mastery
        return self._healing_gain(hero, 10, medicine)

    def care_visual(self):
        return "knight_ward" if self.hero.specialization == "class_knight" else "bandage"

    def drink_potion(self, actor):
        gain = self.potion_health(actor)
        if not actor.potions or not gain:
            return False
        actor.potions -= 1
        self._apply_healing(actor, gain)
        return True

    def can_restore_health(self, actor):
        return actor is not self.hero or self.tick >= self.healing_ready_tick

    def start_healing_cooldown(self):
        self.healing_ready_tick = self.tick + int(self.balance.healing_cooldown_seconds / TICK_SECONDS)

    def potion_health(self, actor):
        medicine = actor.max_hp * 4 // 100 + int(actor.guild_training >= 3) + actor.skill_bonuses.get("healing", 0)
        return self._healing_gain(actor, 5, medicine, potion=True)

    def restore_health(self, actor, *, percent=5, amount=None, potion=False):
        return self._apply_healing(actor, self._healing_gain(actor, percent, amount, potion=potion))

    def _healing_gain(self, actor, percent, amount, *, potion=False):
        if not self.can_restore_health(actor):
            return 0
        ceiling = actor.max_hp * percent // 100
        gain = ceiling if amount is None else min(amount, ceiling)
        if actor is self.hero:
            modifier = self.effect_modifier("healing", "potion") if potion else self.effect_modifier("healing")
            gain = min(self._scale(gain, modifier), gain * (100 + STATUS_BONUS_LIMITS["healing"]) // 100)
            if gain > 0 and 2 * actor.hp < actor.max_hp:
                gain += self.gear.heal_low
        return min(actor.max_hp - actor.hp, gain)

    def _apply_healing(self, actor, gain):
        actor.hp += gain
        if gain and actor is self.hero:
            self.start_healing_cooldown()
        return gain

    def sign_available(self, trust):
        return bool(trust and not self.paused and not self.pending_sign
                    and self.tick >= self.sign_ready_tick and self.prana >= 25)

    def intervene(self, kind, request_id, now, *, extra_effects=None,
                  location=None, allow_healing=True, trust=100):
        if kind not in ("positive", "negative"):
            raise ValueError("unknown sign")
        if request_id in self._signs:
            return self._signs[request_id]
        hero = self.hero
        if not self.sign_available(trust):
            return None
        if kind == "positive":
            can_heal = (allow_healing and location != "temple" and not self.recovery_end_tick
                        and hero.hp > 0 and self.can_restore_health(hero))
            effects = ["heal"] if can_heal and hero.hp < hero.max_hp else ["gold_gain"]
        else:
            effects = []
            if hero.hp > 1:
                effects.append("lightning")
            if hero.gold > 0:
                effects.append("gold_loss")
        if extra_effects:
            effects.extend(extra_effects)
        if not effects:
            return None
        previous = next((event.details["effect"] for event in reversed(self._signs.values())
                         if event.details["kind_of_sign"] == kind), None)
        effect = self.rng.choice([name for name in effects if name != previous] or effects)
        details = {}
        if extra_effects and effect in extra_effects:
            details = extra_effects[effect](effect)
        elif effect == "heal":
            self._apply_healing(hero, scale_divine_effect(self._healing_gain(hero, 5, None), trust))
        elif effect == "lightning":
            hero.hp = max(1, hero.hp - scale_divine_effect(10, trust))
        elif effect == "gold_gain":
            self.change_gold(scale_divine_effect(5, trust), "divine")
        else:
            self.change_gold(-min(hero.gold, scale_divine_effect(5, trust)), "divine")
        self.prana -= 25
        self.sign_ready_tick = self.tick + SIGN_COOLDOWN_TICKS
        if self.combat:
            self._invalidate_combat()
        self.pending_sign = self.record("sign", "hero", request_id=request_id, kind_of_sign=kind,
                                        effect=effect, hp=hero.hp, gold=hero.gold, location=location, **details)
        self._signs[request_id] = self.pending_sign
        if len(self._signs) > self.SIGNS_LIMIT:
            # Вытеснение самых старых знаков: окно дедупликации request_id
            # и поиск предыдущего знака ограничиваются последними SIGNS_LIMIT.
            del self._signs[next(iter(self._signs))]
        return self.pending_sign

    def interpret(self, interpretation_id, sign_seq):
        if self.paused or not self.pending_sign or self.pending_sign.seq != sign_seq:
            return False
        if interpretation_id not in ("approval", "call_to_change", "trial", "unclear"):
            raise ValueError("unknown interpretation")
        self.record("sign_interpreted", "hero", sign_seq=self.pending_sign.seq,
                    interpretation_id=interpretation_id)
        self.pending_sign = None
        return True
