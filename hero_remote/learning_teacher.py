"""Пакетные уроки по завершённым игровым эпизодам."""

from collections import defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from decimal import Decimal
from time import time

from .decisions import ACTION_CATALOG
from .providers import JevProvider, ProviderError, _encode, _post


LESSON_INTERVAL_SECONDS = 18 * 60
DIGEST_LIMIT = 8
PROMPT_VERSION = "teacher-v1"
# Верхняя граница входа в стандартном режиме Jev 1.14, включая все вопросы.
# https://docs.typesafe.ai/models
JEV_REQUEST_INPUT_LIMIT = 65_536


@dataclass(frozen=True)
class TeacherEpisode:
    episode_id: str
    situation: str
    actions: tuple[str, ...]
    action: str
    prior_action: str
    features: Mapping[str, float] | Sequence[float]
    outcome: Mapping | float
    divine: bool = False
    feature_version: int = 1
    facts: Mapping | None = None
    goal: str = ""


@dataclass(frozen=True)
class TeacherLabel:
    episode_id: str
    action: str
    confidence: float
    rule: str | None = None


@dataclass(frozen=True)
class LessonResult:
    labels: tuple[TeacherLabel, ...] = ()
    status: str = "ok"
    rejected: int = 0
    sent: bool = False
    input_tokens: int | None = None
    output_tokens: int | None = None
    cost_usd: Decimal = Decimal(0)
    model: str | None = None


def lesson_due(active_seconds, last_lesson_seconds):
    return active_seconds - last_lesson_seconds >= LESSON_INTERVAL_SECONDS


def _reward(episode):
    outcome = episode.outcome
    value = outcome.get("reward", 0) if isinstance(outcome, Mapping) else outcome
    return value if type(value) in (int, float) and -1 <= value <= 1 else 0


def _defeat(episode):
    outcome = episode.outcome
    return isinstance(outcome, Mapping) and (outcome.get("defeat") or outcome.get("result") == "defeat")


def _eligible(episode):
    actions = episode.actions
    complete = isinstance(episode.outcome, Mapping) or type(episode.outcome) in (int, float)
    return (complete and 2 <= len(actions) <= 255 and len(set(actions)) == len(actions)
            and episode.action in actions and episode.prior_action in actions
            and all(action in ACTION_CATALOG for action in actions))


def lesson_digest(episodes, seen_situations=()):
    """Выбирает трудные завершённые эпизоды из окна после предыдущего урока."""
    seen = set(seen_situations)
    ids = set()
    ranked = []
    for index, episode in enumerate(episodes):
        if not _eligible(episode) or episode.episode_id in ids:
            continue
        ids.add(episode.episode_id)
        new = episode.situation not in seen
        seen.add(episode.situation)
        difficulty = (4 * int(bool(_defeat(episode))) + 3 * int(episode.divine)
                      + 2 * int(episode.action != episode.prior_action) + int(new))
        ranked.append((difficulty, -_reward(episode), index, episode))
    ranked.sort(reverse=True, key=lambda row: row[:3])
    return tuple(episode for _, _, _, episode in ranked[:DIGEST_LIMIT])


class ScriptedTeacher:
    """Детерминированный учитель для прогона с локальными исходами."""

    def teach(self, world_id, actor_id, episodes):
        if not episodes:
            return LessonResult(status="empty")
        rewards = defaultdict(list)
        for episode in episodes:
            if _eligible(episode):
                key = (episode.feature_version, episode.situation, episode.actions, episode.action)
                rewards[key].append(_reward(episode))
        labels = []
        for episode in episodes:
            if not _eligible(episode):
                continue
            context = (episode.feature_version, episode.situation, episode.actions)
            scores = {action: sum(values) / len(values) for action in episode.actions
                      if (values := rewards.get((*context, action)))}
            action = episode.prior_action
            if len(scores) > 1 and action in scores:
                action = max(scores, key=lambda candidate: (scores[candidate], candidate == episode.prior_action))
            labels.append(TeacherLabel(episode.episode_id, action, 0.75))
        rejected = len(episodes) - len(labels)
        return LessonResult(tuple(labels), _label_status(labels, rejected), rejected)


def _facts_row(episode):
    features = episode.features
    outcome = episode.outcome
    return {
        "situation": episode.situation, "goal": episode.goal,
        "facts": dict(episode.facts or {}), "feature_version": episode.feature_version,
        "features": dict(features) if isinstance(features, Mapping) else list(features),
        "chosen": episode.action, "prior": episode.prior_action,
        "outcome": dict(outcome) if isinstance(outcome, Mapping) else outcome,
        "divine_sign": episode.divine,
    }


ACTION_TEXT = {
    "attack": "Обычная атака.", "strike": "Удар оружием в ближнем бою.",
    "magic": "Магическая атака.", "distract": "Отвлечь противника, чтобы открыть его защиту.",
    "defend": "Защититься в этом раунде.", "flee": "Попытаться отступить.",
    "potion": "Выпить лечебное зелье.", "first_aid": "Оказать первую помощь.",
    "return_town": "Вернуться в город.", "repair_gear": "Починить снаряжение.",
    "replace_gear": "Заменить снаряжение.", "buy_potion": "Купить лечебное зелье.",
    "form_party": "Собрать группу.", "go_solo": "Отправиться одному.",
    "take_break": "Взять передышку.", "work": "Продолжить работу.",
}

# Jev выбирает из заранее сформулированных условий и действий.
RULES = (
    ("defend", "incoming_damage", "Когда противник готовит тяжёлый удар, стоит прикрыться."),
    ("distract", "opponent_previous_action", "Противника за щитом стоит отвлечь."),
    ("potion", "potions", "Если здоровье быстро тает, стоит выпить лечебное зелье."),
    ("flee", "exit_available", "Если бой слишком опасен и выход открыт, пора отступить."),
    ("repair_gear", "durability", "Если снаряжение изношено, перед вылазкой стоит его починить."),
    ("buy_potion", "potions", "Если лечебные зелья кончились, перед вылазкой стоит пополнить запас."),
    ("form_party", "candidates", "Перед опасным поручением стоит собрать группу."),
)


def _payload(episodes):
    rows = {}
    questions = {}
    rules = {}
    for index, episode in enumerate(episodes):
        key = f"e{index}"
        rows[key] = _facts_row(episode)
        questions[key] = {
            "type": "choice",
            "instructions": (
                f"В эпизоде `episodes.{key}` выбери допустимое действие, которое стоило предпринять "
                "в имевшихся до выбора условиях. Используй исход как свидетельство, учитывай цель и "
                "характер. Береги здоровье, снаряжение, золото и время, учитывай обязательства."
            ),
            "criteria": {action: ACTION_TEXT.get(action, ACTION_CATALOG[action]) for action in episode.actions},
        }
        for action, fact, rule in RULES:
            if action in episode.actions and fact in rows[key]["facts"]:
                rules[f"r{len(rules)}"] = (key, action, rule)
    if rules:
        questions["rule"] = {
            "type": "choice",
            "instructions": ("Выбери одно правило, лучше всего подтверждённое исходом указанного эпизода, "
                             "или no_rule, если подтверждения недостаточно."),
            "criteria": {"no_rule": "Пока не выводить правило.", **{
                code: {"episode": f"episodes.{key}", "action": action, "rule": rule}
                for code, (key, action, rule) in rules.items()
            }},
        }
    return {"model": JevProvider.model, "state": {"version": PROMPT_VERSION, "episodes": rows},
            "questions": questions}, rules


def _valid_confidence(value):
    return type(value) in (int, float) and 0 <= value <= 1


def _choice(answer, allowed):
    if not isinstance(answer, dict) or answer.get("type") != "choice":
        return None
    action = answer.get("choice")
    confidence = answer.get("confidence")
    if type(action) is not str or action not in allowed or not _valid_confidence(confidence):
        return None
    return action, float(confidence)


def _parse_labels(episodes, answers, rules):
    if not isinstance(answers, dict):
        return (), len(episodes) + bool(rules)
    expected = {f"e{index}": episode for index, episode in enumerate(episodes)}
    extras = set(answers) - set(expected) - ({"rule"} if rules else set())
    labels = {}
    for key, episode in expected.items():
        answer = _choice(answers.get(key), episode.actions)
        if answer is not None:
            action, confidence = answer
            labels[key] = TeacherLabel(episode.episode_id, action, confidence)
    rejected = len(expected) - len(labels) + len(extras)
    if rules:
        answer = _choice(answers.get("rule"), ("no_rule", *rules))
        if answer is None:
            rejected += 1
        elif answer[0] != "no_rule":
            key, action, rule = rules[answer[0]]
            if key in labels and labels[key].action == action:
                labels[key] = replace(labels[key], rule=rule)
            else:
                rejected += 1
    return tuple(labels.values()), rejected


def _label_status(labels, rejected):
    if not rejected:
        return "ok"
    return "partial" if labels else "invalid_response"


class JevTeacher:
    def __init__(self, api_key, *, budget, rate, transport=_post, wall_time=time):
        if not isinstance(api_key, str) or not api_key.strip():
            raise ValueError("Отсутствует ключ Jev")
        if rate.input_per_million <= 0 or rate.output_per_million != 0:
            raise ValueError("Нужен тариф Jev с бесплатным выходом")
        self._api_key = api_key.strip()
        self._budget = budget
        self._rate = rate
        self._transport = transport
        self._wall_time = wall_time

    def teach(self, world_id, actor_id, episodes, *, timeout=3):
        if not episodes:
            return LessonResult(status="empty")
        if (len(episodes) > DIGEST_LIMIT or len({e.episode_id for e in episodes}) != len(episodes)
                or len({episode.feature_version for episode in episodes}) != 1
                or not all(_eligible(episode) for episode in episodes)):
            return LessonResult(status="invalid_digest")
        if timeout <= 0:
            return LessonResult(status="timeout")
        try:
            payload, rules = _payload(episodes)
            if len(_encode(payload)) > JEV_REQUEST_INPUT_LIMIT // 2:
                return LessonResult(status="digest_too_large")
        except (TypeError, ValueError, RecursionError):
            return LessonResult(status="invalid_digest")
        reserved = self._rate.cost(JEV_REQUEST_INPUT_LIMIT, 0)
        try:
            reservation = self._budget.offer("jev", world_id, reserved, self._wall_time())
        except Exception:
            return LessonResult(status="ledger_unavailable")
        if reservation is None:
            return LessonResult(status="budget")
        try:
            response = self._transport(JevProvider.url, self._api_key, payload, timeout)
        except ProviderError as error:
            return LessonResult(status=error.code, sent=True, cost_usd=reserved)
        if not isinstance(response, dict):
            return LessonResult(status="invalid_response", sent=True, cost_usd=reserved)
        try:
            usage = response["usage"]
            inputs, outputs = (usage[field] for field in JevProvider.usage_fields)
            if any(type(value) is not int or value < 0 for value in (inputs, outputs)):
                raise ValueError
        except (KeyError, TypeError, ValueError):
            return LessonResult(status="invalid_usage", sent=True, cost_usd=reserved)
        actual = self._rate.cost(inputs, outputs)
        try:
            self._budget.settle(reservation, actual, input_tokens=inputs, output_tokens=outputs)
        except Exception:
            return LessonResult(status="ledger_unavailable", sent=True, cost_usd=reserved)
        result = LessonResult(sent=True, input_tokens=inputs, output_tokens=outputs, cost_usd=actual)
        if actual > reserved:
            return replace(result, status="usage_over_bound")
        # Модель фиксирована, чтобы цена и версия урока соответствовали резерву.
        if response.get("model") != JevProvider.model:
            return replace(result, status="unexpected_model")
        labels, rejected = _parse_labels(episodes, response.get("answers"), rules)
        return replace(result, labels=labels, status=_label_status(labels, rejected),
                       rejected=rejected, model=JevProvider.model)
