"""Tonics sold by the village's specialists."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Tonic:
    name: str
    vendor: str
    price: int
    description: str


TONICS = {
    "yarrow_extract": Tonic("Тысячелистник", "herbalist", 14, "Восстанавливает до 15% максимального здоровья."),
    "bark_skin": Tonic("Дубовая кора", "potter", 11, "На 2 меньше входящего урона на 60 секунд."),
    "ember_tonic": Tonic("Угольная искра", "blacksmith", 12, "+2 к урону атак на 45 секунд."),
    "trail_draught": Tonic("Дорожный ветер", "ferryman", 9, "Переходы на 18% короче в течение 100 секунд."),
    "clear_head": Tonic("Чистая голова", "innkeeper", 7, "Снимает похмелье."),
}
