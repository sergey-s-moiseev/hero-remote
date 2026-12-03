"""The shared outdoor calendar and the guild's seasonal standings."""

from dataclasses import asdict, dataclass, field
from functools import cache

from .campaign_map import PLACES
from .equipment import RECIPE_CATALOG
from .local_quests import FESTIVAL_QUESTS
from .progression import APTITUDES, CLASSES
from .world import DAY_CYCLE_TICKS, ELITE_SKILLS


SEASON_TICKS = 90 * DAY_CYCLE_TICKS
FESTIVAL_TICKS = 30 * DAY_CYCLE_TICKS
TOURNAMENT_TICKS = 12 * DAY_CYCLE_TICKS


@dataclass(frozen=True)
class Festival:
    id: str
    title: str
    location: str
    description: str
    story: str
    benefit: str
    duration: int = FESTIVAL_TICKS


FESTIVALS = (
    Festival("harvest", "Праздник урожая", "market", "Пирог с первого стола угощает путников.",
             "На Рыночном дворе ставят столы под открытым небом. Куделя приносит пирог, а торговцы выкладывают первый урожай.",
             "Раз в игровой день герой может бесплатно поесть пирога, если ещё не сыт. «Сытость» восстанавливает "
             "2% здоровья в минуту и повышает обучаемость на 10%."),
    Festival("fair", "Ярмарка чужих грузов", "market", "На помосте выставлены привозные вещи. Городской сбор — 10%.",
             "В Оракулово приезжают торговцы со своими товарами и мерками. Аукционист сверяет каждую меру с городской описью.",
             "На аукционе появляются редкие привозные вещи 3–4-го уровня. Ярмарочный сбор повышает их стартовую цену на 10%."),
    Festival("ship", "Прибытие корабля", "trade_port", "У причала сверяют опись нового груза.",
             "К Соляной пристани причалил торговый корабль. Грузчики выносят тюки на берег, а Марфа сверяет их пломбы с описью.",
             "Открывается портовое поручение. За сверку пломб герой получит золото и опыт."),
    Festival("cards", "Ночной турнир по картам", "guild_board", "В гильдии принимают ставки после заката.",
             "После заката в гильдии зажигают свечи над карточными столами. Авантюристы собираются сыграть на золото или вещи.",
             "Победитель получает ещё 4 золотых сверх выигрыша. На ставку по-прежнему можно проиграть золото или вещь.",
             TOURNAMENT_TICKS),
)
FESTIVAL_GREETINGS = {
    "harvest": ("herbalist", "Пирог с первого стола. У него одна просьба: корки не пересчитывать."),
    "fair": ("auctioneer", "Гость с юга привёз меру на полкружки. Пока разобрались, допили всю кружку."),
    "ship": ("harbor_master", "От новой партии тюков пахнет солью. По описи она числится как сухой товар."),
    "cards": ("guild_ranker", "Столам поставили свечи. За победой теперь можно проследить без фонаря."),
}


def festival_at(tick):
    number, offset = divmod(tick, SEASON_TICKS)
    festival = FESTIVALS[number % len(FESTIVALS)]
    return festival if offset < festival.duration else None


def festival_snapshot(tick):
    festival = festival_at(tick)
    if festival:
        quest = FESTIVAL_QUESTS[f"festival_{festival.id}"]
        return {**asdict(festival), "ends_tick": tick // SEASON_TICKS * SEASON_TICKS + festival.duration,
                "place": PLACES[festival.location].label,
                "quest": {"title": quest.title, "level": quest.level, "place": PLACES[quest.office].label}}
    return None


@cache
def fair_stock():
    return tuple(sorted(key for key, recipe in RECIPE_CATALOG.items()
                        if recipe.tier in (3, 4) and recipe.origin == "guild" and not recipe.set_id))


def event_points(event, *, adventurer=False):
    if event.kind in ("quest_reward", "local_quest_reward"):
        return 3
    if event.kind == "victory" and not event.details.get("rewards_suppressed") and (enemy := event.details.get("enemy")):
        kind = enemy.rsplit("-", 1)[0]
        if kind != "training":
            return 1 if adventurer or kind not in ELITE_SKILLS else 2
    if (event.kind == "item_discovered" or adventurer and event.kind == "loot") and event.details.get("rarity") in {
        "blue", "purple", "gold",
    }:
        return 2
    if event.kind == "arena_finished" and event.details.get("outcome") == "victory":
        return 5
    return 0


@dataclass
class HonorBoard:
    season: int | None = None
    festival: str | None = None
    points: dict[str, int] = field(default_factory=dict)
    previous: dict | None = None
    visitors: set[str] = field(default_factory=set)

    def stand(self, roster):
        return sorted(({"id": actor, "name": name, "points": self.points.get(actor, 0)}
                       for actor, name in roster.items()),
                      key=lambda row: (-row["points"], row["name"], row["id"]))

    def dump(self):
        return {**asdict(self), "visitors": sorted(self.visitors)}

    @classmethod
    def load(cls, data):
        return cls(**{**data, "visitors": set(data.get("visitors", ()))})


def roster(campaign, adventurers):
    actors = {actor: profile.name for actor, profile in adventurers.items()}
    if realm := campaign.shared_world:
        actors.update({actor: getattr(session, "name", "Герой") for actor, session in realm.players.items()})
    else:
        actors["hero"] = "Герой"
    return actors


def _public_profile(host, adventurers, actor):
    if actor in adventurers:
        profile = host._adventurer(actor)
    elif peer := host._conversation_actor(actor):
        hero = peer.world.hero
        specialization = CLASSES.get(hero.specialization)
        profile = {
            "gender": peer.hero_gender, "level": hero.level, "hp": hero.hp, "max_hp": hero.max_hp,
            "class": specialization.name if specialization else None, "aptitudes": hero.aptitudes,
            "god_name": peer.god_name,
            "appearance": peer.appearance, "equipment": peer.equipment,
            "equipment_details": peer._equipped_details(),
        }
    else:
        return None
    return {
        **{key: profile[key] for key in ("gender", "level", "hp", "max_hp", "class")},
        "kind": profile.get("role", "Герой"),
        "god_name": profile.get("god_name"),
        "aptitudes": [{"label": label, "points": profile["aptitudes"].get(key, 0)}
                      for key, label in APTITUDES.items()],
        "look": {"gender": profile["gender"], "appearance": profile["appearance"].copy(),
                 "equipment": profile["equipment"].copy(), "details": profile["equipment_details"]},
    }


def honor_participant(campaign, adventurers, actor, *, previous):
    host = campaign._npc_life_host()
    board = host.honor_board
    rows = (board.previous or {}).get("rows", ()) if previous else board.stand(roster(host, adventurers))
    for place, row in enumerate(rows, 1):
        if row["id"] == actor:
            archived = row.get("profile")
            return {"id": actor, "name": row["name"], "points": row["points"], "place": place,
                    "archived": archived is not None,
                    "profile": archived or _public_profile(host, adventurers, actor)}
    return None


def _observers(host):
    if realm := host.shared_world:
        return tuple(session.campaign for session in realm.players.values())
    return (host,)


def _write_news(host, kind, **facts):
    for campaign in _observers(host):
        campaign.world.record(kind, "hero", **facts)
    if realm := host.shared_world:
        for session in realm.players.values():
            session.dirty = True


def synchronize(host, adventurers, tick):
    board = host.honor_board
    number = tick // SEASON_TICKS
    festival = festival_at(tick)
    current = festival.id if festival else None
    if board.season is None:
        board.season, board.festival = number, current
        return
    if board.festival != current or board.season != number:
        if board.festival:
            finished = FESTIVALS[board.season % len(FESTIVALS)]
            _write_news(host, "festival_ended", festival=finished.id, title=finished.title, location=finished.location,
                        visitors=len(board.visitors))
        board.festival = current
        board.visitors.clear()
        if festival:
            _write_news(host, "festival_started", festival=festival.id, title=festival.title, location=festival.location)
    if board.season == number:
        return
    last_season = board.season
    rows = [row for row in board.stand(roster(host, adventurers)) if row["points"]]
    board.previous = {"number": last_season + 1, "rows": rows, "prize": 0}
    for row in rows:
        row["profile"] = _public_profile(host, adventurers, row["id"])
    board.season = number
    board.points.clear()
    if not rows:
        return
    winner = rows[0]
    actor = winner["id"]
    if actor in adventurers:
        prize = 5 * host._adventurer_level(actor)
        host._credit_companions({"shares": {actor: {"xp": 0, "gold": prize}}})
    else:
        campaign = host._conversation_actor(actor)
        prize = 5 * campaign.world.hero.level
        campaign.world.change_gold(prize, "season")
    board.previous["prize"] = prize
    relation = {actor: 2}
    memory = f"honor:{last_season}"
    host.minds["guild_ranker"].remember(memory, "honor_leader", (actor, "guild_office"),
                                         important=True, relations=relation)
    for row in rows:
        participant = host._conversation_actor(row["id"])
        if participant is not None:
            participant.minds["hero"].remember(memory, "honor_win" if row is winner else "honor_loss",
                                                (actor, "guild_office"), important=True)
    for campaign in _observers(host):
        earned = next((row["points"] for row in rows if row["id"] == campaign._social_actor_id()), 0)
        campaign.world.record("honor_season", "hero", season=last_season + 1, leader=winner["name"],
                              points=winner["points"], gap=winner["points"] - earned, prize=prize)
    if realm := host.shared_world:
        for session in realm.players.values():
            session.dirty = True


def record(campaign, adventurers, event):
    if event.actor_id != "hero":
        return
    points = event_points(event, adventurer=campaign.solo_adventurer)
    if not points:
        return
    host = campaign._npc_life_host()
    synchronize(host, adventurers, campaign._surface_tick())
    board = host.honor_board
    actor = campaign._social_actor_id()
    board.points[actor] = board.points.get(actor, 0) + points
    if realm := host.shared_world:
        host_session = realm.players.get(host.shared_actor_id)
        if host_session:
            host_session.dirty = True


def honor_snapshot(campaign, adventurers, tick):
    host = campaign._npc_life_host()
    board = host.honor_board
    number = tick // SEASON_TICKS
    previous = board.previous
    if previous:
        previous = {**previous, "rows": [{key: row[key] for key in ("id", "name", "points")}
                                         for row in previous["rows"]]}
    end = (number + 1) * SEASON_TICKS
    return {"number": number + 1, "ends_tick": end, "days_left": (end - tick - 1) // DAY_CYCLE_TICKS + 1,
            "rows": board.stand(roster(host, adventurers)), "previous": previous,
            "self": campaign._social_actor_id()}
