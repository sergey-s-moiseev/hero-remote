# Библиотека анимаций из Mixamo, миксер поз и `activity` (animation-library)

## Why
Все персонажи двигаются одной процедурной схемой. `HeroAvatar.animate()` (`godot/assets/hero_avatar.gd:492`) крутит четыре шарнира тела-прототипа, `MeshyHero.pose()` (`godot/assets/meshy_hero.gd:187`) переносит их на скелет из 15 костей; таз и голова не анимируются, сон, карты, молитва и поза за столом — фиксированные углы (`sit_at_table`, `card_game_pose`, `prayer_pose` в `hero_avatar.gd:412–594`). Все NPC стоят с одним и тем же дыханием (`godot/view.gd:1666`), три боевых действия героя — одна кривая руки (`_action_arms`, `hero_avatar.gd:553`). Проба переноса ([retarget-probe.md](references/retarget-probe.md)) показала, что клипы Mixamo ложатся на скелет без его изменения. Нужен конвейер «клип → библиотека → миксер», контракт занятости на сервере и таблицы «что делает → что видно», чтобы деревня жила.

## What Changes
- `tools/bake_animation.py` (Blender): переносит клипы Mixamo на скелет по формулам пробы, приводит «на место», передискретизирует в 24 fps, рендерит контактный лист на клип и отказывает по закрытому списку ошибок. Промежуточный JSON лежит в `.bench/animation-bake/`, вне git.
- `tools/pack_animation_library.gd` (Godot headless): собирает один ресурс `godot/assets/animations/animation_library.res` (`AnimationLibrary`) с метаданными клипов и бюджетом ≤ 1,0 МБ в web-сборке.
- Клип-сет v1 — 49 клипов ([clip-set.md](references/clip-set.md)): стойка, походки, разговор, жесты, стол, сон, молитва, бой и 16 рабочих движений; где у Mixamo нет клипа — прокси по решению Сергея.
- Сервер добавляет в снимок `activity` — чем занят герой, каждый NPC, каждый авантюрист и гость мира. Список закрыт (34 значения), рабочие движения NPC чередуются по тику. В `/api/view` приходит флаг анимации.
- Клиент: миксер поз на `AnimationTree` (стойка и походка → вариация простоя по seed персонажа → один оверлей → процедурные поправки), таблицы «activity → клип» для героя, авантюристов и 20 NPC, реквизит NPC, якоря посадки, кроватей и молитвы, стенд замера кадров.
- Флаг `HERO_REMOTE_ANIMATION` со значением `legacy` по умолчанию сохраняет прежний вид до приёмки нового в живом клиенте.

Статус: спека. Утверждена Сергеем как направление 2026-11-29; реализация не начата.

## Impact
Новые капабилити `animation-library`, `character-animation`, `character-activity`. Затрагивает `hero_remote/campaign.py` (`snapshot`, `_npc_snapshot`, `_adventurer`), `hero_remote/shared_world.py` (`public_presence`), `hero_remote/game_server.py` (`view`), `hero_remote/static/play.js` (`start`), `godot/assets/hero_avatar.gd`, `godot/assets/meshy_hero.gd`, `godot/view.gd`, `godot/actor_performance.gd`. Не трогает скелет, модели тел, `godot/hero_fitting.gd`, `godot/equipment_fit.gd`, 2D-режим и формат сохранений. Снаряжение в руках и выравнивание щита и двуручного оружия остаются как поправки; наборы движений, боевые эффекты и звук — изменение `combat-presentation`; реквизит NPC приходит из конструктора вещей (`gear-constructor`). Порядок исполнения — первый в [README](../README.md).
