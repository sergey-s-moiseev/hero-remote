# Черновые ассеты героев

Основные модели построены в Blender. Скрипты генерации лежат в `tools/`. Модели новых противников и сундуков собирает `godot/encounter_model.gd`, а обстановку гильдии и подземелья создаёт `godot/place_details.gd`. Фоновая музыка из Suno находится в `hero_remote/static/music/` и подключается веб-клиентом.

| Ассет | Посадка и назначение |
|---|---|
| `avatar_male.glb`, `avatar_female.glb` | Два базовых профиля без одежды и реквизита. Различаются плечами, бёдрами, линией груди, лицом и причёской. |
| `outfit_male.glb`, `outfit_female.glb` | Рубаха, штаны, пояс и ботинки с раздельной посадкой. Узлы экипировки двигаются вместе с телом и имеют те же имена. |
| `rolling_pin.glb`, `pot_lid.glb` | Общие для обоих профилей предметы правой и левой руки соответственно. |
| `clerk.glb`, `innkeeper.glb`, `caretaker.glb`, `guard.glb` | Городские NPC с индивидуальной одеждой и реквизитом. |
| `training.glb`, `forest.glb`, `dungeon.glb`, `boss.glb` | Учебное чучело, лесной слизень, скелет-вахтёр и начальник смены. |
| `guild_registrar.glb`, `guild_instructor.glb`, `guild_ranker.glb` | Сотрудники гильдии. |
| `guild_shell.glb`, `guild_roof.glb`, `guild_*.glb` | Круглая гильдия со съёмной крышей и моделями помещений. |
| `interior_*.glb` | Мебель и реквизит таверны, ратуши, храма и четырёх домов. |
| `villager_*.glb`, `cat.glb`, `dog.glb`, `chicken.glb` | Нейтральные прохожие и животные стартового города. |
| `terrain_*.glb` | Горы, кусты, ветки и каменные идолы. |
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
python3 tools/build_audio_assets.py
godot --headless --path godot --editor --import --quit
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


## Каталог и одежда

`./tools/export_web.sh` подготавливает каталог из исходных игровых скульптов, если готовой сборки ещё нет. Герой, гильдейские наёмники, горожане и гуманоидные противники используют каталог в основной сцене. Скелет и голем используют свою анатомию и детали из того же гардероба.

В `wardrobe/` лежат шесть GLB по профилю и телосложению. В каждом есть рабочий жилет, стёганка следопыта, жилет учёного, жилет лекаря, бригантина и кираса. Исходные сетки и текстуры созданы через Meshy. Blender подгоняет верхнюю одежду к базовому комплекту и назначает веса костей. Подгонку можно повторить из исходных GLB:

```sh
blender --background --python-exit-code 3 --python tools/hero_pair_preview/fit_wardrobe.py --   .bench/meshy-outfits godot/assets/wardrobe
```


## Текстурированная экипировка

Модели в `gear/` имеют начало координат в точке хвата и сохраняют карты цвета, нормалей и материала Meshy. Godot крепит предметы к костям кистей. Тот же игровой риг показывает снаряжение в интерактивной карточке героя. Штаны и пара сапог подогнаны к каждому телосложению и используют скелет героя.

```sh
blender --background --python-exit-code 3 --python tools/hero_pair_preview/fit_gear_props.py --   godot/assets/gear .bench/meshy-gear .bench/meshy-starter-equipment

blender --background --python-exit-code 3 --python tools/hero_pair_preview/fit_wardrobe.py --   .bench/meshy-outfits godot/assets/wardrobe --starter .bench/meshy-starter-equipment --extra .bench/meshy-gear
```
