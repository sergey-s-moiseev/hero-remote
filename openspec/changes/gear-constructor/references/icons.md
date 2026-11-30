# Иконки вещей

Иконка вещи — рисованный портрет силуэта «основа × переделка» в стиле игры. Референс — рендер модели из библиотеки; рисунок делает ImageGen, который запускает Сергей; агент готовит референсы, задания и собирает атлас. Одна иконка на пару: ранг, происхождение и следы в картинке не участвуют (их показывают рамка, штамп и наклейка в карточке).

## 1. Конвейер

| Шаг | Кто | Что делает | Результат |
|---|---|---|---|
| 1. Рендеры | агент, `tools/build_gear_assets.py --renders` (Blender, фон, по одному процессу) | рендерит каждый силуэт в три четверти, ортографическая камера, свет как в `godot/hero_equipment.gd:13-42`, плоский фон `#f1e4d3`, 256×256; одежду — на нейтральном торсе-блоке | `.bench/gear-icons/renders/<id>.png` |
| 2. Листы референсов | агент, `node tools/build_gear_icons.mjs sheets` | складывает рендеры в листы 5×5 (по 25 иконок) в порядке `icons-prompts.json` | `.bench/gear-icons/sheets/sheet-01..03.png` |
| 3. Задания | агент | переносит готовые строки из [icons-prompts.md](icons-prompts.md) (все 75 иконок, четыре листа) в `references/icons-prompts.json`, добавляя имена референсов листа | `openspec/changes/gear-constructor/references/icons-prompts.json` |
| 4. Генерация | Сергей | запускает ImageGen (`use case: illustration-story`), референсы — эталон стиля и лист рендеров; сохраняет листы в `.bench/gear-icons/generated/sheet-01..03.png` | сгенерированные листы |
| 5. Сборка | агент, `node tools/build_gear_icons.mjs build` | режет лист на ячейки, убирает фон, выравнивает и собирает атлас с манифестом | `hero_remote/static/art/gear-icons.webp`, `gear-icons.json` |
| 6. Приёмка | агент, затем Сергей | автоматические проверки раздела 5, затем лист-контакт на просмотр | принятые иконки в атласе, отвергнутые — в списке на перегенерацию |

Шаги 1–2 идут по одному процессу Blender за раз (правило нагрузки плана). Шаг 4 не автоматизируется: у агента нет ImageGen.

## 2. Состав

75 иконок: 59 жёстких пар, 13 силуэтов одежды, 3 стартовые вещи (`rolling_pin`, `pot_lid`, `starter_outfit`). Ключ иконки — идентификатор силуэта `<base>_<conversion>`; у стартовых — их устаревшие идентификаторы. Боеприпасы остаются пиктограммой `bow`.

Атлас: WebP, ячейка 96×96, 8 колонок × 10 строк (768×960), ≤ 120 КБ. Манифест `gear-icons.json`:

```json
{"version": 1, "cell": 96, "columns": 8, "source": "sheet-01..03",
 "icons": {"door_guard": [0, 0], "seal_blunt": [1, 0]},
 "fallback": {"main_hand": "sword", "off_hand": "shield", "outfit": "armor", "accessory": "gem"}}
```

Запасная иконка — действующая пиктограмма слота из `sheet-icons.svg` (`gearIcons`, `hero_remote/static/play.js:442`): её показывает любая вещь, чьей иконки нет в манифесте или чей файл не загрузился.

## 3. Задание для ImageGen

Промпт собирается из постоянной шапки и списка 25 ячеек. Шапка (английский, как действующие задания в `openspec/changes/hero-remote-mvp/references/visual/catalog-portraits/README.md`):

~~~text
Use case: illustration-story. Make ONE SQUARE atlas of exactly 25 square game item icons,
5 columns and 5 rows, edge-to-edge, no gutters, borders, frames or text.
Image 1 is the painting style only: hand-painted satirical fantasy RPG icon, chunky
caricature 3D form, matte materials with visible brush marks, broad readable colour blocks,
crisp dark occlusion accents, warm ochre, chestnut brown and muted teal. Ignore its subject.
Image 2 is the exact cell-by-cell 3D reference: paint EACH reference object in the same cell,
keeping its silhouette, proportions, every large part and the one characteristic detail.
Show every object alone, centred, at the same three-quarter angle, lit from the upper left,
filling about three quarters of its cell, nothing cropped.
Treat each object with respect: ordinary household things and plain weapons presented like
serious equipment, no faces, no characters, no hands, no magic glow, no extra ornaments.
Uniform flat dark cool gray backdrop (#20242a) in every cell, one shade, no shadows on it.
No letters, numbers, logos, watermarks, interface graphics, empty cells or duplicates.
Output is the 5x5 item atlas alone.
~~~

Строка ячейки: `Row R, column C: <object> — <large form>; <characteristic detail>; <conversion parts>.` Описания агент берёт из контента: основа (`name`), крупная форма и деталь из таблицы `models-v1.md` раздел 2.1, детали переделки из раздела 2.2. Пример: `Row 1, column 1: door shield — narrow warehouse door plank with an iron handle and a latch on the front; leather grip straps on the back; brass origin seal on the plate.`

Референсы к листу: (1) эталон стиля — `openspec/changes/hero-remote-mvp/references/visual/starter-equipment/pot-lid-shield-v1.png` (предметный лист в нужной манере); (2) лист рендеров этого листа. Каждый готовый промпт сохраняется в `icons-prompts.json` вместе с именами референсов.

## 4. Сборка атласа

`tools/build_gear_icons.mjs` (Node, `ffmpeg` и `cwebp`, как `build_catalog_portraits.mjs`):

1. Режет лист на 25 ячеек по 1/5 стороны, снимает по 2 px с каждого края (как у портретов).
2. Убирает фон: заливка от краёв по цвету фона с допуском 18/255, край растушёван на 1,5 px.
3. Обрезает по прозрачности, вписывает в 80×80 внутри ячейки 96×96 с выравниванием по нижней центральной оси; масштаб общий на лист по медиане площади, чтобы вещи одного листа были соразмерны.
4. Кладёт ячейки в атлас по порядку `icons-prompts.json`, пишет манифест.
5. Пишет отчёт `gear-icons-report.json` (раздел 5) и контакт-лист `.bench/gear-icons/contact-<N>.png` — рендер и рисунок рядом.

## 5. Приёмка иконки

Автоматически (`build --check`, падает при нарушении):

| Проверка | Предел |
|---|---|
| доля непрозрачных пикселей в ячейке | 25–75 % |
| непрозрачные пиксели в кольце 4 px от края ячейки | нет |
| фон ячейки после вырезания | прозрачный (α < 8) |
| размер атласа | ≤ 120 КБ |
| ячейки в листе | ровно 25, каждая соответствует своей строке манифеста |

На взгляд (агент по контакт-листу, затем Сергей):

- узнаётся основа и читается характерная деталь: три признака из строки манифеста видны рядом с рендером на контакт-листе;
- видна деталь переделки (обмотка, ремень, древко, оковка), по ней вещь отличается от соседей по листу;
- матовая покраска, широкие пятна, без фотореализма и мелкой фактуры;
- свет сверху слева, как у рендера; палитра игры, без неоновых цветов;
- один предмет, без персонажей, рук, текста и рамок; ничего не обрезано.

Иконка, не прошедшая проверку, остаётся на запасной пиктограмме и попадает в список `rejected` манифеста. Перегенерация — отдельным листом на 25 ячеек из числа отвергнутых и ещё не сделанных.

## 6. Пилот

Первый прогон проверяет конвейер до полной серии: 15 иконок на одном листе 5×5; десять свободных ячеек в промпте просят оставить фоновыми, при сборке они игнорируются.

| № | Идентификатор | Что проверить |
|---|---|---|
| 1 | `door_guard` | щит «Запасной выход»: ручка и щеколда на лицевой стороне, неровный верх |
| 2 | `seal_blunt` | булава «Последняя печать»: крупное навершие-печать |
| 3 | `crutch_cast` | «Посох, который прописали»: костыль с оковкой и подвеской |
| 4 | `lantern_focus` | «Фонарь для тайных операций»: заслонка и петля |
| 5 | `bell_heavy` | «Парадный доспех для задних рядов»: колокол-кираса с наплечниками |
| 6 | `ladle_blunt` | половник: черпак и обруч |
| 7 | `apron_padded` | фартук на торсе: нагрудник и пояс |
| 8 | `baking_tray_guard` | противень-щит: борт и ремни сзади не видны |
| 9 | `anchor_two_handed` | якорь на древке |
| 10 | `net_focus` | сеть в ободе с петлёй |
| 11 | `crate_heavy` | ящик-кираса на торсе |
| 12 | `mug_trinket` | кружка на шнурке |
| 13–15 | `rolling_pin`, `pot_lid`, `starter_outfit` | стартовые вещи совпадают с нынешними моделями |

Пилот принимается Сергеем по контакт-листу. Если стиль или фон не совпали, правится только шапка промпта, лист перегенерируется. После приёмки пилота остальные 60 иконок идут тремя листами: 25, 25 и 10 (последний лист — 5×5 с пятнадцатью фоновыми ячейками).
