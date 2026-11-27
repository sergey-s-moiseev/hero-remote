"""Фактологические записи дневника и необязательный выбор реплики DeepSeek."""
from dataclasses import dataclass
import json
from threading import Lock, Thread
from time import monotonic, time

from .providers import ProviderError, _encode, _post

GEAR_NAMES = {
    "rolling_pin": "Скалка", "starter_outfit": "Одежда", "pot_lid": "Крышка-щит",
    "fine_rolling_pin": "Улучшенная скалка",
    "ironbound_rolling_pin": "Окованная скалка",
    "fine_outfit": "Улучшенная одежда",
    "guard_outfit": "Доспех дозорного",
}
QUALITY_NAMES = {"gray": "Хлам", "white": "Обычное", "green": "Необычное",
                 "blue": "Редкое", "purple": "Эпическое", "gold": "Легендарное"}


@dataclass(frozen=True)
class Scene:
    fact: str
    lines: tuple[str, ...] = ()


def scene_for(event) -> Scene | None:
    kind = event["kind"] if isinstance(event, dict) else event.kind
    details = event["details"] if isinstance(event, dict) else event.details
    if kind == "victory":
        fact = f'Победа. Опыт +{details["xp"]}.'
        if details["gold"]:
            fact += f' Золото +{details["gold"]}.'
        return Scene(fact, (
            "Успех занесён в ведомость. Ведомость пережила бой.",
            "Герой внёс победу в отчёт. Противника на подпись не дождались.",
        ))
    if kind == "defeat":
        return Scene(f'Герой вернулся в храм. Потеряно золота: {details["lost_gold"]}.', (
            "В храме уже приготовили койку. Заявку на подвиг приняли без замечаний.",
            "Герой просит считать отступление выездной проверкой храма.",
        ))
    if kind == "quest_accepted":
        place = "гильдии" if details.get("location") == "guild_reception" else "ратуше"
        return Scene(f"Герой взял поручение в {place}.", (
            "В графе «подвиг» пока прочерк. В графе «подпись» уже тесно.",
            "Секретарь заверил поручение. Теперь его официально трудно выполнить.",
        ))
    if kind == "quest_reward":
        issuer = "Гильдия" if details.get("location") == "guild_reception" else "Ратуша"
        return Scene(f'{issuer} приняла отчёт. Золото +{details["gold"]}. Опыт +{details["xp"]}.')
    if kind == "guild_training":
        return Scene(f'Наставница обучила героя навыку «{details["skill"]}». Опыт +{details["xp"]}.')
    if kind == "guild_rank":
        return Scene(f'Гильдия присвоила новый ранг. {details["rank"]}.')
    if kind == "party_formed":
        return Scene(f'Группа собралась у доски объявлений. Спутники: {", ".join(details["members"])}.')
    if kind == "party_disbanded":
        return Scene("Спутники вернулись в гильдию.")
    if kind == "group_required":
        return Scene("Эта цель требует группы. Герой возвращается за спутниками.")
    if kind == "prayer":
        return Scene(f'Герой помолился. Прана +{details.get("prana", 0)}.')
    if kind == "auction_opened":
        return Scene(f'Добыча выставлена на аукцион. Предметов {details["quantity"]}. Цена {details["price"]} золота.')
    if kind == "auction_bid":
        return Scene(f'На аукционе предложили {details["price"]} золота.')
    if kind == "auction_sold":
        return Scene(f'Аукцион завершён. Продано предметов {details["quantity"]}. Золото +{details["gold"]}.')
    if kind == "potion_used":
        return Scene(f'Герой выпил зелье. Здоровье {details["hp"]}.')
    if kind == "chest_opened":
        return Scene("Герой открыл сундук с добычей.")
    if kind == "chest_bypassed":
        return Scene("Герой прошёл мимо сундука.")
    if kind == "mimic_revealed":
        return Scene("Сундук оказался мимиком. Начался бой.")
    if kind in ("loot", "equipped") and details["item"] in GEAR_NAMES:
        action = "Подобран предмет" if kind == "loot" else "Надет предмет"
        rarity = QUALITY_NAMES.get(details.get("rarity"))
        quality = f" · {rarity}" if rarity else ""
        return Scene(f'{action} «{GEAR_NAMES[details["item"]]}»{quality}.')
    if kind == "gear_broken":
        return Scene(f'Предмет «{GEAR_NAMES[details["item"]]}» сломался и выброшен.')
    if kind == "gear_repaired":
        return Scene(f'Кузнец починил предмет «{GEAR_NAMES[details["item"]]}». '
                     f'Прочность +{details["restored"]}. Золото −{details["cost"]}.')
    if kind == "gear_replaced":
        price = f' Золото −{details["cost"]}.' if details["cost"] else ""
        return Scene(f'Кузнец выдал замену «{GEAR_NAMES[details["item"]]}».{price}')
    if kind == "adventurer_trade":
        partner, price = details["partner"], details["price"]
        if details["action"] == "buy_from_peer":
            return Scene(f'{partner} продаёт герою зелье. Золото −{price}.')
        item = GEAR_NAMES[details["item"]]
        if details["action"] == "sell_to_peer":
            return Scene(f'{partner} покупает предмет «{item}». Золото +{price}.')
        return Scene(f'Герой отдаёт предмет «{item}» в обмен на зелье. Партнёр по обмену — {partner}.')
    if kind == "sign":
        return Scene({
            "heal": f'Знак восстановил здоровье. Текущее здоровье — {details["hp"]}.',
            "lightning": f'Героя задела молния. Осталось здоровья — {details["hp"]}.',
            "gold_gain": f'Божественный знак добавил золото. В кошельке — {details["gold"]}.',
            "gold_loss": f'Божественный знак отнял золото. В кошельке — {details["gold"]}.',
        }[details["effect"]])
    if kind == "sign_interpreted":
        fact = {
            "approval": "Герой счёл знак одобрением.",
            "trial": "Герой счёл знак испытанием.",
            "call_to_change": "Герой решил пересмотреть свой план.",
            "unclear": "Герой пока не понял знак.",
        }[details["interpretation_id"]]
        return Scene(fact, (
            "В дневнике появилась новая глава: «Переписка без обратного адреса».",
            "Герой записал толкование и оставил место под резолюцию.",
        ))
    if kind in ("trip_finished", "delve_finished"):
        return Scene("Герой вернулся из похода.", (
            "Маршрут сдан. Оставшиеся приключения перенесены на новый бланк.",
            "В отчёте о походе герой выделил возвращение отдельной строкой.",
        ))
    if kind == "rested":
        return Scene("Герой отдохнул и восстановил здоровье.")
    if kind in ("trade", "smith_trade"):
        if details["action"] == "sell_gear":
            return Scene(f'Снаряжение продано: «{GEAR_NAMES[details["item"]]}». Золото в кошельке — {details["gold"]}.')
        actions = {"sell": "Продал добычу", "sell_potion": "Продал лишнее зелье", "buy_potion": "Купил зелье",
                   "upgrade_weapon": "Купил улучшенную скалку", "upgrade_outfit": "Обновил одежду"}
        return Scene(f'{actions[details["action"]]}. Золото в кошельке — {details["gold"]}.')
    if kind == "class_decision":
        fact = {"class_knight": "Герой стал Скалочным рыцарем.",
                "class_mage": "Герой стал Практикантом бытовой магии.",
                "class_trickster": "Герой стал Специалистом по обходным путям.",
                "defer_class": "Герой отложил выбор специальности."}
        return Scene(fact[details["action"]])
    return None


def voice_card(mind):
    """Карточка использует постоянную черту и личную тему персонажа."""
    style = {
        "bravery": "короткие рапорты, риск считает служебной обязанностью",
        "greed": "точные формулировки, оценивает расход и выгоду",
        "curiosity": "заметки исследователя, называет догадки гипотезами",
        "vanity": "торжественные заявления, любит упоминать свои заслуги",
        "stubbornness": "сухие возражения, редко признаёт, что передумал",
    }
    trait = max(style, key=lambda name: getattr(mind.traits, name))
    return {"style": style[trait], "personal_theme": mind.quirk}


def template(event) -> str | None:
    scene = scene_for(event)
    return scene.fact if scene else None


class DeepSeekNarrator:
    model = "deepseek-flash"
    url = "https://api.deepseek.com/chat/completions"
    max_output_tokens = 256

    def __init__(self, api_key, *, rate, budget, transport=_post):
        self._key = api_key
        self._rate = rate
        self._budget = budget
        self._transport = transport

    def select(self, scene, world_id, voice, deadline):
        options = {f"line_{index}": line for index, line in enumerate(scene.lines)}
        instructions = ('Выбери подходящую авторскую реплику для факта и манеры героя. '
                        'Верни JSON вида {"line_id":"line_0"}.')
        state = {"fact": scene.fact, "voice": voice, "options": options}
        body = {
            "model": self.model, "max_tokens": self.max_output_tokens,
            "thinking": {"type": "disabled"}, "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": instructions},
                {"role": "user", "content": _encode(state).decode()},
            ],
        }
        remaining = deadline - monotonic()
        if not options or remaining <= 0:
            return None
        bound = len(_encode(body)) + 512
        reserved = self._rate.cost(bound, self.max_output_tokens)
        reservation = self._budget.offer("deepseek", world_id, reserved, time(), role="narrative")
        remaining = deadline - monotonic()
        if reservation is None:
            return None
        if remaining <= 0:
            self._budget.settle(reservation, self._rate.cost(0, 0), input_tokens=0, output_tokens=0)
            return None
        try:
            response = self._transport(self.url, self._key, body, remaining)
            usage = response["usage"]
            inputs, outputs = usage["prompt_tokens"], usage["completion_tokens"]
            actual = self._rate.cost(inputs, outputs)
            self._budget.settle(reservation, actual, input_tokens=inputs, output_tokens=outputs)
            choice = response["choices"][0]
            fields = json.loads(choice["message"]["content"])
            if (choice["finish_reason"] == "stop" and isinstance(fields, dict)
                    and set(fields) == {"line_id"} and isinstance(fields["line_id"], str)):
                return options.get(fields["line_id"])
        except (ProviderError, IndexError, KeyError, TypeError, ValueError, RecursionError):
            return None
        return None


class NarrativeJournal:
    """Хранит только дополнения к подтверждённой редакцией записи."""

    def __init__(self, provider=None):
        self._provider = provider
        self._lock = Lock()
        self._last_seen = {}
        self._pending = False
        self._recent_lines = {}
        self._published = {}

    def offer(self, event, world_id, voice="сухой отчёт"):
        scene = scene_for(event)
        seq = event["seq"] if isinstance(event, dict) else event.seq
        with self._lock:
            if seq <= self._last_seen.get(world_id, 0):
                return
            self._last_seen[world_id] = seq
            if scene is None or not scene.lines:
                return
            recent = self._recent_lines.get(world_id, ())
            lines = tuple(line for line in scene.lines if line not in recent)
            if not lines:
                return
            if self._provider is None:
                self._publish(world_id, seq, lines[0])
            elif not self._pending:
                self._pending = True
                args = (world_id, seq, Scene(scene.fact, lines), voice, monotonic() + 5)
                Thread(target=self._run, args=args, daemon=True).start()

    def _run(self, world_id, seq, scene, voice, deadline):
        line = None
        try:
            line = self._provider.select(scene, world_id, voice, deadline)
        finally:
            with self._lock:
                if line in scene.lines and monotonic() < deadline:
                    self._publish(world_id, seq, line)
                self._pending = False

    def _publish(self, world_id, seq, line):
        recent = self._recent_lines.get(world_id, ())
        self._recent_lines[world_id] = (*recent[-3:], line)
        published = self._published.setdefault(world_id, {})
        published[seq] = line
        if len(published) > 100:
            del published[next(iter(published))]

    def text(self, event, world_id) -> str | None:
        fact = template(event)
        seq = event["seq"] if isinstance(event, dict) else event.seq
        with self._lock:
            line = self._published.get(world_id, {}).get(seq)
        return f"{fact} {line}" if line else fact
