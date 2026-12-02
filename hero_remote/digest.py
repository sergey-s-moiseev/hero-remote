"""A bounded account of the events since the player's last visit."""

from copy import deepcopy

from .campaign_map import PLACES
from .flavor import ENEMY_NAMES
from .inventory import ITEM_NAMES, RARITY_RANK, describe_item, item_rarity
from .local_quests import BEACON_STORY, SURFACE_QUESTS
from .progression import CLASS_NAMES


ABSENCE_SECONDS = 6 * 60 * 60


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


def build_digest(events, last_seen_at, now, *, name="Герой", gender="male", archive=None):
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
        context = "За всё это время" if company and company["scene"] == "tavern_chat" else "В таверне"
        social.append(f"{' ' if social else ''}{context} выпил{ending} {_number(drinks, 'кружку', 'кружки', 'кружек')} эля.")
    if social:
        stories.append({"heading": "Знакомые лица", "parts": social})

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
        stories.insert(0, {"heading": "Полевые заметки", "parts": road})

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
            secondary.extend([_ref("actor", news["name"], id=news["actor"]),
                         " — среди тех, кто вновь зажёг маяк." if news["completed"] else " — среди тех, кто восстанавливает маяк."])
        elif news["kind"] == "honor_season":
            secondary.extend([_ref("actor", news["name"]), f" возглавляет доску почёта. Приз — {news['prize']} золотых."])
        else:
            secondary.extend([_ref("actor", None, id=news["actor"]), f" — поручение «{news['title']}» сдано."])
        if town and news["kind"] != "beacon_progress":
            town.append({"extra": secondary})
        else:
            town.extend(secondary)
    if town:
        stories.append({"heading": "В городе", "parts": town})
    return {"id": str(int(last_seen_at * 1000)), "duration": _duration(now - last_seen_at),
            "published_at": int(now * 1000), "lead": lead, "stories": stories}
