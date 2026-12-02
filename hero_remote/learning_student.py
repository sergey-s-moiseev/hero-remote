"""Персонажная остаточная политика с воспроизводимым обучением."""
from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import asdict, dataclass, replace
from hashlib import sha256
from math import isfinite

from .learning import MAX_DELTA

try:
    import numpy as np
except ImportError:
    np = None


MODEL_VERSION = 1
HIDDEN_UNITS = 12
OUTCOME_WEIGHT = 0.25
RULE_LIMIT = 64


@dataclass(frozen=True)
class TrainingSample:
    episode_id: str
    tick: int
    features: Mapping[str, Sequence[float]]
    action: str
    outcome: float | None
    teacher_action: str | None = None
    confidence: float = 0.0
    rule: str | None = None
    scope: str = ""
    applied_rule: str | None = None
    baseline_outcome: float | None = None
    actor_id: str | None = None
    importance: float = 1.0


@dataclass(frozen=True)
class TrainResult:
    samples: int
    initial_loss: float
    final_loss: float
    faded_rules: tuple[str, ...]


@dataclass(frozen=True)
class _Rule:
    scope: str
    action: str
    features: tuple[float, ...]
    reference: float
    failures: int = 0
    last_tick: int = -1
    last_episode: str = ""

    @classmethod
    def from_dict(cls, raw):
        rule = cls(**raw)
        features = tuple(rule.features)
        if (not isinstance(rule.scope, str) or not isinstance(rule.action, str)
                or not features or not all(isfinite(value) for value in features)
                or not -1 <= rule.reference <= 1 or type(rule.failures) is not int
                or not 0 <= rule.failures <= 2 or type(rule.last_tick) is not int
                or rule.last_tick < -1 or not isinstance(rule.last_episode, str)):
            raise ValueError("Повреждена запись приметы")
        return replace(rule, features=features)


class StudentPolicy:
    """Один MLP оценивает кандидатов персонажа, добавляя дельту к prior."""

    def __init__(self, character_id: str, *, feature_version: int):
        if np is None:
            raise RuntimeError("Недоступна NumPy")
        self.character_id = character_id
        self.feature_version = feature_version
        self._weights = None
        self._rules: dict[str, _Rule] = {}

    @classmethod
    def from_dict(cls, character_id, raw, *, feature_version):
        model = cls(character_id, feature_version=feature_version)
        if raw is None:
            return model
        if (not isinstance(raw, Mapping) or raw.get("model_version") != MODEL_VERSION
                or raw.get("feature_version") != feature_version or raw.get("actor_id") != character_id):
            raise ValueError("Веса принадлежат другому персонажу или версии")
        try:
            weights = raw["weights"]
            if weights is not None:
                incoming, hidden_bias, outgoing, bias = (
                    np.array(weights[key], dtype=np.float64) for key in ("incoming", "hidden_bias", "outgoing", "bias")
                )
                if (incoming.ndim != 2 or incoming.shape[0] == 0 or incoming.shape[1] != HIDDEN_UNITS
                        or hidden_bias.shape != (HIDDEN_UNITS,) or outgoing.shape != (HIDDEN_UNITS,)
                        or bias.shape != () or not all(np.isfinite(value).all()
                                                       for value in (incoming, hidden_bias, outgoing, bias))):
                    raise ValueError("Недопустимые размеры или значения весов")
                model._weights = incoming, hidden_bias, outgoing, bias
            rules = raw.get("rules", {})
            if len(rules) > RULE_LIMIT:
                raise ValueError("Превышен лимит примет")
            model._rules = {name: _Rule.from_dict(record) for name, record in rules.items()}
        except (AttributeError, KeyError, TypeError, ValueError, OverflowError) as exc:
            raise ValueError("Повреждено состояние студента") from exc
        return model

    def to_dict(self):
        weights = self._weights
        return {
            "actor_id": self.character_id,
            "feature_version": self.feature_version,
            "model_version": MODEL_VERSION,
            "weights": None if weights is None else {
                key: value.tolist()
                for key, value in zip(("incoming", "hidden_bias", "outgoing", "bias"), weights)
            },
            "rules": {name: asdict(rule) for name, rule in self._rules.items()},
        }

    @property
    def active_rules(self) -> tuple[str, ...]:
        return tuple(name for name, rule in self._rules.items() if rule.failures < 2)

    def matching_rule(self, features, action, *, scope="") -> str | None:
        """Связывает выбранное студентом действие с ближайшей знакомой приметой."""
        if not self.active_rules:
            return None
        vector = _feature_matrix([features[action]])[0]
        nearest = None
        distance_limit = 0.25
        for name, rule in self._rules.items():
            if rule.failures >= 2 or rule.scope != scope or rule.action != action or len(vector) != len(rule.features):
                continue
            distance = float(np.mean((vector - rule.features) ** 2))
            if distance < distance_limit:
                nearest, distance_limit = name, distance
        return nearest

    def deltas(self, features: Mapping[str, Sequence[float]]) -> dict[str, float]:
        if self._weights is None or not features:
            return dict.fromkeys(features, 0.0)
        vector = _feature_matrix(list(features.values()), self._weights[0].shape[0])
        _, values = _predict(vector, self._weights)
        if not np.isfinite(values).all():
            raise ValueError("Студент вернул нечисловую оценку")
        return dict(zip(features, values.tolist()))

    def train(self, samples: Iterable[TrainingSample]) -> TrainResult:
        """Переобучает на окне опыта, удаляя из него опровергнутые приметы."""
        ordered = sorted(samples, key=lambda sample: (sample.tick, _episode_order(sample.episode_id), sample.action))
        names = {sample.rule for sample in ordered if sample.teacher_action and sample.confidence}
        rules = {name: rule for name, rule in self._rules.items() if name in names}
        faded = []
        for sample in ordered:
            if sample.actor_id is not None and sample.actor_id != self.character_id:
                raise ValueError("Эпизод принадлежит другому персонажу")
            if sample.action not in sample.features or (sample.teacher_action is not None
                                                        and sample.teacher_action not in sample.features):
                raise ValueError("Действие отсутствует среди признаков эпизода")
            if (sample.outcome is not None and not -1 <= sample.outcome <= 1
                    or sample.baseline_outcome is not None and not -1 <= sample.baseline_outcome <= 1
                    or not 0 <= sample.confidence <= 1 or not .25 <= sample.importance <= 3.):
                raise ValueError("Недопустимый исход или уверенность")
            if sample.rule and sample.teacher_action and sample.confidence and sample.rule not in rules:
                if len(rules) < RULE_LIMIT:
                    reference = sample.baseline_outcome if sample.baseline_outcome is not None else sample.outcome
                    vector = _feature_matrix([sample.features[sample.teacher_action]])[0]
                    rules[sample.rule] = _Rule(sample.scope, sample.teacher_action, tuple(vector.tolist()),
                                               0.0 if reference is None else reference)
            name = sample.applied_rule
            rule = rules.get(name)
            if (rule is None or rule.failures >= 2 or sample.outcome is None
                    or sample.scope != rule.scope or sample.action != rule.action
                    or (sample.tick, _episode_order(sample.episode_id))
                    <= (rule.last_tick, _episode_order(rule.last_episode))):
                continue
            reference = rule.reference if sample.baseline_outcome is None else sample.baseline_outcome
            failures = rule.failures + 1 if sample.outcome < reference else 0
            rules[name] = replace(rule, failures=failures, last_tick=sample.tick, last_episode=sample.episode_id)
            if failures == 2:
                faded.append(name)

        vectors, targets, importance = [], [], []
        used = 0
        for sample in ordered:
            use_label = (sample.teacher_action and sample.confidence
                         and (not sample.rule or sample.rule in rules and rules[sample.rule].failures < 2))
            if sample.outcome is None and not use_label:
                continue
            used += 1
            if sample.outcome is not None:
                vectors.append(sample.features[sample.action])
                targets.append(sample.outcome)
                importance.append(OUTCOME_WEIGHT * sample.importance)
            if use_label:
                other_weight = sample.confidence / max(1, len(sample.features) - 1)
                for action, vector in sorted(sample.features.items()):
                    preferred = action == sample.teacher_action
                    vectors.append(vector)
                    targets.append(1.0 if preferred else -1.0)
                    importance.append((sample.confidence if preferred else other_weight) * sample.importance)

        weights = None
        initial = final = 0.0
        if vectors:
            width = None if self._weights is None else self._weights[0].shape[0]
            matrix = _feature_matrix(vectors, width)
            seed = sha256(f"{self.character_id}:{self.feature_version}".encode()).digest()
            weights, initial, final = _fit(matrix, np.array(targets), np.array(importance),
                                           int.from_bytes(seed[:8], "big"))
        self._weights, self._rules = weights, rules
        return TrainResult(used, initial, final, tuple(faded))


def _feature_matrix(vectors, width=None):
    matrix = np.asarray(vectors, dtype=np.float64)
    if (matrix.ndim != 2 or not matrix.shape[1] or (width is not None and matrix.shape[1] != width)
            or not np.isfinite(matrix).all()):
        raise ValueError("Недопустимый вектор признаков")
    return np.clip(matrix, -4.0, 4.0)


def _episode_order(episode_id):
    return (0, int(episode_id)) if episode_id.isascii() and episode_id.isdecimal() else (1, episode_id)


def _predict(matrix, weights):
    incoming, hidden_bias, outgoing, bias = weights
    # Прямой einsum без оптимизатора использует один поток и обходится без BLAS.
    hidden = np.tanh(np.einsum("ni,ih->nh", matrix, incoming, optimize=False) + hidden_bias)
    values = MAX_DELTA * np.tanh(np.einsum("nh,h->n", hidden, outgoing, optimize=False) + bias)
    return hidden, values


def _fit(matrix, targets, importance, seed):
    rng = np.random.default_rng(seed)
    width = matrix.shape[1]
    incoming = rng.normal(0, 1 / width ** 0.5, size=(width, HIDDEN_UNITS))
    hidden_bias = np.zeros(HIDDEN_UNITS)
    outgoing = np.zeros(HIDDEN_UNITS)
    bias = np.zeros(())
    weights = incoming, hidden_bias, outgoing, bias
    targets = targets * MAX_DELTA * 0.8
    importance = importance / importance.sum()
    initial = float(np.sum(importance * targets ** 2))
    for _ in range(48):
        hidden, predicted = _predict(matrix, weights)
        error = 2 * importance * (predicted - targets) * MAX_DELTA * (1 - (predicted / MAX_DELTA) ** 2)
        hidden_error = error[:, None] * outgoing * (1 - hidden ** 2)
        outgoing -= 0.75 * (np.einsum("n,nh->h", error, hidden, optimize=False) + 0.004 * outgoing)
        bias -= 0.75 * (error.sum() + 0.004 * bias)
        incoming -= 0.75 * np.einsum("ni,nh->ih", matrix, hidden_error, optimize=False)
        hidden_bias -= 0.75 * hidden_error.sum(axis=0)
    _, predicted = _predict(matrix, weights)
    final = float(np.sum(importance * (predicted - targets) ** 2))
    if not isfinite(final) or final > initial + 1e-12 or not all(np.isfinite(value).all() for value in weights):
        raise ValueError("Не удалось обучить студента")
    return weights, initial, final
