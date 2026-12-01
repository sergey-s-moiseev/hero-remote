"""Authored return summaries from confirmed events in the absence window."""

from .campaign_map import PLACES
from .flavor import ENEMY_NAMES
from .inventory import ITEM_NAMES, RARITY_RANK
from .local_quests import BEACON_STORY, SURFACE_QUESTS


ABSENCE_SECONDS = 6 * 60 * 60
MAX_ROWS = 7
BEACON_HEADLINES = {
    "beacon_oil": "Масло доставили на перевал",
    "beacon_surveyor": "Геодезист нашёлся у кургана",
    "beacon_cause": "Дозор выяснил причину поломки",
    "beacon_light": "Маяк на перевале снова горит",
}
LOOT_NOTES = {"blue": "Редкая добыча.", "purple": "Эпическая добыча.", "gold": "Легендарная добыча."}


def _row(event):
    kind, facts = event.kind, event.details
    if kind == "beacon_progress" and (title := BEACON_HEADLINES.get(facts.get("target"))):
        finished = facts.get("completed") is True
        note = ("У Восточного дозора повесили доску об открытии перевала." if finished else facts["finding"])
        return (100 if finished else 89), ("beacon", facts["target"]), "lantern", title, (
            f'{note} Участник — {facts["participant_name"]}.')
    if kind in {"loot", "item_discovered"} and (item := facts.get("item")) in ITEM_NAMES:
        rarity = facts.get("rarity")
        if kind == "item_discovered" or rarity in LOOT_NOTES:
            rank = RARITY_RANK.get(rarity, 0)
            note = "У этой находки теперь есть запись в описи." if kind == "item_discovered" else LOOT_NOTES[rarity]
            return 67 + rank * 5, ("discovery", item), "gem", f"Находка · {ITEM_NAMES[item]}", note
    if kind == "arena_finished" and (outcome := {"victory": "Победа", "defeat": "Поражение", "draw": "Ничья"}.get(facts.get("outcome"))):
        return 78, ("arena", facts.get("match_id")), "shield", f"Арена · {outcome}", (
            f'Соперник — {facts["opponent"]}. Золото за бой — {facts["gold"]}.')
    if kind == "conversation_promise" and facts.get("state") in {"fulfilled", "broken"}:
        title = "Обещание исполнили" if facts["state"] == "fulfilled" else "Обещание сорвалось"
        return 72, ("promise", facts["thread"], facts["promise_kind"]), "party", title, facts["line"]
    if kind == "local_quest_reward" and (quest := SURFACE_QUESTS.get(facts.get("target"))) and facts["target"] not in BEACON_STORY:
        return 63, ("quest", facts.get("quest_id")), "scroll", f"Сдано · {quest.title}", (
            f'Награда — {facts["gold"]} золота и {facts["xp"]} опыта.')
    if kind == "defeat":
        note = (f'Потеряно {facts["lost_gold"]} золота.' if facts.get("lost_gold") else "Золото осталось при герое.")
        return 76, ("defeat", "hero"), "frailty", "Возвращение после поражения", note
    if kind == "victory" and facts.get("xp", 0) > 0:
        enemy = ENEMY_NAMES.get(facts["enemy"].split("-", 1)[0], "Противник")
        return 48, ("victory", enemy), "sword", f"Победа · {enemy}", f'За бой получено {facts["xp"]} опыта.'
    if kind == "weather_changed" and facts.get("weather") == "storm":
        return 35, ("weather", "storm"), "storm", "Над селом началась гроза", "Дороги на время стали мокрыми."
    if kind == "possession_impulse" and (postcard := facts.get("postcard")):
        destination = PLACES.get(postcard.get("location"))
        label = destination.label if destination else "На прогулке"
        return 55, ("postcard", event.seq), "sun", f"Вид с дороги · {label}", postcard.get("caption", "Память о прогулке.")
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
    for event, (_, key, icon, title, note) in candidates:
        if key in seen or (key[0] == "beacon" and sum(other[0] == "beacon" for other in seen) >= 2):
            continue
        seen.add(key)
        row = {"seq": event.seq, "icon": icon, "title": title, "note": note}
        if not rows and event.details.get("postcard") and event.details.get("_postcard_image"):
            row["image"] = f"/api/world/postcard/{event.seq}"
        rows.append(row)
        if len(rows) == MAX_ROWS:
            break
    if len(rows) < 3:
        return None
    factor = elapsed_hours % 100
    unit = ("часов" if 11 <= factor <= 14 else {1: "час", 2: "часа", 3: "часа", 4: "часа"}.get(factor % 10, "часов"))
    lead = ("Свежая весть Восточного дозора с Каменного перевала."
            if rows[0]["icon"] == "lantern" else "Записи из походного журнала и вести из села.")
    return {"id": str(start), "title": f"Вести Оракулова за {elapsed_hours} {unit}", "lead": lead, "rows": rows}
