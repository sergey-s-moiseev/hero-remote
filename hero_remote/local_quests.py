"""Surface contracts and the NPCs who offer them."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Evidence:
    place: str
    objective: str
    finding: str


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
    hunt_route: tuple[str, ...] = ()
    source: str = "encounter"
    evidence: tuple[Evidence, ...] = ()


LOCAL_QUESTS = {
    "ford_sign": LocalQuest(
        "Брод без указателя", "Осмотреть брод и отметить безопасное место",
        "ferryman", "ferry", "ford",
        "В таверне говорят, что у брода пропал знак. Смотрительницу можно найти у паромной будки.",
        "Вода спала. Ищи светлые камни у северного берега, там дно твёрже.",
        "По твоим меткам уже прошла телега. Возчик даже брюки не промочил.",
        2, 20, 8, ("ferry", "ford"),
        evidence=(Evidence("ford", "Осмотреть мелководье и отметить безопасный проход",
                           "У светлых камней дно твёрдое. Герой отмечает место для перехода."),),
    ),
    "quarry_log": LocalQuest(
        "Табель под завалом", "Забрать журнал смены у верхней выработки",
        "quarry_master", "quarry_office", "quarry_upper",
        "В каменоломне оборвалась смена. Мастер ищет кого-нибудь, кто доберётся до журнала.",
        "Журнал выше вагонеток. По верхней тропе дойдёшь, не тревожа грибы внизу.",
        "Вот и табель. Теперь хоть понятно, кому записывать простой.",
        3, 24, 10, combat_detour="quarry",
        source="discovery",
        evidence=(Evidence("quarry_upper", "Отыскать табель у верхней выработки",
                           "Под обломками вагонетки герой находит табель смены."),),
    ),
}


ARCHIVE_MIN_LEVEL = 5
ARCHIVE_MAX_LEVEL = 25

# The clerk posts the next commission only after the current one is handed in.
CIVIC_QUESTS = {
    "market_weights": LocalQuest(
        "Мера доверия", "Сверить рыночные гири с описью ратуши",
        "clerk", "town_hall", "market",
        "На доске у ратуши висит просьба проверить гири на рынке.",
        "У торговцев три фунта купеческих, два местных и один исключительно по знакомству. Сверь гири с описью.",
        "Теперь у города одна мера веса. Письма с жалобами прошу взвешивать по ней же.",
        3, 20, 7, source="board",
    ),
    "ferry_manifest": LocalQuest(
        "Кого перевезли", "Сверить журнал переправы с ведомостью ратуши",
        "clerk", "town_hall", "ferry",
        "На доске ратуши просят сверить переправу с городской ведомостью.",
        "Сними выписку со стенда на Рыночном дворе, потом сравни её с журналом у будки.",
        "Семь возов, две козы и один возчик, которого записали в обе категории. Всё сходится.",
        3, 26, 9, source="board",
        evidence=(Evidence("market", "Снять выписку из городской ведомости на Рыночном дворе",
                           "Герой переписывает из ведомости список возов, отправленных к переправе."),
                  Evidence("ferry", "Сверить выписку с журналом у паромной будки",
                           "Герой сверяет выписку с журналом переправы и отмечает расхождения.")),
    ),
    "quarry_markers": LocalQuest(
        "Камни по границе", "Сверить межевые метки у верхней выработки",
        "clerk", "town_hall", "quarry_upper",
        "На доске ратуши появилось поручение проверить границы каменоломни.",
        "Поднимись к верхней выработке. Сравни метки с планом, а если камень сдвинули, отметь где.",
        "Граница оказалась на месте. В следующий раз проверим, кто перерисовал карту.",
        3, 30, 11, source="board",
    ),
    "watch_dispatches": LocalQuest(
        "Сводка двух застав", "Собрать рапорты пограничных дозоров для ратуши",
        "clerk", "town_hall", "east_post",
        "Ратуша ищет опытного курьера для сбора рапортов с обеих застав.",
        "Забери журнал на Западной заставе и сверь отметки с рапортом Восточного дозора.",
        "Теперь у нас есть сводка с обеих застав за одну смену.",
        ARCHIVE_MAX_LEVEL + 1, 72, 23, source="board",
        evidence=(Evidence("west_post", "Снять выписку из журнала Западной заставы",
                           "В выписке отмечены часы смены дозора и обхода дорог."),
                  Evidence("east_post", "Сверить часы обходов с рапортом Восточного дозора",
                           "Отметки из обоих рапортов складываются в общую сводку.")),
    ),
    "quarry_supply_audit": LocalQuest(
        "Уголь для каменоломни", "Сверить заявки каменоломни с ведомостью углежогов",
        "clerk", "town_hall", "quarry_office",
        "Ратуша просит разобраться, на каком участке расходятся записи о поставках угля.",
        "Перепиши отгрузки у углежогов. В табельной каменоломни сравни их с заявками и приёмными листами.",
        "В следующей заявке отдельно укажем уголь, который уже принят на складе.",
        ARCHIVE_MAX_LEVEL + 1, 68, 22, source="board",
        evidence=(Evidence("charcoal_camp", "Переписать журнал отгрузки угля",
                           "Из журнала выписаны даты и объёмы отправленных партий."),
                  Evidence("quarry_office", "Сверить отгрузки с приёмными листами",
                           "Две партии записаны в заявки повторно после доставки.")),
    ),
    "ferry_relief_route": LocalQuest(
        "Переправа для лекарей", "Проверить, как доставлять лекарей и припасы через переправу",
        "clerk", "town_hall", "ferry",
        "Ратуша ищет проводника, чтобы сверить план доставки лекарей за реку.",
        "Возьми план в лечебнице, сверь список ящиков на рынке и проверь расписание у паромной будки.",
        "Ящики доставят к первому рейсу. Лекарям передадим расписание.",
        ARCHIVE_MAX_LEVEL + 1, 78, 25, source="board",
        evidence=(Evidence("hospital", "Взять план выезда лекарей",
                           "В плане отмечено, сколько человек и ящиков нужно перевезти."),
                  Evidence("market", "Сверить количество подготовленных ящиков",
                           "Ящики собраны. Осталось выбрать рейс с достаточным местом."),
                  Evidence("ferry", "Согласовать рейс со смотрительницей переправы",
                           "Смотрительница выделяет место для лекарей и ящиков на первом рейсе.")),
    ),
}

FORTRESS_MIN_LEVEL = 30
FORTRESS_MAX_LEVEL = 50
HUNT_PACK_SIZE = 2
FORTRESS_HUNT_ENEMIES = {
    "watch_oak": ("boar", "dwarf_guard"),
    "quarry_upper": ("fungus", "forge_sentinel"),
    "cold_kiln": ("rat", "forge_sentinel"),
    "forest_cairn": ("crawler", "dwarf_guard"),
    "signal_tower": ("dwarf_guard", "forge_sentinel"),
    "mountain_pass": ("dwarf_guard", "forge_sentinel"),
}
FORTRESS_QUESTS = {
    "fortress_bow": LocalQuest(
        "Под корнями", "Выследить шайку расхитителей и забрать головку ключа из тайника у дозорного дуба",
        "west_ranger", "west_post", "watch_oak",
        "Ефим на западной заставе знает, где спрятали головку ключа от Горного Затвора.",
        "Расхитители нашли наш тайник. Обойди с отрядом их стоянки и доберись до дозорного дуба.",
        "Вот и первая деталь. Видишь отверстие? Сюда войдёт стержень.",
        FORTRESS_MIN_LEVEL, 90, 16,
        hunt_route=("watch_oak", "cold_kiln", "quarry_upper", "forest_cairn", "signal_tower",
                    "watch_oak", "mountain_pass", "cold_kiln", "forest_cairn", "watch_oak"),
    ),
    "fortress_shaft": LocalQuest(
        "Табель старой штольни", "Разбить патрули старой артели и достать стержень ключа из штольни",
        "quarry_master", "quarry_office", "quarry_upper",
        "В северной каменоломне Глеб ищет стержень дворфского ключа.",
        "Дозоры стерегут старые выработки и дороги между ними. Расчисти их с отрядом. На последней штольне ищи знак кирки.",
        "Стержень цел. Теперь нужен крепёж, иначе он провернётся в замке.",
        FORTRESS_MIN_LEVEL, 95, 18,
        hunt_route=("quarry_upper", "mountain_pass", "watch_oak", "signal_tower", "cold_kiln",
                    "quarry_upper", "forest_cairn", "watch_oak", "mountain_pass", "quarry_upper"),
    ),
    "fortress_pin": LocalQuest(
        "Угли под дождём", "Расчистить тропы углежогов и достать штифт из холодной печи",
        "charcoal_burner", "charcoal_camp", "cold_kiln",
        "У юго-западного озера Неля обещала рассказать, куда спрятала крепёж ключа.",
        "На тропах углежогов расплодилась нечисть. Проведи там отряд, а штифт достань из-под третьего кирпича печи.",
        "Штифт ещё держит размер. В дворфском замке и волос может заклинить механизм.",
        FORTRESS_MIN_LEVEL, 90, 16,
        hunt_route=("cold_kiln", "signal_tower", "watch_oak", "forest_cairn", "quarry_upper",
                    "mountain_pass", "cold_kiln", "watch_oak", "signal_tower", "cold_kiln"),
    ),
    "fortress_bit": LocalQuest(
        "Бородка из-под кургана", "Перехватить дозоры хранителей кургана и поднять бородку ключа из-под плиты",
        "forest_keeper", "forest_camp", "forest_cairn",
        "На дальней лесной тропе Ратмир ищет пропавшую бородку ключа.",
        "Дозоры хранителей выходят далеко за лес. Возьми спутников и перехвати их на тропах. Ищи плиту с двумя зарубками.",
        "Зубья уцелели. По ним затвор отличает свой ключ от подделки.",
        FORTRESS_MIN_LEVEL, 100, 18,
        hunt_route=("forest_cairn", "watch_oak", "mountain_pass", "quarry_upper", "signal_tower",
                    "forest_cairn", "cold_kiln", "quarry_upper", "watch_oak", "forest_cairn"),
    ),
    "fortress_collar": LocalQuest(
        "Огонь восточной башни", "Зачистить сигнальные посты и достать воротник ключа из подъёмника башни",
        "east_lookout", "east_post", "signal_tower",
        "На восточной границе Валя хранит схему старой сигнальной башни.",
        "Если оставить дозоры, они предупредят башню. Пройдите по сигнальным постам и проверьте гнездо подъёмника под жаровней.",
        "Вот и воротник. С ним ключ остановится ровно на нужной глубине.",
        FORTRESS_MIN_LEVEL, 105, 20,
        hunt_route=("signal_tower", "mountain_pass", "cold_kiln", "quarry_upper", "watch_oak",
                    "signal_tower", "forest_cairn", "cold_kiln", "mountain_pass", "signal_tower"),
    ),
}

SURFACE_QUESTS = LOCAL_QUESTS | CIVIC_QUESTS | FORTRESS_QUESTS
