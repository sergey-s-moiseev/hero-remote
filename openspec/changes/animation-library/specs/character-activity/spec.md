# Занятость персонажей — серверный контракт `activity`

## ADDED Requirements

### Requirement: Поле `activity` в снимке
Сервер SHALL добавлять в снимок поле `activity` героя (в `Campaign.snapshot()`, `hero_remote/campaign.py:398`) и поле `activity` у каждой записи `npcs`, `party`, `guild_adventurers`, `shared_actors` и у каждого вида `street_looks`. Значения SHALL вычисляться из состояния мира в момент снимка; новых полей в сохранении и версии схемы не появляется.

#### Scenario: Снимок после обновления
- **WHEN** клиент читает мир через `/api/world`
- **THEN** у героя, у всех 20 записей `npcs`, у каждой записи `party`, `guild_adventurers`, `shared_actors` и `street_looks` есть строка `activity`

#### Scenario: Старое сохранение
- **WHEN** сервер загружает мир, сохранённый до изменения
- **THEN** мир открывается без миграции, а снимок уже содержит `activity`

### Requirement: Закрытый список значений
Сервер SHALL выдавать в `activity` только значения закрытого списка из 34: общие `idle`, `walk`, `run`, `combat`, `hunt`, `chest`, `pray`, `sleep`, `recover`, `sit`, `drink`, `cards`, `talk`, `listen`, `social`, `cower`, `serve`, `errand`; рабочие движения `hammer`, `sweep`, `tend_bar`, `write`, `pull`, `point`, `scan`, `salute`, `wave`, `beckon`, `dig`, `chop`, `harvest`, `pet`, `inspect`, `drill`.

#### Scenario: Незнакомое значение
- **WHEN** клиент получает `activity`, которой нет в его таблице
- **THEN** персонаж показывается в стойке `idle`, ошибка не прерывает сцену

### Requirement: Правило героя
`activity` героя SHALL определяться первым сработавшим правилом: `combat`; `recover`; `pray`; `sleep`; `chest`; `walk`, а при `travel.reason == "night_escape"` — `run`; `hunt`; `drink` или `cards`; `talk` или `listen`; `talk`, если `_conversation()` называет говорящим героя; иначе `idle`.

#### Scenario: Бой важнее застолья
- **WHEN** герой сидит с кружкой и в этот момент начинается бой
- **THEN** снимок отдаёт `combat`, пока `world.combat` не освободится

#### Scenario: Ночное бегство
- **WHEN** герой ночью убегает от врага к площади
- **THEN** `activity` равно `run`, а не `walk`

#### Scenario: Молитва
- **WHEN** герой помолился в храме и `tick` меньше `prayer_until`
- **THEN** `activity` равно `pray` на всё время молитвы

#### Scenario: Охота на месте
- **WHEN** герой пришёл на место охоты по `pastime`, боя нет
- **THEN** `activity` равно `hunt`, а с началом боя — `combat`

### Requirement: Занятость NPC
`npcs[i].activity` SHALL определяться первым сработавшим правилом: `cower` в окно `attacked ≤ tick < flee`; `recover` в окно `flee ≤ tick < until`; `talk`, когда `_conversation()` называет говорящим этого NPC; `sleep` ночью вне дежурства; рабочее движение при `job == "work"`; `social` на перерыве в таверне; иначе `idle`.

#### Scenario: Нападение на кузнеца
- **WHEN** ночью враг задел Семёна
- **THEN** две секунды его `activity` равно `cower`, затем на время лечения — `recover`

#### Scenario: Писарь говорит с героем
- **WHEN** герой стоит у стойки гильдии и Фрол произносит реплику
- **THEN** `activity` Фрола равно `talk`, а не `write`

#### Scenario: Ночь
- **WHEN** наступает ночь и Савва не заступил на дежурство
- **THEN** его `activity` равно `sleep`, а у Агаты за стойкой — рабочее движение `tend_bar` или `sweep`

### Requirement: Рабочие движения NPC
Рабочее движение SHALL выбираться из таблицы `NPC_WORK` по такту общей поверхности: `movements[(tick // 96 + crc32(id)) % len(movements)]`. Таблица SHALL давать каждому из 20 NPC от одного до трёх движений по решению 10 дизайна.

#### Scenario: Кузнец
- **WHEN** Семён на работе
- **THEN** его `activity` всегда `hammer`

#### Scenario: Мастер причала
- **WHEN** Степан на работе
- **THEN** его `activity` чередуется между `pull` и `hammer` каждые 24 секунды

#### Scenario: Два зрителя
- **WHEN** два игрока смотрят на Степана в один момент
- **THEN** оба снимка отдают одно и то же движение

### Requirement: Спутники и гости
`party[i].activity` SHALL следовать за героем: `combat` в бою, `walk` в пути, `sit` за столом, иначе `idle`. `guild_adventurers[i].activity` и `shared_actors[i].activity` SHALL вычисляться правилом героя для их собственного мира; для авантюриста, нанятого другим игроком, — правилом спутника у его предводителя.

#### Scenario: Отряд в пути
- **WHEN** герой идёт по дороге с двумя спутниками
- **THEN** у обоих `activity` равно `walk`, а с началом боя — `combat`

#### Scenario: Гость мира
- **WHEN** другой игрок дерётся поблизости
- **THEN** его запись в `shared_actors` отдаёт `combat`

### Requirement: Жители улиц
Каждая запись `street_looks` SHALL нести `activity: "errand"`.

#### Scenario: Житель с корзиной
- **WHEN** клиент читает `street_looks.villager_basket`
- **THEN** запись содержит `activity` равное `errand`

### Requirement: Флаг анимации в `/api/view`
`GET /api/view` SHALL отдавать поле `animation` — `legacy` или `mixamo` — из переменной окружения `HERO_REMOTE_ANIMATION`, по умолчанию `ANIMATION_DEFAULT`. Неверное значение SHALL давать `legacy` и запись в журнал. Страница SHALL передавать значение сцене до её загрузки; параметр адреса `?animation=` SHALL иметь приоритет над полем.

#### Scenario: Стенд по умолчанию
- **WHEN** переменная не задана
- **THEN** `/api/view` отдаёт `"animation": "legacy"`, сцена играет прежние позы

#### Scenario: Сравнение на одном стенде
- **WHEN** страница открыта с `?animation=mixamo`
- **THEN** сцена работает на миксере, а соседняя вкладка без параметра — на прежних позах

### Requirement: Откат без пересборки
Переменная `HERO_REMOTE_ANIMATION=legacy` и перезапуск сервера SHALL возвращать прежний вид персонажей без новой экспортной сборки.

#### Scenario: Откат на стенде
- **WHEN** владелец выставил `HERO_REMOTE_ANIMATION=legacy` и перезапустил сервер
- **THEN** после перезагрузки страницы персонажи анимированы как до изменения

### Requirement: 2D-режим без сцены
Страница без 3D-сцены SHALL работать как раньше: новые поля снимка игнорируются, статусные подписи не меняются.

#### Scenario: Нет Godot-сборки
- **WHEN** `/api/view` отдаёт `godot: false`
- **THEN** игра рисуется на холсте и реагирует на команды, как до изменения
