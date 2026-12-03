"""Versioned decision corpus and local learning lifecycle."""

import logging
import math
import os
from collections import OrderedDict, defaultdict
from copy import deepcopy
from dataclasses import asdict
from functools import cache
from hashlib import blake2s
from math import exp
from random import Random

from .decisions import ACTION_CATALOG, decision_options, gear_action
from .life_effects import learning_weight

FEATURE_VERSION = 3
PRIOR_VERSION = "2026-11-29.3"
PRIOR_SCORE_SCALE = 20
MAX_DELTA = .25
CORPUS_LIMIT = 384
EXEMPLAR_LIMIT = 96
QUARANTINE_LIMIT = 32
WARMUP_SECONDS = 600
TRAIN_SECONDS = 30
EPSILON = .03
PROBE_INTERVAL = 60
LOG = logging.getLogger(__name__)
FEATURE_NAMES = (
    "hp_fraction", "potions", "durability", "night", "quest_pressure", "elite_quake", "elite_mend",
    "gold", "level_gap", "route_ticks", "route_exposure", "bravery", "greed", "curiosity", "vanity",
    "stubbornness", "fear", "confidence", "trust", "prudence", "sociability",
    "prior_margin", "action", "action_intent", "situation", "priority", "enemy_kind",
    "incoming_damage", "enemy_hp_fraction", "own_hp_fraction",
    "interlocutor", "regard", "team_regard", "partner_help", "partner_success",
    "partner_setback", "belief_support", "magic_affinity", "strength_affinity",
    "agility_affinity", "animal_affinity",
    *(f"action_bit_{index}" for index in range(8)),
    "gear_domain", "gear_material", "gear_origin", "gear_moveset", "gear_affection", "gear_taste",
)
MEASURES = ("hp", "gold", "durability", "quests", "potions")
TEACHER_FACTS = (
    "hp", "max_hp", "potions", "own_health", "own_max_health", "durability", "durability_ratio",
    "enemy_kind", "elite_skill", "incoming_damage", "opponent_previous_action", "exit_available", "attack_damage",
    "routes", "candidates", "night", "quest_pressure", "interlocutor", "party_members", "impulse", "activity",
    "life_effects", "learning_modifier", "sign_lessons", "social_mood", "social_fatigue",
    "resource", "resource_costs", "previous_action", "opening", "guarded_damage", "first_aid_health",
    "first_aid_incoming", "specialization", "combat_lessons", "enemy_hp", "enemy_max_hp",
)
OBSERVED_NOTES = {
    ("surface_route", "familiar_route"): "На знакомой дороге мои вылазки обходились легче.",
    ("surface_route", "explore"): "На коротком пути мне удавалось сберечь время и силы.",
    ("party_combat", "assist_guard"): "В недавних боях прикрытие помогало беречь силы отряда.",
    ("party_combat", "assist_heal"): "В недавних боях лечение помогало беречь силы отряда.",
    ("combat", "defend"): "В некоторых боях мне помогало вовремя прикрыться.",
}


def _category(value):
    number = int.from_bytes(blake2s(str(value).encode(), digest_size=4).digest(), "big")
    return 2 * number / 0xffffffff - 1


def _bounded(value):
    return max(-1., min(1., value))


@cache
def _action_bits(action):
    marker = blake2s(action.encode(), digest_size=1).digest()[0]
    return tuple(1. if marker & (1 << bit) else -1. for bit in range(8))


def encode(observation, scores, prior, context):
    f = {**context, **observation.facts}
    t = observation.traits
    o = observation.outlook
    shared = (
        f.get("hp", 100) / max(1, f.get("max_hp", 100)),
        min(1, f.get("potions", 0) / 4),
        f.get("durability_ratio", 1), float(f.get("night", False)),
        f.get("quest_pressure", 0), float(f.get("elite_skill") == "quake"),
        float(f.get("elite_skill") == "mend"), min(1, f.get("gold", 0) / 200),
        _bounded((f.get("enemy_level", f.get("level", 1)) - f.get("level", 1)) / 8),
    )
    mind = tuple(value / 100 for value in (
        t.bravery, t.greed, t.curiosity, t.vanity, t.stubbornness, observation.fear,
        observation.confidence, observation.trust, o.prudence, o.sociability,
    ))
    peers = tuple(f.get("party_members", ()))
    peer_regard = sum(observation.relationships.get(peer, 50) - 50 for peer in peers) / (50 * max(1, len(peers)))
    belief = _bounded(sum(len(item.supports) - len(item.contradictions)
                          for item in observation.beliefs if item.established) / 4)
    affinities = tuple((observation.preferences.get(key, 50) - 50) / 50
                       for key in ("magic", "melee", "cunning"))
    animal = (f.get("animal_affinity", observation.preferences.get("animals", 50)) - 50) / 50
    rows = {}
    for option in decision_options(observation):
        action = option.action_id
        route = f.get("routes", {}).get(action, {})
        peer = f.get("interlocutors", {}).get(action, f.get("interlocutor", f.get("visitor")))
        related = tuple(memory for memory in observation.memories if peer is not None and peer in memory.tags)
        candidate = next((row for row in f.get("candidates", ()) if row.get("action") == action),
                         {}) if observation.situation == "gear_choice" else {}
        facets = candidate.get("facets", {})
        rows[action] = [
            *shared, min(1, route.get("ticks", 0) / 400), route.get("exposed_percent", 0) / 100,
            *mind, _bounded((scores.get(action, scores[prior] - PRIOR_SCORE_SCALE) - scores[prior])
                            / PRIOR_SCORE_SCALE),
            _category(gear_action(action) if candidate else action),
            _category(ACTION_CATALOG.get(action, option.reason_code)), _category(observation.situation),
            _category(o.priority), _category(f.get("enemy_kind", "")),
            min(1, f.get("incoming_damage", 0) / max(1, f.get("max_hp", 100))),
            f.get("enemy_hp", 100) / max(1, f.get("enemy_max_hp", 100)),
            f.get("own_health", f.get("hp", 100)) / max(1, f.get("own_max_health", f.get("max_hp", 100))),
            _category(peer) if peer is not None else 0.,
            (observation.relationships.get(peer, 50) - 50) / 50, peer_regard,
            min(1., sum(memory.outcome in {"covered_hero", "treated_hero", "took_hit_for_party",
                                          "gave_help", "received_help"} for memory in related) / 3),
            min(1., sum(memory.outcome in {"victory", "conversation", "guild_chat", "shared_victory"}
                       for memory in related) / 3),
            min(1., sum(memory.outcome in {"defeat", "escaped", "hire_declined", "shared_defeat"}
                       for memory in related) / 3),
            belief, *affinities, animal,
            *_action_bits(gear_action(action) if candidate else action),
            *(_category(facets[key]) if key in facets else 0. for key in ("domain", "material", "origin", "moveset")),
            candidate.get("affection", 0) / 30, _bounded(candidate.get("taste", 0)),
        ]
    return rows


def reward(outcome):
    return _bounded(
        outcome.get("hp", 0) / 50 + outcome.get("gold", 0) / 50
        + outcome.get("durability", 0) / 100 + outcome.get("potions", 0) * .06
        + outcome.get("quests", 0) * .75 - outcome.get("seconds", 0) / (120 + outcome.get("seconds", 0))
        + outcome.get("damage_dealt", 0) / 60 - .18 * outcome.get("escaped", 0)
        + outcome.get("ally_healing", 0) / 35 + outcome.get("ally_damage_prevented", 0) / 35
        - outcome.get("resource_spent", 0) / 100
        + .35 * outcome.get("social", 0) + outcome.get("relationship_delta", 0) / 35
        - outcome.get("defeat", 0) + .5 * outcome.get("gear_outcome", 0) + .2 * outcome.get("impulse_outcome", 0)
    )


def refine_scores(observation, scores, prior, context):
    """Различает близкие альтернативы, сохраняя базовое действие."""
    facts = {**context, **observation.facts}
    adjustments = {}
    hp = facts.get("hp", 100) / max(1, facts.get("max_hp", 100))
    potions = facts.get("potions", 0)
    if observation.situation in ("combat", "party_combat", "arena_combat"):
        incoming = facts.get("incoming_damage", 0) / max(1, facts.get("hp", 100))
        adjustments = {"defend": min(3, 8 * incoming), "potion": min(3, (1 - hp) * potions),
                       "assist_guard": 3 if facts.get("elite_skill") == "quake" else 0,
                       "assist_attack": 3 if facts.get("elite_skill") == "mend" else 0}
        if (resource := facts.get("resource")) and hp > .5:
            for action, cost in facts.get("resource_costs", {}).items():
                if resource["current"] - cost < resource["max"] / 3:
                    adjustments[action] = adjustments.get(action, 0) - 3 * cost / resource["max"]
    elif observation.situation in ("trade", "smith"):
        adjustments = {"buy_potion": 3 if not potions else 0,
                       "repair_gear": 3 * (1 - facts["durability_ratio"])}
    elif observation.situation in ("route", "surface_route"):
        adjustments = {
            action: -(route.get("ticks", 0) / 360
                      + route.get("exposed_percent", 0) / 50
                      * (1 + (1 - hp) + int(facts.get("night", False)) + facts.get("quest_pressure", 0)))
            for action, route in facts.get("routes", {}).items()
        }
        if observation.situation == "surface_route" and adjustments:
            scores = dict.fromkeys(scores, 0.)
    baseline = scores[prior] + adjustments.get(prior, 0)
    return {action: baseline if action == prior else min(score + adjustments.get(action, 0), baseline - .01)
            for action, score in scores.items()}


def sample_action(observation, scores, seed):
    temperature = (8 if observation.situation in {"arena_combat", "social_partner", "social_reply"} else 6)
    temperature += observation.traits.curiosity / 20
    previous = observation.facts.get("previous_action")
    adjusted = {action: score - (7 if action == previous else 0) for action, score in scores.items()}
    best = max(adjusted.values())
    return Random(f"character-choice:{seed}").choices(
        tuple(adjusted), weights=[exp((score - best) / temperature) for score in adjusted.values()],
    )[0]


class CharacterLearning:
    def __init__(self, seed, actor_id):
        self.seed = seed
        self.actor_id = actor_id
        self.seconds = 0.
        self.last_lesson = 0.
        self.last_train = 0.
        self.last_probe = -PROBE_INTERVAL
        self.last_practice = -WARMUP_SECONDS
        self.sequence = 0
        self.rows = OrderedDict()
        self.exemplars = OrderedDict()
        self.pending = {}
        self.quarantine = []
        self.seen_situations = set()
        self.telemetry = {}
        self.model = None
        self.model_failed = False
        self.future = None

    def count(self, key, n=1):
        self.telemetry[key] = self.telemetry.get(key, 0) + n

    def voice_rules(self):
        notes = list(self.model.active_rules if self.model is not None else ())[:2]
        observations = defaultdict(list)
        for row in self.rows.values():
            if row["outcome"] is not None:
                observations[row["situation"], row["action"]].append(row["outcome"]["reward"])
        for pair, note in OBSERVED_NOTES.items():
            own = observations.get(pair, ())
            others = [value for (situation, action), values in observations.items()
                      if situation == pair[0] and action != pair[1] for value in values]
            if len(own) >= 3 and len(others) >= 3 and sum(own) / len(own) > sum(others) / len(others) + .1:
                notes.append(note)
                if len(notes) >= 2:
                    break
        return tuple(notes[:2])

    @property
    def ready(self):
        return self.seconds >= WARMUP_SECONDS

    def student(self):
        if self.model is None and not self.model_failed:
            try:
                from .learning_student import StudentPolicy

                self.model = StudentPolicy.from_dict(self.identity, None, feature_version=FEATURE_VERSION)
            except Exception:
                self.fail()
        return self.model

    @property
    def identity(self):
        return f"{self.seed}:{self.actor_id}"

    def fail(self):
        self.model = None
        self.model_failed = True
        self.count("student_error")
        LOG.warning("Character student unavailable for %s", self.actor_id, exc_info=True)

    def choose(self, observation, prior, scores, context, *, enabled, epsilon, explore, episode_id,
               policy_kind, tick, measurement, settle_at, variety=None):
        options = {option.action_id: option for option in decision_options(observation)}
        if not scores or prior.action_id not in scores:
            scores = {action: (0 if action == prior.action_id else -PRIOR_SCORE_SCALE) for action in options}
        elif prior.action_id != max(scores, key=lambda action: (scores[action], action)):
            # A locally gated choice, cached plan or habit stays the baseline.
            scores = {action: min(score, scores[prior.action_id] - 1) if action != prior.action_id else score
                      for action, score in scores.items()}
        scores = refine_scores(observation, scores, prior.action_id, context)
        features = encode(observation, scores, prior.action_id, context)
        deltas, supported = {}, {prior.action_id}
        final, source, rule = prior, None, None
        model = self.student() if enabled and self.ready else None
        if model is not None:
            self.count("student_available")
            try:
                deltas = model.deltas({action: features[action] for action in scores})
                for row in self.rows.values():
                    if row["situation"] == observation.situation and row["outcome"] is not None:
                        supported.add(row["action"])
                        if label := row.get("label"):
                            supported.add(label["action"])
                scale = 40 if observation.situation in {"surface_route", "pastime", "social_partner",
                                                        "social_reply", "guild_chat"} else PRIOR_SCORE_SCALE
                best = max((action for action in scores if action in supported),
                           key=lambda action: (scores[action] / scale + deltas[action],
                                               action == prior.action_id, action))
                if best != prior.action_id:
                    final, source = options[best], "student"
                    rule = model.matching_rule(features, best, scope=observation.situation)
                if len(scores.keys() & supported) > 1:
                    self.count("student_comparable")
            except Exception:
                self.fail()
                final, source, deltas = prior, None, {}
        eligible = sorted(set(explore).intersection(options) - {prior.action_id, final.action_id})
        if enabled and self.ready and eligible:
            self.count("probe_opportunities")
        if (enabled and self.ready and not self.model_failed and eligible and epsilon
                and self.seconds - self.last_probe >= PROBE_INTERVAL):
            rng = Random(f"learning:{self.identity}:{tick}:{self.sequence}:{episode_id}")
            practiced = {row["action"] for row in self.rows.values()
                         if row["outcome"] is not None and row["situation"] == observation.situation}
            uncovered = [action for action in eligible if action not in practiced]
            if (context.get("practice") and uncovered) or rng.random() < epsilon:
                final, source, rule = options[rng.choice(uncovered or eligible)], "exploration", None
                self.last_probe = self.seconds
                self.count("exploration")
        if variety is not None and source != "exploration":
            seed, candidates = variety
            if len(candidates) > 1 and final.action_id in candidates:
                action = sample_action(observation, {
                    action: score + PRIOR_SCORE_SCALE * deltas.get(action, 0) if action in supported else score
                    for action, score in candidates.items()
                }, seed)
                if action != final.action_id:
                    final, source, rule = options[action], "personality", None
        self.count("student_changed", int(source == "student"))
        self.sequence += 1
        row_id = self.sequence
        facts = {**context, **observation.facts}
        self.rows[row_id] = {
            "id": row_id, "feature_version": FEATURE_VERSION, "prior_version": PRIOR_VERSION,
            "tick": tick, "episode_id": str(episode_id if episode_id is not None else row_id),
            "situation": observation.situation, "goal": observation.goal, "features": features,
            "facts": {name: facts[name] for name in TEACHER_FACTS if name in facts},
            "allowed": [action for action in features if action in scores or action == final.action_id],
            "action": final.action_id, "prior_action": prior.action_id, "outcome": None,
            "divine": bool(context.get("divine")) or observation.situation in ("positive_sign", "negative_sign"),
            "kind": policy_kind, "source": source, "delta": round(deltas.get(final.action_id, 0.), 6),
            "prior_delta": round(deltas.get(prior.action_id, 0.), 6),
            "rule": rule, "reason_code": prior.reason_code,
        }
        self.pending[row_id] = (measurement, settle_at)
        self._prune_rows()
        return final, source, row_id

    def _keep_exemplar(self, row):
        outcome = row["outcome"]
        if not isinstance(outcome, dict) or type(outcome.get("reward")) not in (int, float):
            return
        key = (row["situation"], row["action"], outcome["reward"] >= 0)
        old = self.exemplars.get(key)
        if old is None or bool(row.get("label")) > bool(old.get("label")):
            self.exemplars[key] = row
        if len(self.exemplars) > EXEMPLAR_LIMIT:
            removable = next((key for key, value in self.exemplars.items() if not value.get("label")),
                             next(iter(self.exemplars)))
            self.exemplars.pop(removable)

    def _prune_rows(self, *, protect=None):
        while len(self.rows) > CORPUS_LIMIT:
            evict = next((key for key in self.rows if key != protect and key not in self.pending), None)
            if evict is None:
                break
            self._keep_exemplar(self.rows.pop(evict))

    def follow_quest(self, row_id, quest_id, due):
        measurement, _ = self.pending[row_id]
        self.pending[row_id] = (measurement, due)
        self.rows[row_id]["follow_quest"] = quest_id

    def settle(self, row_id, measurement, *, outcome=None, extra=None, defeat=False):
        entry = self.pending.pop(row_id, None)
        if entry is None:
            return
        start, _ = entry
        if outcome is None:
            outcome = {key: measurement[key] - start[key] for key in MEASURES}
            outcome["seconds"] = max(0., measurement["seconds"] - start["seconds"])
        outcome = {**outcome, **(extra or {})}
        outcome["defeat"] = int(defeat or outcome.get("defeat", False))
        outcome["reward"] = reward(outcome)
        self.rows[row_id]["outcome"] = outcome
        self._prune_rows(protect=row_id)

    def discard(self, row_id):
        if row_id in self.pending:
            self.pending.pop(row_id)
            self.rows.pop(row_id, None)

    def update(self, *, enabled, submit, world_id, emit):
        from .learning_teacher import TeacherEpisode, lesson_digest, lesson_due

        received = False
        if self.future is not None and self.future.done():
            try:
                result = self.future.result()
                self.count(f"lesson_{result.status}")
                self.count("lesson_rejected", result.rejected)
                self.count("jev_calls", int(result.sent))
                self.count("teacher_labels", len(result.labels))
                for label in result.labels:
                    try:
                        row = self.rows.get(int(label.episode_id))
                    except (TypeError, ValueError):
                        row = None
                    if row is not None and label.action in row["allowed"]:
                        row["label"] = asdict(label)
                        received = True
            except Exception:
                self.count("lesson_error")
                LOG.warning("Teacher lesson failed for %s", self.actor_id, exc_info=True)
            finally:
                self.future = None
        if enabled and submit and self.future is None and lesson_due(self.seconds, self.last_lesson):
            available = [row for row in self.rows.values()
                         if row["outcome"] is not None and not row.get("lesson_seen")]
            episodes = [
                TeacherEpisode(episode_id=str(row["id"]), situation=row["situation"], goal=row["goal"],
                               actions=tuple(row["allowed"]), action=row["action"], prior_action=row["prior_action"],
                               features=dict(zip(FEATURE_NAMES, row["features"][row["action"]])),
                               outcome=row["outcome"], divine=row["divine"], feature_version=FEATURE_VERSION,
                               facts={**row["facts"], "encounter": row["episode_id"]})
                for row in available
            ]
            if episodes:
                digest = lesson_digest(episodes, self.seen_situations)
                self.last_lesson = self.seconds
                for row in available:
                    row["lesson_seen"] = True
                self.seen_situations.update(episode.situation for episode in episodes)
                if digest:
                    self.count("lesson_scheduled")
                    try:
                        self.future = submit(world_id, self.actor_id, digest)
                    except Exception:
                        self.count("lesson_error")
                        LOG.warning("Could not schedule teacher lesson for %s", self.actor_id, exc_info=True)
        if not enabled or not self.ready or (not received and self.seconds - self.last_train < TRAIN_SECONDS):
            return
        self.last_train = self.seconds
        rows = [row for row in self.rows.values() if row["outcome"] is not None]
        fresh = [row for row in rows if not row.get("trained")]
        if not received and not fresh:
            return
        model = self.student()
        if model is None:
            return
        try:
            from .learning_student import TrainingSample

            labeled = [row for row in rows if row.get("label")]
            batch = sorted({row["id"]: row for row in (*self.exemplars.values(), *rows[-64:], *fresh[-64:], *labeled)}.values(),
                           key=lambda row: row["id"])
            samples = [
                TrainingSample(str(row["id"]), row["tick"], {key: row["features"][key] for key in row["allowed"]},
                               row["action"],
                               row["outcome"]["reward"], teacher_action=row.get("label", {}).get("action"),
                               confidence=row.get("label", {}).get("confidence", 0.),
                               rule=row.get("label", {}).get("rule"), actor_id=self.identity,
                               scope=row["situation"], applied_rule=row["rule"],
                               importance=learning_weight(row.get("facts", {}).get("learning_modifier", 0)))
                for row in batch
            ]
            if samples:
                previous_rules = set(model.active_rules)
                result = model.train(samples)
                self.count("training_batches")
                for rule in result.faded_rules:
                    emit(self.actor_id, rule, False)
                for rule in model.active_rules:
                    if rule not in previous_rules:
                        emit(self.actor_id, rule, True)
                for row in fresh:
                    row["trained"] = True
        except Exception:
            self.fail()

    def to_dict(self):
        return {
            key: getattr(self, key) for key in (
                "seconds", "last_lesson", "last_train", "last_probe", "last_practice",
                "sequence", "quarantine", "telemetry"
            )
        } | {
            "feature_version": FEATURE_VERSION, "prior_version": PRIOR_VERSION,
            "seen_situations": sorted(self.seen_situations),
            "rows": [row for key, row in self.rows.items() if key not in self.pending or row["kind"] != "combat"],
            "exemplars": list(self.exemplars.values()),
            "pending": {str(key): value for key, value in self.pending.items()
                        if self.rows[key]["kind"] != "combat"},
            "model": self.model.to_dict() if self.model is not None else None,
        }

    @classmethod
    def from_dict(cls, seed, actor_id, data):
        state = cls(seed, actor_id)
        if not isinstance(data, dict):
            return state
        quarantine = data.get("quarantine")
        if isinstance(quarantine, list):
            state.quarantine = quarantine[-QUARANTINE_LIMIT:]
        current = data.get("feature_version") == FEATURE_VERSION and data.get("prior_version") == PRIOR_VERSION
        if current:
            for key in ("seconds", "last_lesson", "last_train", "last_probe", "last_practice", "sequence"):
                value = data.get(key)
                if type(value) in (int, float) and math.isfinite(value):
                    setattr(state, key, value)
            telemetry = data.get("telemetry")
            if isinstance(telemetry, dict):
                state.telemetry = {key: value for key, value in telemetry.items()
                                   if type(value) is int and value >= 0}
            state.seen_situations = set(data.get("seen_situations", ()))
        for row in data.get("exemplars", ())[-EXEMPLAR_LIMIT:]:
            if _valid_row(row, current):
                state._keep_exemplar(deepcopy(row))
        for row in data.get("rows", ()):
            if not _valid_row(row, current):
                state.quarantine.append({key: row.get(key) for key in ("id", "action", "feature_version")}
                                        if isinstance(row, dict) else {})
                state.count("quarantined")
                continue
            row_id = row["id"]
            if row["outcome"] is None:
                pending = data.get("pending", {}).get(str(row_id))
                if pending is None or row["kind"] == "combat":
                    continue
                state.pending[row_id] = pending
            state.rows[row_id] = deepcopy(row)
            state.sequence = max(state.sequence, row_id)
        state._prune_rows()
        state.quarantine = state.quarantine[-QUARANTINE_LIMIT:]
        if current and data.get("model") is not None:
            try:
                from .learning_student import StudentPolicy

                state.model = StudentPolicy.from_dict(state.identity, data["model"], feature_version=FEATURE_VERSION)
            except Exception:
                state.fail()
        elif not current:
            state.count("feature_version_reset")
        return state


def _valid_row(row, current):
    if (not current or not isinstance(row, dict) or row.get("feature_version") != FEATURE_VERSION
            or row.get("prior_version") != PRIOR_VERSION
            or type(row.get("id")) is not int
            or type(row.get("action")) is not str or type(row.get("prior_action")) is not str):
        return False
    def permitted(action):
        if row.get("situation") == "gear_choice":
            return gear_action(action) is not None
        return action in ACTION_CATALOG

    features = row.get("features", {})
    allowed = row.get("allowed")
    return (isinstance(features, dict) and row["action"] in features and row["prior_action"] in features
            and isinstance(allowed, list) and row["action"] in allowed and row["prior_action"] in allowed
            and all(isinstance(action, str) and action in features for action in allowed)
            and all(permitted(action) and isinstance(vector, list) and len(vector) == len(FEATURE_NAMES)
                    and all(type(value) in (int, float) and math.isfinite(value) for value in vector)
                    for action, vector in features.items()))


class LearningState:
    def __init__(self, seed):
        self.seed = seed
        self.roster_seed = seed
        self.enabled = os.environ.get("HERO_REMOTE_CHARACTER_LEARNING", "1") != "0"
        self.epsilon = EPSILON if os.environ.get("HERO_REMOTE_LEARNING_EXPLORE", "1") != "0" else 0.
        self.characters = {}
        self.submit = None
        self.world_id = "headless"

    def for_actor(self, actor_id):
        if actor_id not in self.characters:
            seed = self.seed if actor_id == "hero" else self.roster_seed
            self.characters[actor_id] = CharacterLearning(seed, actor_id)
        return self.characters[actor_id]

    def to_dict(self):
        return {actor: state.to_dict() for actor, state in self.characters.items()}

    def load(self, data, actors, *, roster_seed=None):
        if not isinstance(data, dict):
            return
        self.roster_seed = self.seed if roster_seed is None else roster_seed
        self.characters = {
            actor: CharacterLearning.from_dict(self.seed if actor == "hero" else self.roster_seed, actor, raw)
            for actor, raw in data.items() if actor in actors
        }

    def metrics(self):
        calls = sum(state.telemetry.get("jev_calls", 0) for state in self.characters.values())
        seconds = self.characters["hero"].seconds if "hero" in self.characters else 0
        return {
            "enabled": self.enabled, "teacher_configured": self.submit is not None,
            "active_seconds": seconds, "jev_calls": calls,
            "jev_calls_per_active_hour": round(calls * 3600 / seconds, 3) if seconds else 0.,
            "characters": {
                actor: {"active_seconds": state.seconds, "episodes": len(state.rows), **state.telemetry}
                for actor, state in self.characters.items()
            },
        }
