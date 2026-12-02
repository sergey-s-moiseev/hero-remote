"""Limits and defaults for the server's gameplay settings."""

from dataclasses import dataclass, field, fields
from hashlib import sha256


def parameter(default, minimum, maximum, label):
    return field(default=default, metadata={"min": minimum, "max": maximum, "label": label})


@dataclass(frozen=True)
class Balance:
    starting_gold: int = parameter(20, 0, 200, "Золото нового героя")
    healing_cooldown_seconds: int = parameter(60, 1, 300, "Перерыв между лечениями, с")
    min_expedition_hp_percent: int = parameter(15, 1, 90, "Порог отступления, % HP")
    tavern_rest_cost: int = parameter(5, 1, 50, "Цена отдыха в таверне")
    tavern_rest_seconds: int = parameter(30, 1, 180, "Длительность отдыха, с")
    contract_base_gold: int = parameter(8, 0, 100, "Базовая награда за основное поручение")
    first_boss_gold: int = parameter(50, 0, 500, "Награда за первую победу над боссом")
    ordinary_gear_drop_percent: int = parameter(42, 0, 100, "Шанс экипировки с обычного врага, %")

    @property
    def revision(self):
        return '"' + sha256(repr(self).encode()).hexdigest() + '"'

    def __post_init__(self):
        for setting in fields(self):
            value = getattr(self, setting.name)
            minimum, maximum = setting.metadata["min"], setting.metadata["max"]
            if type(value) is not int or not minimum <= value <= maximum:
                raise ValueError(f'{setting.metadata["label"]} — целое число от {minimum} до {maximum}')


DEFAULT_BALANCE = Balance()
