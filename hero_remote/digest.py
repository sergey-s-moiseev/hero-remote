"""Authored return summaries from confirmed events in the absence window."""

from .campaign_map import PLACES
from .flavor import ENEMY_NAMES
from .inventory import ITEM_NAMES, RARITY_RANK, describe_item, item_rarity
from .local_quests import BEACON_STORY, SURFACE_QUESTS


ABSENCE_SECONDS = 6 * 60 * 60
MAX_ROWS = 7
BEACON_HEADLINES = {
    "beacon_oil": "У дозора есть масло для маяка",
    "beacon_surveyor": "Геодезиста нашли у кургана",
    "beacon_cause": "Дозор раскрыл причину поломки маяка",
    "beacon_light": "На Каменном перевале снова виден огонь",
}
LOOT_QUALITY = {"blue": "Редкая находка", "purple": "Эпическая находка", "gold": "Легендарная находка"}
FESTIVAL_ICONS = {"harvest": "harvest", "fair": "fair", "ship": "ship", "cards": "cards"}


def _row(event):
    kind, facts = event.kind, event.details
    if facts.get("quiet_gear"):
        return None
    if kind == "beacon_progress" and (title := BEACON_HEADLINES.get(facts.get("target"))):
        finished = facts.get("completed") is True
        finding = ("У Восточного дозора повесили доску в память об открытии перевала."
                   if finished else facts["finding"])
        return (100 if finished else 89), ("beacon", "story"), "lantern", title, (
            f'{finding} Среди участников — {facts["participant_name"]}.'
        ), "Как зажгли маяк" if finished else "Что выяснил дозор", None
    if kind in {"loot", "item_discovered"} and (item := facts.get("item")) in ITEM_NAMES:
        rarity = item_rarity(item, facts.get("rarity"))
        if kind == "item_discovered" or rarity in LOOT_QUALITY:
            exact_card = facts.get("card")
            card = (exact_card or describe_item(item, rarity, visual=True)) | {"item": item, "rarity": rarity}
            place = PLACES.get(facts.get("location"))
            note = "У этого силуэта теперь есть место в твоей коллекции."
            if place:
                note = f"Первая отметка об этой находке на карте — {place.label}."
            if rarity in LOOT_QUALITY:
                quality = LOOT_QUALITY[rarity]
                hook = card.get("caption") or next(
                    (prop["text"] for prop in card.get("special_properties", ()) if prop.get("text")), None)
                note = f"{quality}. {hook}" if hook else f"{quality}. Характеристики сохранились в карточке."
            score = 68 + RARITY_RANK[rarity] * 5 + bool(exact_card)
            return score, ("discovery", item), "gem", card["name"], note, "Рассмотреть находку", card
    if kind == "arena_finished" and (outcome := facts.get("outcome")) in {"victory", "defeat", "draw"}:
        opponent = facts["opponent"]
        title = {"victory": f"{opponent} уступает Сыпучий круг", "defeat": f"{opponent} берёт верх на арене",
                 "draw": f"{opponent} уходит с арены с ничьей"}[outcome]
        prize = facts.get("prize") or {}
        if not prize.get("converted_gold") and (item := ITEM_NAMES.get(prize.get("item"))):
            note = f"Из круга герой вынес трофей — «{item}»."
        elif facts["gold"]:
            note = f'После поединка герой унёс из круга {facts["gold"]} золота.'
        else:
            note = "В дневнике сохранилось, как шёл поединок."
        return 78, ("arena", facts.get("match_id")), "shield", title, note, "Посмотреть поединок", None
    if kind == "fortress_floor_cleared":
        titles = {1: ("В Горном Затворе открылась литейная", "Воротная стража пала. Группа может спуститься глубже."),
                  2: ("Путь в твердыню открыт", "Страж горнов больше не держит лестницу."),
                  3: ("Горный Затвор взят", "Комендант пал. Экспедиция дошла до конца.")}
        if stage := titles.get(facts.get("floor")):
            return 95, ("fortress", "floor"), "sword", *stage, "Чем кончилась вылазка", None
    if kind in {"festival_started", "festival_ended"} and (icon := FESTIVAL_ICONS.get(facts.get("festival"))):
        if kind == "festival_ended":
            note = f'Праздник закончился. На нём успели побывать {facts["visitors"]} жителей и гостей.'
        else:
            place = PLACES[facts["location"]].label
            note = f"Праздник открылся здесь — {place}."
        return 81, ("festival", facts["festival"]), icon, facts["title"], note, "Читать запись о празднике", None
    if kind == "honor_season":
        return 82, ("honor", facts["season"]), "honor", f'{facts["leader"]} возглавляет доску почёта', (
            f'За {facts["points"]} очков в этом сезоне гильдия выдаёт {facts["prize"]} золота.'
        ), "Читать итоги сезона", None
    if kind == "conversation_promise" and facts.get("state") in {"fulfilled", "broken"}:
        title = "Слово сдержали" if facts["state"] == "fulfilled" else "Уговор сорвался"
        return 76, ("promise", facts["thread"], facts["promise_kind"]), "party", title, facts["line"], (
            "Открыть историю разговора"), None
    if kind == "local_quest_reward" and (quest := SURFACE_QUESTS.get(facts.get("target"))) and facts["target"] not in BEACON_STORY:
        if quest.unlock:
            note = f"После этого дела открылся путь — {PLACES[quest.unlock[1]].label}."
        else:
            note = f'За это дело в селе заплатили {facts["gold"]} золота. Герою досталось ещё {facts["xp"]} опыта.'
        return 63, ("quest", facts.get("quest_id")), "scroll", quest.title, note, "Узнать, чем кончилось дело", None
    if kind == "defeat":
        note = (f'Герой выбрался, но на дороге осталось {facts["lost_gold"]} золота.'
                if facts.get("lost_gold") else "Герой выбрался и уберёг кошель.")
        return 76, ("defeat", "hero"), "frailty", "Поход пошёл наперекосяк", note, "Восстановить ход боя", None
    if kind == "victory" and facts.get("xp", 0) > 0:
        enemy = ENEMY_NAMES.get(facts["enemy"].split("-", 1)[0], "Противник")
        return 48, ("victory", enemy), "sword", f"На дороге повержен противник · {enemy}", (
            f'Герой вышел из боя с победой и набрал {facts["xp"]} опыта.'), "Открыть запись о бое", None
    if kind == "weather_changed" and facts.get("weather") == "storm":
        return 35, ("weather", "storm"), "storm", "Над Оракуловом ударил гром", (
            "Дождь размочил дороги. В такую погоду стоит смотреть под ноги."), None, None
    if kind == "possession_impulse" and (postcard := facts.get("postcard")):
        destination = PLACES.get(postcard.get("location"))
        label = destination.label if destination else "На прогулке"
        return 55, ("postcard", event.seq), "sun", f"Вид с дороги · {label}", (
            postcard.get("caption") or "Память о прогулке."), "Открыть запись о прогулке", None
    return None


def build_digest(events, last_seen_at, now):
    if last_seen_at is None or now - last_seen_at < ABSENCE_SECONDS:
        return None
    elapsed_hours = int((now - last_seen_at) // 3600)
    start, end = int(last_seen_at * 1000), int(now * 1000)
    candidates = []
    for event in events:
        if event.occurred_at_ms is not None and start < event.occurred_at_ms <= end and (entry := _row(event)):
            candidates.append((event, entry))
    candidates.sort(key=lambda pair: (pair[1][0], pair[0].seq), reverse=True)
    rows, seen = [], set()
    for event, (_, key, icon, title, note, action, card) in candidates:
        if key in seen:
            continue
        if key[0] in {"victory", "weather"} and len(rows) >= 4:
            continue
        seen.add(key)
        row = {"seq": event.seq, "icon": icon, "title": title, "note": note}
        if action:
            row["action"] = action
        if key[0] == "beacon" and event.details.get("completed"):
            row["thumbnail"] = "/art/digest/beacon.webp"
        if card:
            row["item"] = card
        if not rows and event.details.get("postcard") and event.details.get("_postcard_image"):
            row["image"] = f"/api/world/postcard/{event.seq}"
        rows.append(row)
        if len(rows) == MAX_ROWS:
            break
    if len(rows) < 3:
        return None
    factor = elapsed_hours % 100
    unit = ("часов" if 11 <= factor <= 14 else {1: "час", 2: "часа", 3: "часа", 4: "часа"}.get(factor % 10, "часов"))
    return {"id": str(start), "title": f"Вести Оракулова за {elapsed_hours} {unit}", "rows": rows}
