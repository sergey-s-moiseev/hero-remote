# Черновые ассеты героев

Основные модели построены в Blender. Скрипты генерации лежат в `tools/`. Модели противников и сундуков из Blender подключает `godot/encounter_model.gd`. Обстановку гильдии и подземелья создаёт `godot/place_details.gd`. Фоновая музыка из Suno находится в `hero_remote/static/music/` и подключается веб-клиентом.

| Ассет | Посадка и назначение |
|---|---|
| `avatar_male.glb`, `avatar_female.glb` | Два базовых профиля без одежды и реквизита. Различаются плечами, бёдрами, линией груди, лицом и причёской. |
| `outfit_male.glb`, `outfit_female.glb` | Рубаха, штаны, пояс и ботинки с раздельной посадкой. Узлы экипировки двигаются вместе с телом и имеют те же имена. |
| `rolling_pin.glb`, `pot_lid.glb` | Общие для обоих профилей предметы правой и левой руки соответственно. |
| `clerk.glb`, `innkeeper.glb`, `caretaker.glb`, `guard.glb` | Городские NPC с индивидуальной одеждой и реквизитом. |
| `encounters/*.glb` | 45 типов противников и учебных целей, сундук с добычей, кошка, собака и курица. Модели и встроенные текстуры генерируются в Blender. Кабан, крыса и летучая мышь также появляются как приручённые спутники. |
| `guild_registrar.glb`, `guild_instructor.glb`, `guild_ranker.glb` | Сотрудники гильдии. |
| `environment/guild-hall*.glb`, `guild_*.glb` | Каменный корпус гильдии, съёмная шиферная крыша и модели помещений. |
| `interiors/*.glb` | Внутренние сцены деревни, мебель и доска гильдии, реквизит и модули подземелий. Кузня включает горн, наковальню и мехи. Текстуры дерева, камня, ткани и металла запечены в GLB. |
| `tavern/*.glb` | Модели Meshy для фасада и общего зала. Каменный очаг и длинная стойка с медной отделкой собраны в Blender. |
| `village/*.glb` | Фасады Meshy. Каменный колодец на площади, деревья, лавка, бочки, навес и тележка собраны в Blender. Мощение с грунтовой кромкой создаёт `town.gd`, следуя границам зданий. |
| `market/*.glb` | Пять торговых лавок с разным товаром, аукционный помост, причальный кран и рама для сетей. Дерево, ткань и товары используют текстуры, встроенные при экспорте Blender. |
| `villager_*.glb` | Нейтральные прохожие стартового города. |
| `environment/` | Дороги, мосты, растительность, заставы и модули погреба. Текстуры грунта, камня и водной ряби запекаются в Blender. |
| `tavern_loop.wav` | Синтезированная петля из ранней сборки, 6,4 с. |
| `hit.wav`, `heal.wav`, `lightning.wav` | Оригинальные короткие эффекты. |

Обе модели имеют общие узлы `Torso`, `ArmR`, `ArmL`, `LegR` и `LegL`. Нейтральная поза имеет опущенные руки. Высота над землёй около 1,82 м. В Godot персонаж направлен по +Z, вертикаль +Y. `hero_avatar.gd` синхронизирует повороты отдельных частей тела и одежды и привязывает реквизит к рукам в локальных координатах.

У головы отдельные группы `HeadShape`, `FaceFeatures` и `HairStyle`. Godot применяет шесть вариантов формы по идентификаторам внешности из сохранения. Нулевые варианты соответствуют исходным профилям.

Черновой контракт использует шарнирное движение жёстких мешей. Весовой скелет, сетки маскировки, примерка вариантов экипировки и проход реального производства Meshy → Blender → Mixamo остаются отдельными задачами.

```sh
blender --background --python-exit-code 2 --python tools/build_avatar_assets.py
blender --background --python-exit-code 2 --python tools/build_world_characters.py
blender --background --python-exit-code 2 --python tools/build_guild_assets.py
blender --background --python-exit-code 2 --python tools/build_guild_staff.py
blender --background --python-exit-code 2 --python tools/build_town_interiors.py
blender --background --python-exit-code 2 --python tools/build_street_life.py
blender --background --python-exit-code 2 --python tools/build_encounter_assets.py
blender --background --python-exit-code 2 --python tools/build_monster_roster.py
blender --background --python-exit-code 2 --python tools/build_interior_assets.py
python3 tools/build_audio_assets.py
godot --headless --path godot --editor --import --quit
```

У двуногих противников отдельные шарниры бёдер, коленей и стоп. Godot берёт повороты из `meshy_walk.json` (Mixamo Walking, In Place) для шага во время выпада. Замах, отдача, походка зверей, взмахи крыльев и крышки сундука и мимика управляются игровыми событиями. Генератор GLB работает с Blender. Исходный FBX нужен только при повторном запекании клипа.

```sh
blender --background --python-exit-code 2 --python tools/bake_mixamo_walk.py -- /path/to/Walking.fbx
```

Команда повторяет экспорт моделей таверны из локальных исходников в `.bench/meshy-tavern`.

```sh
blender --background --python-exit-code 3 --python tools/build_tavern_assets.py
```

Лестница и меблировка второго этажа таверны экспортируются из исходника интерьеров Blender. Проём в настиле и ступени согласованы с `TAVERN_LAYOUT`.

```sh
blender --background --python-exit-code 3 --python tools/build_interior_assets.py -- tavern_stairs tavern_upper
```

Перегородки, балки, фигурные планки и дощатые потолки собираются из текстурированных моделей Blender. Набор также содержит буфет таверны, три вида кладки подземелий и объёмный реквизит архива.

```sh
blender --background --python-exit-code 3 --python tools/build_structural_interiors.py
```

Фасады и декорации деревни собираются двумя командами. Первый скрипт читает исходные GLB из `.bench/meshy-village`. Второй создаёт мелкие объекты и очаг с запечёнными текстурами.

```sh
blender --background --python-exit-code 3 --python tools/build_village_assets.py
blender --background --python-exit-code 3 --python tools/build_village_props.py
blender --background --python-exit-code 3 --python tools/build_environment_assets.py
blender --background --python-exit-code 3 --python tools/build_guild_facade.py
```

На macOS фоновые команды Blender 5.1.2 для этого проекта проверены в обычном сеансе с доступом к Metal. Если ограниченный процесс завершается в `supports_barycentric_whitelist`, запустить экспорт из обычного Terminal либо дать конкретной фоновой команде доступ вне песочницы. [Отчёт Blender о сбое Metal](https://projects.blender.org/blender/blender/issues/163272)

## Шаблон для будущей генерации тела в Meshy

```text
Original adult stylized fantasy adventurer base body, {male | female} fit profile.
Compact caricature proportions around four heads tall, strong readable silhouette,
large nose, restrained neutral expression. Matte warm colors and simple broad forms.
Neutral A-pose with clear limb separation, level feet and straight wrists.
Single full body centered and visible from head to feet. Simplified mannequin anatomy
with a smooth pelvis and chest, no detailed intimate anatomy.
No clothing, footwear, armor, headwear, jewelry, backpack, weapons or props.
```

После генерации в Blender следует проверить симметрию, масштаб, нейтральную позу и чистую геометрию. Скалка, крышка, рубаха, штаны и ботинки собираются отдельно с проверкой посадки каждого профиля.

## Сцена для подготовки весового скелета

`prepare_avatar_rig.py` создаёт отдельную сцену Blender для каждого профиля. В ней есть один арматурный объект `HeroRig`, раздельные коллекции тела, костюма и предметов, а также точки крепления `MainHandSocket` и `OffHandSocket`. У черновых мешей веса заданы по отдельным жёстким деталям. Скрипт проверяет сумму весов каждой вершины, имена костей и движение обеих точек крепления при повороте рук.

```sh
blender --background --python-exit-code 2 --python tools/prepare_avatar_rig.py -- \
  --profile female --output /tmp/hero-female.blend

blender --background --python-exit-code 2 --python tools/prepare_avatar_rig.py -- \
  --profile male --source /tmp/meshy-body.glb --facing=-Y --output /tmp/hero-male.blend
```

1. Выбрать направление лица в координатах Blender после импорта GLB. Скрипт приводит внешнюю модель к высоте 1,82 м, ставит стопы на Z=0 и разворачивает лицо в сторону −Y.
2. В коллекции `IncomingBody` проверить контуры и расположение суставов. Подогнать кости к фактической позе и сохранить их имена. Назначить веса новому телу и сгладить переходы в плечах, локтях, бёдрах и коленях. Внешнему мешу веса назначаются вручную после проверки сетки.
3. Подогнать одежду по выбранному профилю и перенести веса с тела. Удалить видимые пересечения и проверить заднюю сторону, хват, стопы и посадку пояса. Скалку и крышку разместить в соответствующих точках крепления.
4. Примерить нейтральную позу, ходьбу, удар, блок, побег, зелье и поражение на каждом теле. В импортированном движении Mixamo сопоставить кости с утверждённым скелетом и проверить амплитуду плеч, локтей и длину шага. Прогнать браузерный импорт GLB для подтверждения фазы анимации и креплений.

Проверено на исходных Blender-мешах обоих профилей. Ветка импорта и нормализации проверена на локальном GLB. Рабочие GLB и сцена Godot остаются отдельной сборкой.

Заголовки браузерного интерфейса и вывески в сцене Godot используют [PT Serif Bold от ParaType](https://github.com/google/fonts/tree/main/ofl/ptserif). Godot импортирует копию из `sign-serif-bold.ttf`. Лицензия SIL OFL хранится в [OFL-PTSerif.txt](../../hero_remote/static/fonts/OFL-PTSerif.txt).

## Пилот редактора персонажа

`avatar_meshy.glb` использует цельную сетку Meshy по фронтальному мужскому референсу. В Blender подготовлены материалы стартовой одежды, веса, варианты пропорций и лица, отдельные меши причёсок и три текстуры мимики. Godot использует эту модель как запасной вариант, если каталог отсутствует. Рендеры телосложения создаются из Blender-сцены. Для лица и волос используются [рисованные портреты](../../openspec/changes/hero-remote-mvp/references/visual/creator-portraits.md).

`avatar_meshy_female.glb` собран из отдельной текстурированной сетки Meshy по [новому референсу](../../openspec/changes/hero-remote-mvp/references/visual/base-bodies/heroine-meshy-input.webp). Blender сглаживает швы исходной сетки и готовит игровые суставы, веса, варианты лица, пропорций и причёсок. Godot меняет тон кожи, цвет волос и палитру экипировки. Те же риги используются для горожан и спутников с ролевыми наборами одежды и реквизита.

```sh
blender --background --python-exit-code 3 --python tools/build_meshy_hero.py -- \
  openspec/changes/hero-remote-mvp/references/visual/base-bodies/male-meshy-source-v1.glb --cards

blender --background --python-exit-code 3 --python tools/build_heroine.py -- \
  openspec/changes/hero-remote-mvp/references/visual/base-bodies/female-meshy-source-v2.glb --cards
```

Для ног при ходьбе используется клип Walking из Mixamo, скачанный в режиме In Place и Without Skin. `tools/bake_mixamo_walk.py` запекает повороты для игрового рига. Остальные позы передаются из игры на весовой скелет.

Игровые тела редактора по умолчанию используют библиотеку Mixamo с переходами между ходьбой, бытом и боем. Для сравнения в веб-клиенте доступен `?animation=legacy`. Скрипт `tools/hero_pair_preview/build.py` запекает мимику в четыре морфа лица. В Godot моргание и открытие рта также меняют нарисованные глаза и губы, а редактор показывает мимику крупным планом.

Круг, ограждение, скамьи, столик, ворота и флаги Сыпучего круга экспортируются из Blender с запечёнными текстурами.

```sh
blender --background --python-exit-code 3 --python tools/build_arena_assets.py
```

Торговые лавки и помост подключает `landmark_ensemble.gd`. Ткань навесов колышется от ветра. Модели экспортируются в мировых размерах. Колодец сохраняет отдельную поверхность воды Godot.

Модели в `surface_props/` оформляют дороги, фасады, двор гильдии, дозорные стоянки и сезонные праздники. Материалы дерева, камня, металла и ткани запекаются в GLB. Сезонные флаги и тенты используют тот же шейдер ветра, что торговые лавки. Источники модели манекена хранятся в `build_encounter_assets.py`.

```sh
blender --background --python-exit-code 2 --python tools/build_surface_props.py
blender --background --python-exit-code 2 --python tools/build_encounter_assets.py -- training
```

```sh
blender --background --python-exit-code 3 --python tools/build_market_port_assets.py
```

Свободные края флагов, навесов, палаток и плащей деформируются в шейдере. Погодный ветер берётся из тех же данных, что и ветер для растительности. Гроза усиливает амплитуду и добавляет мелкую рябь. Сетка палаток, навеса заставы и крыши сигнальной башни экспортируется командой:

```sh
blender --background --python-exit-code 3 --python tools/build_environment_assets.py -- camp-tent watch-post signal-tower
```


## Каталог и одежда

`./tools/export_web.sh` подготавливает каталог из исходных игровых скульптов, если готовой сборки ещё нет. Герой, гильдейские наёмники и горожане используют каталог в основной сцене. У противников отдельные модели и шарниры в `encounters/`.

В `wardrobe/` лежат шесть GLB по профилю и телосложению. Blender строит отдельные модели для десяти типов одежды из каталога и пяти нарядов горожан и гильдейцев, запекает фактуры и назначает веса костей. Латы имеют нагрудные и спинные пластины, подвижные наплечники и заклёпки. У кольчуги и бригантины собственные рельеф и рисунок. Godot меняет цвета ткани и отделки, сохраняя запечённый металл. Штаны и сапоги подогнаны из исходников стартовой экипировки.

```sh
blender --background --python-exit-code 3 --python tools/hero_pair_preview/build_game_wardrobe.py -- \
  .bench/meshy-starter-equipment godot/assets/wardrobe
```


## Текстурированная экипировка

У ручных предметов в `gear/` начало координат находится в точке хвата. Пять щитов, три скалки, меч, кинжал и топор строятся из исходной геометрии Blender. Карты цвета с потёртой краской, древесными волокнами, царапинами и патиной хранятся внутри GLB. Лицевая сторона щита смотрит в сторону `+Z` в Godot. Godot использует эти модели на герое, в интерактивной карточке и при рендере миниатюр.

```sh
blender --background --python-exit-code 3 --python tools/build_field_equipment.py
```

Для остальных исходных моделей Blender сохраняет существующие развёртку и карты нормалей. Стрела, болт и камень для пращи моделируются и текстурируются в том же проходе.

```sh
blender --background --python-exit-code 3 --python tools/hero_pair_preview/fit_gear_props.py -- \
  godot/assets/gear .bench/meshy-gear .bench/meshy-starter-equipment
```

При полной пересборке набора запускают `build_field_equipment.py` после импорта исходных пропсов.

У корыта три модели. У кулона уменьшенная выдолбленная чаша на шнуре, у щита и двуручной переделки свои рукояти. Во все три GLB запечены фактуры дерева и металлических накладок.

```sh
blender --background --python-exit-code 3 --python tools/build_trough_gear.py
```

Панели, инструменты, посуда и мелочи используют 37 отдельных моделей семейств с запечёнными фактурами. Переделки одного семейства могут использовать общий силуэт с цветами, клеймом и следами своего рецепта.

```sh
blender --background --python-exit-code 3 --python tools/build_market_gear.py
python tools/render_equipment_thumbnails.py
```

Все 27 пар головных уборов имеют отдельные GLB из Blender. В карты цвета встроены потёртости металла, переплетение ткани и полосы гончарной формы. Шлем крепится к кости `head` и садится по линии бровей мужского или женского тела. Накидки крепятся к спине и драпируются от плеч. Материалы сохраняют цвет отделки из каталога. Заготовки общих силуэтов используются как запасные модели.

```sh
blender --background --python-exit-code 3 --python tools/build_wearable_gear.py
```

Рабочие инструменты, посуда и реквизит NPC в `assets/work/` используют размеры существующих хватов и напольных точек. Там же лежат модели монеты, бросаемого камня и постамента редактора. Текстуры дерева, ткани, металла и бумаги хранятся внутри GLB.

```sh
blender --background --python-exit-code 3 --python tools/build_work_props.py
```
