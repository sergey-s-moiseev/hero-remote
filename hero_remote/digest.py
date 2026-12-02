"""A bounded account of the events since the player's last visit."""

from copy import deepcopy
import re

from .campaign_map import PLACES
from .flavor import ENEMY_NAMES
from .inventory import ITEM_NAMES, RARITY_RANK, describe_item, item_rarity
from .local_quests import BEACON_STORY, SURFACE_QUESTS
from .progression import CLASS_NAMES


ABSENCE_SECONDS = 6 * 60 * 60
_EDITORIAL_LITERAL = re.compile(
    r"«[^»]+»|\d+(?:[\u202f\u00a0.,]\d+)*(?:\s+"
    r"(?:раза? (?:в храме|вне храма)|поручени[еяй]|подземн\w+ вылаз\w+|"
    r"бо[йяё]в?|круж\w+ эля|человек|золотых))?\b"
)
_EDITORIAL_MARKER = re.compile(r"\[\d+\]")
_EDITORIAL_WORD = re.compile(r"[^\W\d_]+")
_EDITORIAL_REFERENCE = {
    "actor": "имя человека в именительном падеже",
    "enemy": "имя противника в именительном падеже",
    "item": "название предмета в именительном падеже",
    "festival": "название праздника в именительном падеже",
    "place": "название места в именительном падеже",
}


def _editorial_hint(value):
    if isinstance(value, dict):
        return _EDITORIAL_REFERENCE[value["kind"]]
    if value.startswith("«"):
        return "название в кавычках"
    return re.sub(r"\d+(?:[\u202f\u00a0.,]\d+)*", "число", value)


def edit_digest(digest, gender, rewrite):
    """Give the editor readable facts and put original links and figures back into the copy."""
    blocks = [digest["lead"], *(story["parts"] for story in digest["stories"])]
    paragraphs, tokens, originals, structure = [], [], [], []

    def encode(parts):
        parts = [part for part in parts if isinstance(part, str) or "extra" not in part]
        literals = []

        def marker(value):
            key = f"[{len(literals)}]"
            literals.append(value)
            return key

        text = ""
        for part in parts:
            if isinstance(part, str):
                text += _EDITORIAL_LITERAL.sub(lambda m: marker(m[0]), part)
            else:
                text += marker(part)
        index = len(paragraphs)
        paragraphs.append({"text": text.strip(), "markers": {
            f"[{i}]": _editorial_hint(value) for i, value in enumerate(literals)
        }})
        tokens.append(literals)
        originals.append(parts)
        return index

    for block in blocks:
        structure.append((encode(block), [encode(part["extra"]) for part in block
                                          if isinstance(part, dict) and "extra" in part]))

    result = rewrite({"gender": gender, "paragraphs": paragraphs})
    if not isinstance(result, list) or len(result) != len(paragraphs):
        return digest
    decoded = []
    for paragraph, line, literals, original in zip(paragraphs, result, tokens, originals):
        line = line.strip() if isinstance(line, str) else ""
        prose = _EDITORIAL_MARKER.sub("", line)
        if (not line or line == paragraph["text"] or not line.isprintable() or len(line) > len(paragraph["text"]) + 28
                or not re.search(r"[а-яё]", prose, re.IGNORECASE)
                or any(c.isnumeric() or c in "<>[]{}" or c.isascii() and c.isalpha() for c in prose)
                or _EDITORIAL_MARKER.findall(line) != list(paragraph["markers"])):
            decoded.append(original)
            continue
        text_parts = []
        start = 0
        for match, literal in zip(_EDITORIAL_MARKER.finditer(line), literals):
            if isinstance(literal, str) and literal[0].isdigit():
                unit = _EDITORIAL_WORD.search(literal)
                following = _EDITORIAL_WORD.match(line[match.end():].lstrip())
                if unit and following and unit[0].casefold() == following[0].casefold():
                    text_parts = None
                    break
            text_parts.extend((line[start:match.start()], literal))
            start = match.end()
        decoded.append([*text_parts, line[start:]] if text_parts is not None else original)

    if decoded == originals:
        return digest
    edited = [[*decoded[main], *({"extra": [" ", *decoded[extra]]} for extra in extras)]
              for main, extras in structure]
    return {**digest, "lead": edited[0], "stories": [
        {**story, "parts": parts} for story, parts in zip(digest["stories"], edited[1:])
    ]}


def _number(amount, singular, few, many):
    form = many if 11 <= amount % 100 <= 14 else {1: singular, 2: few, 3: few, 4: few}.get(amount % 10, many)
    return f"{amount:,}".replace(",", "\u202f") + f" {form}"


def _duration(seconds):
    minutes = int(seconds // 60)
    years, minutes = divmod(minutes, 365 * 24 * 60)
    days, minutes = divmod(minutes, 24 * 60)
    hours, minutes = divmod(minutes, 60)
    units = [(years, "год", "года", "лет"), (days, "день", "дня", "дней"),
             (hours, "час", "часа", "часов"), (minutes, "минута", "минуты", "минут")]
    return " ".join([_number(*unit) for unit in units if unit[0]][:2])


def _ref(kind, label, **details):
    return {"kind": kind, "label": label, **details}


def _place(place_id):
    if place := PLACES.get(place_id):
        return _ref("place", place.label, id=place_id)
    return ""


class AbsenceArchive:
    def __init__(self, data=None):
        data = data or {}
        self.counts = data.get("counts", {}).copy()
        self.highlights = data.get("highlights", {}).copy()

    def dump(self):
        return {"counts": self.counts, "highlights": self.highlights}

    def _count(self, key):
        self.counts[key] = self.counts.get(key, 0) + 1

    def _pick(self, key, event, weight=0, **facts):
        previous = self.highlights.get(key)
        if previous is None or (weight, event.seq) > (previous["weight"], previous["seq"]):
            self.highlights[key] = {"weight": weight, "seq": event.seq, **facts}

    def collect(self, events, since, until=None):
        if since is None:
            return
        start, end = int(since * 1000), int(until * 1000) if until is not None else None
        for event in events:
            stamp = event.occurred_at_ms
            if stamp is not None and stamp > start and (end is None or stamp <= end):
                self._collect(event)

    def _collect(self, event):
        kind, facts = event.kind, event.details
        if kind == "prayer":
            self._count("temple" if facts.get("location") == "temple" else "field")
        elif kind == "tavern_drink":
            self._count("drinks")
        elif kind in ("tavern_chat", "guild_chat", "party_formed") and (partner := facts.get("speaker_id")):
            interaction = facts.get("interaction", {})
            if kind != "guild_chat" or interaction.get("status") == "completed":
                self._pick("company", event, int(kind == "tavern_chat"), id=partner, name=facts.get("partner"), scene=kind)
        elif kind == "victory" and not facts.get("rewards_suppressed"):
            enemy = facts.get("enemy", "").split("-", 1)[0]
            if enemy in ENEMY_NAMES and enemy != "training":
                self._count("wins")
                self._pick("enemy", event, facts.get("level", 1) + 100 * (enemy in ("boss", "fortress_castellan")),
                           id=enemy, level=facts.get("level"), hp=facts.get("max_hp"), attack=facts.get("attack"))
        elif kind == "defeat":
            self._count("defeats")
        elif kind == "delve_finished":
            self._count("delves")
            self._pick("delve", event, id=facts.get("site"))
        elif kind in ("quest_reward", "local_quest_reward"):
            self._count("quests")
        elif kind in ("class_decision", "spell_learned"):
            title = CLASS_NAMES.get(facts.get("action")) if kind == "class_decision" else facts.get("skill")
            if title:
                self._pick("growth", event, title=title, spell=kind == "spell_learned")
        elif kind in ("loot", "equipped", "item_discovered") and not facts.get("quiet_gear"):
            item = facts.get("item")
            if item in ITEM_NAMES:
                rarity = item_rarity(item, facts.get("rarity"))
                rank = RARITY_RANK[rarity]
                if rank >= RARITY_RANK["blue"] or kind == "equipped":
                    self._pick("gear", event, rank * 4 + int(kind == "equipped"), item=item, rarity=rarity,
                               equipped=kind == "equipped", card=deepcopy(facts.get("card")),
                               property_ids=facts.get("property_ids", ()))
        elif kind in ("potion_used", "tonic_used"):
            self._count("potions")
            self._pick("potion", event, int(kind == "tonic_used"), item=facts.get("item", "potion"))
        elif kind in ("festival_started", "festival_ended"):
            if kind == "festival_ended":
                self._count("festivals")
            self._pick("festival", event, id=facts.get("festival"), name=facts.get("title"),
                       ended=kind == "festival_ended", visitors=facts.get("visitors"), place=facts.get("location"))
        elif kind == "beacon_progress" and facts.get("target") in BEACON_STORY:
            self._pick("town", event, 3 + int(bool(facts.get("completed"))), kind=kind, id=facts["target"],
                       completed=facts.get("completed"), actor=event.actor_id, name=facts.get("participant_name"))
        elif kind == "honor_season" and facts.get("leader"):
            self._pick("town", event, 2, kind=kind, name=facts["leader"], prize=facts.get("prize", 0))
        elif kind == "adventurer_solo_reward" and (quest := SURFACE_QUESTS.get(facts.get("target"))):
            self._pick("town", event, 1, kind=kind, actor=event.actor_id, title=quest.title, place=quest.destination)


def _item_ref(fact):
    item = fact["item"]
    rarity = fact.get("rarity") or item_rarity(item)
    card = fact.get("card") or describe_item(item, rarity, visual=True, property_ids=fact.get("property_ids", ()))
    return _ref("item", card["name"], item={**card, "item": item, "rarity": rarity})


def build_digest(events, last_seen_at, now, *, name="Герой", gender="male", hero_actor_id=None, archive=None):
    if last_seen_at is None or now - last_seen_at < ABSENCE_SECONDS:
        return None
    data = AbsenceArchive(archive.dump() if archive else None)
    data.collect(events, last_seen_at, now)
    counts, highlights = data.counts, data.highlights
    if not (counts or highlights):
        return None
    feminine = gender == "female"
    ending = "а" if feminine else ""
    lead = ["Пока вас не было, ", _ref("actor", name, id="hero")]
    temple, field = counts.get("temple", 0), counts.get("field", 0)
    if temple or field:
        visits = []
        if temple:
            visits.append(_number(temple, "раз", "раза", "раз") + " в храме")
        if field:
            visits.append(_number(field, "раз", "раза", "раз") + " вне храма")
        lead.append(f" молил{'ась' if feminine else 'ся'} вам " + " и ".join(visits) + ".")
    else:
        lead = ["Герой выпуска — ", lead[1], "."] if not feminine else ["Героиня выпуска — ", lead[1], "."]
    if (quests := counts.get("quests")):
        lead.append(f" Сдал{ending} {_number(quests, 'поручение', 'поручения', 'поручений')}.")
    if growth := highlights.get("growth"):
        action = "Освоил" if growth["spell"] else "Выбрал"
        subject = "заклинание" if growth["spell"] else "специализацию"
        line = f' {action}{ending} {subject} «{growth["title"]}».'
        lead.append({"extra": [line]} if temple or field or quests else line)

    stories = []
    social = []
    if company := highlights.get("company"):
        line = {"tavern_chat": "За одним столом в таверне — ", "guild_chat": "Собеседник в гильдии — ",
                "party_formed": "Среди спутников в новом отряде — "}[company["scene"]]
        social.extend([line, _ref("actor", company["name"], id=company["id"]), "."])
    if (drinks := counts.get("drinks")):
        social.append(f"{' ' if social else ''}В таверне выпил{ending} {_number(drinks, 'кружку', 'кружки', 'кружек')} эля.")
    if social:
        stories.append({"kind": "company", "heading": "Знакомые лица", "parts": social})

    road = []
    if (delves := counts.get("delves")):
        road.append(f"Завершил{ending} {_number(delves, 'подземную вылазку', 'подземные вылазки', 'подземных вылазок')}")
        if place := _place(highlights["delve"]["id"]):
            road.extend([". Последняя — ", place])
        road.append(".")
    if (wins := counts.get("wins")):
        enemy = highlights["enemy"]
        road.extend([f"{' ' if road else ''}Выиграл{ending} {_number(wins, 'бой', 'боя', 'боёв')}. Среди противников — ",
                     _ref("enemy", ENEMY_NAMES[enemy["id"]], id=enemy["id"], level=enemy["level"],
                          hp=enemy["hp"], attack=enemy["attack"]), "."])
    if (defeats := counts.get("defeats")):
        road.append(f"{' ' if road else ''}Неудачных боёв — {defeats}.")
    gear = highlights.get("gear")
    if gear:
        verb = f"Надел{ending}" if gear["equipped"] else "Нашла" if feminine else "Нашёл"
        road.extend([f"{' ' if road else ''}{verb} ", _item_ref(gear), "."])
    if (potion := highlights.get("potion")) and (not gear or potion["item"] != "potion"):
        line = [f"{' ' if road else ''}Пригодилось зелье «", _item_ref(potion), "»."]
        if gear:
            road.append({"extra": line})
        else:
            road.extend(line)
    if road:
        stories.insert(0, {"kind": "expedition", "heading": "Полевые заметки", "parts": road})

    town = []
    if (festival := highlights.get("festival")) and festival["name"]:
        if counts.get("festivals", 0) > 1:
            town.append(f"За это время завершилось праздников — {counts['festivals']}. ")
        town.extend([_ref("festival", festival["name"], id=festival["id"], visitors=festival["visitors"],
                          place=PLACES[festival["place"]].label if festival["place"] in PLACES else None),
                     (f" собрал гостей и жителей — {festival['visitors']} человек." if festival["visitors"]
                      else " завершился." if festival["ended"] else " открылся в городе.")])
    if (news := highlights.get("town")):
        secondary = [" "] if town else []
        if news["kind"] == "beacon_progress":
            actor_id = "hero" if news["actor"] == hero_actor_id else news["actor"]
            if news["completed"]:
                secondary.extend(["Маяк снова зажгли. Среди участников — ", _ref("actor", news["name"], id=actor_id), "."])
            else:
                secondary.extend(["Восстановлением маяка занимается и ", _ref("actor", news["name"], id=actor_id), "."])
        elif news["kind"] == "honor_season":
            secondary.extend([_ref("actor", news["name"]), f" возглавляет доску почёта. Приз — {news['prize']} золотых."])
        else:
            secondary.extend([_ref("actor", None, id=news["actor"]), f" — поручение «{news['title']}» сдано."])
        if town and news["kind"] != "beacon_progress":
            town.append({"extra": secondary})
        else:
            town.extend(secondary)
    if town:
        stories.append({"kind": "town", "heading": "В городе", "parts": town})
    return {"id": str(int(last_seen_at * 1000)), "duration": _duration(now - last_seen_at),
            "published_at": int(now * 1000), "lead": lead, "stories": stories}
