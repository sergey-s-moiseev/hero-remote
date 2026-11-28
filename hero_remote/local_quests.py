"""Surface contracts and the NPCs who offer them."""
from dataclasses import dataclass


@dataclass(frozen=True)
class LocalQuest:
    title: str
    objective: str
    giver: str
    office: str
    destination: str
    clue: str
    accepted_line: str
    reward_line: str
    level: int
    xp: int
    gold: int
    unlock: tuple[str, str] | None = None
    combat_detour: str | None = None


LOCAL_QUESTS = {
    "ford_sign": LocalQuest(
        "Брод без указателя", "Осмотреть брод и отметить безопасное место",
        "ferryman", "ferry", "ford",
        "В таверне говорят, что у брода пропал знак. Смотрительницу можно найти у паромной будки.",
        "Вода спала. Ищи светлые камни у северного берега, там дно твёрже.",
        "По твоим меткам уже прошла телега. Возчик даже брюки не промочил.",
        2, 20, 8, ("ferry", "ford"),
    ),
    "quarry_log": LocalQuest(
        "Табель под завалом", "Забрать журнал смены у верхней выработки",
        "quarry_master", "quarry_office", "quarry_upper",
        "В каменоломне оборвалась смена. Мастер ищет кого-нибудь, кто доберётся до журнала.",
        "Журнал выше вагонеток. По верхней тропе дойдёшь, не тревожа грибы внизу.",
        "Вот и табель. Теперь хоть понятно, кому записывать простой.",
        3, 24, 10, combat_detour="quarry",
    ),
}
