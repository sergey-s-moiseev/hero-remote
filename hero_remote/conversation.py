"""Deterministic conversation records shared by campaign, saves and the narrator."""

from dataclasses import asdict, dataclass, field
import re

from .world import DAY_CYCLE_TICKS

MAX_CONVERSATIONS = 200
MAX_TURNS = 12
MAX_NARRATED = 6
WEEK_TICKS = 7 * DAY_CYCLE_TICKS

TOPICS = {
    "discovery": "О находке",
    "arena": "Об арене",
    "trail": "О следе",
    "recovery": "О выздоровлении",
    "commission": "О поручении",
    "weather": "О погоде",
    "ship": "О корабле",
    "crossing": "О переправе",
    "meal": "О еде",
    "tab": "О счёте",
    "work": "О делах",
    "support": "О помощи в бою",
    "route": "О дороге",
}
FACT_TOPICS = {
    "arena_win": "arena", "arena_loss": "arena", "arena_finished": "arena", "loot": "discovery", "camp_found": "trail",
    "hospital_treatment": "recovery", "healed": "recovery", "revived": "recovery",
    "local_quest_accepted": "commission", "local_quest_evidence": "commission",
    "local_quest_objective": "commission", "local_quest_reward": "commission",
    "quest_accepted": "commission", "quest_reward": "commission",
    "weather_remark": "weather", "ship_arrived": "ship", "ferry_closed": "crossing",
    "tavern_drink": "tab", "tavern_chat": "meal",
}
RECENT_TOPICS = frozenset({"arena", "discovery", "trail", "recovery"})
RELATED = {("discovery", "trail"), ("trail", "discovery"), ("meal", "tab"), ("tab", "meal")}
PROMISE_LABELS = {"meet": "Встретиться завтра вечером", "show": "Показать вещь", "treat": "Угостить элем"}
OUTCOMES = {
    ("meet", "fulfilled"): "Договорились на вечер и оба пришли.",
    ("meet", "broken"): "Вечер прошёл, а встретиться так и не вышло.",
    ("show", "fulfilled"): "Вот та вещь, о которой мы говорили.",
    ("show", "broken"): "Той вещи у меня больше нет.",
    ("treat", "fulfilled"): "Угощаю. Спасибо, что помог в бою.",
    ("treat", "broken"): "Сегодня угощение за мой счёт не получилось.",
}
PROMISE_STATES = {"pending": "в силе", "fulfilled": "исполнено", "broken": "сорвалось"}
TABLE_LINES = {
    "discovery": ("Всё возвращаюсь мыслями к той находке.", "Хорошо хоть удалось рассмотреть её вблизи."),
    "trail": ("Из головы тот след всё не выходит.", "Когда есть след, уже можно понять, где искать дальше."),
    "arena": ("На арене всё кажется быстрее, чем снаружи.", "Со стороны времени для раздумий тоже немного."),
    "recovery": ("Хорошо, когда снова можно спокойно дышать.", "Дай себе ещё немного посидеть."),
    "commission": ("Поручение всё ещё держу в голове.", "Понимаю. Здесь можно на минуту от него отвлечься."),
    "weather": ("Вот бы подольше посидеть под крышей.", "Под крышей сейчас в самый раз."),
    "ship": ("У причала теперь есть о чём поговорить.", "Корабль у причала всегда замечают."),
    "crossing": ("Раз переправа закрыта, спешить туда незачем.", "Тогда можно и посидеть спокойно."),
    "meal": ("За столом день будто становится чуть длиннее.", "Вот и хорошо. Не всё же стоя разговаривать."),
    "tab": ("С кружкой и посидеть приятнее.", "Кружка никуда не денется. Можно разговаривать."),
    "work": ("Хорошо на минуту отложить дела.", "Да, дела подождут, пока мы говорим."),
}
ROUTE_LINES = ("Хорошо идти вместе. Тише так не бывает, зато можно говорить.",
               "Да и дорога короче, когда не один.",
               "Пока идём рядом, можно и помолчать.",
               "Так и сделаем. Если что замечу, скажу.")
TOKENS = re.compile(r"[а-яё]+", re.IGNORECASE)
PROPER = re.compile(r"[А-ЯЁ][а-яё]{2,}")
COMMON_NAME_FORMS = {"рада", "мир", "мира", "миру", "миром", "мире"}


def select_topic(kind, known_events=(), *, weather="clear", social=False):
    recent = next((FACT_TOPICS[event] for event in known_events
                   if FACT_TOPICS.get(event) in RECENT_TOPICS), None)
    if social and recent:
        return recent
    explicit = FACT_TOPICS.get(kind)
    if explicit in RECENT_TOPICS or explicit == "commission":
        return explicit
    if weather in {"rain", "storm", "fog"} or explicit == "weather":
        return "weather"
    return explicit or ("meal" if social else "work")


@dataclass
class Conversation:
    id: str
    participants: list[dict]
    location: str
    started_tick: int
    topic: str
    turns: list[dict] = field(default_factory=list)
    promises: list[dict] = field(default_factory=list)
    state: str = "open"
    summary: str = ""
    promoted: bool = False
    reminded: str | None = None
    subject: str | None = None
    subject_label: str | None = None
    reminder_line: str | None = None

    def add(self, seq, speaker, speaker_name, line, fact, *, mentions=()):
        if self.state != "open" or len(self.turns) >= MAX_TURNS or any(t["seq"] == seq for t in self.turns):
            return False
        if speaker not in {p["id"] for p in self.participants}:
            return False
        self.turns.append({"seq": seq, "speaker": speaker, "speaker_name": speaker_name,
                           "line": line, "fact": fact, "mentions": list(mentions), "narrated": False})
        self._summarize()
        return True

    def shift(self, topic):
        if self.state != "open" or self.promoted or (self.topic, topic) not in RELATED:
            return False
        self.topic, self.promoted = topic, True
        self._summarize()
        return True

    def refine(self, seq, line):
        if self.narrated >= MAX_NARRATED:
            return False
        turn = next((turn for turn in self.turns if turn["seq"] == seq), None)
        if turn is None or turn["narrated"]:
            return False
        turn.update(line=line, narrated=True)
        return True

    def promise(self, kind, owner, recipient, *, due=None, item=None):
        if self.state != "open" or any(p["kind"] == kind for p in self.promises):
            return False
        self.promises.append({"kind": kind, "owner": owner, "recipient": recipient, "state": "pending",
                              "label": PROMISE_LABELS[kind], "due": due, "item": item})
        self._summarize()
        return True

    def settle(self, promise, *, state):
        if promise["state"] != "pending":
            return None
        line = OUTCOMES[promise["kind"], state]
        promise["state"] = state
        self._summarize()
        return line

    @property
    def narrated(self):
        return sum(turn["narrated"] for turn in self.turns)

    @property
    def pair(self):
        return tuple(sorted(person["id"] for person in self.participants))

    def _summarize(self):
        names = " и ".join(person["name"] for person in self.participants)
        promises = " ".join(f"{promise['label']} ({PROMISE_STATES[promise['state']]})." for promise in self.promises)
        subject = f' «{self.subject_label}»' if self.subject_label else ""
        self.summary = f"{names} говорили {TOPICS[self.topic].lower()}{subject}. {promises}".strip()

    def close(self):
        self.state = "ended"
        self._summarize()

    def allowed(self, through=None):
        return tuple(dict.fromkeys((
            *(person["name"] for person in self.participants),
            *(mention for turn in self.turns[:through] for mention in turn["mentions"]),
        )))

    def snapshot(self, turn_limit=4):
        return {"id": self.id, "participants": [p.copy() for p in self.participants], "location": self.location,
                "started_tick": self.started_tick, "topic": {"id": self.topic, "label": TOPICS[self.topic]},
                "turns": [{k: v for k, v in turn.items() if k not in {"narrated", "mentions"}}
                          for turn in self.turns[-turn_limit:]],
                "promises": [p.copy() for p in self.promises], "state": self.state, "summary": self.summary}

    def dump(self):
        return asdict(self)


def retain(history, thread):
    history[thread.id] = thread
    while len(history) > MAX_CONVERSATIONS:
        del history[next(iter(history))]


def previous_exchange(history, thread):
    matching = [past for past in reversed(history.values()) if past.state == "ended" and past.summary
                and past.pair == thread.pair and past.started_tick < thread.started_tick]
    if any(past.reminded and thread.started_tick - past.started_tick < WEEK_TICKS for past in matching):
        return None
    relevant = next((past for past in matching if thread.subject and past.subject == thread.subject), None)
    relevant = relevant or next((past for past in matching if past.topic == thread.topic), None)
    return relevant or (matching[0] if matching else None)


def reminder(history, thread):
    past = previous_exchange(history, thread)
    return past.summary if past else None


def _name_forms(name):
    name = name.casefold().replace("ё", "е")
    forms = {name}
    if name.endswith(("а", "я", "й", "ь")):
        root = name[:-1]
        forms.update(root + suffix for suffix in ("а", "я", "ы", "и", "е", "у", "ю", "ой", "ей", "ою", "ем", "ям"))
    else:
        forms.update(name + suffix for suffix in ("а", "у", "ом", "е", "ы"))
    return forms


def valid_mentions(line, *, allowed, known_names, known_items, fact):
    """Reject a cast name or catalog item the participants did not introduce."""
    normalize = lambda text: " ".join(TOKENS.findall(text.casefold().replace("ё", "е")))
    words = set(normalize(line).split())
    uppercase = {normalize(word) for word in PROPER.findall(line)}
    words -= COMMON_NAME_FORMS - uppercase
    fact_words = set(normalize(fact).split())
    allowed_forms = set()
    for name in allowed:
        parts = normalize(name).split()
        if parts:
            allowed_forms.update(_name_forms(parts[0]))
    for name in known_names:
        parts = normalize(name).split()
        if not parts:
            continue
        forms = _name_forms(parts[0])
        if forms & words and not forms & (allowed_forms | fact_words):
            return False
    for match in PROPER.finditer(line):
        if match.start() and line[:match.start()].rstrip()[-1:] not in {".", "!", "?", "…"}:
            if normalize(match[0]) not in allowed_forms | fact_words:
                return False
    line_text, fact_text = normalize(line), normalize(fact)
    allowed_items = {normalize(item) for item in allowed}
    for item in known_items:
        label = normalize(item)
        if label and f" {label} " in f" {line_text} " and label not in allowed_items and label not in fact_text:
            return False
    return True
