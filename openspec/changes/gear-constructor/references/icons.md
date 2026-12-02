# Icons of things

The icon of the thing is a painted portrait of a base × rework silhouette in the style of the game. The reference is a render of a model from the library; the drawing is made by ImageGen, which Sergey launches; the agent prepares references, tasks and collects an atlas. One icon for a couple: rank, origin and traces in the picture are not involved (they are shown by the frame, stamp and sticker in the card).

## 1. conveyor

| Step. | Whoa | What's he doing? | The result |
|---|---|---|---|
| 1. renderers | Agent, `tools/build_gear_assets.py --renders` (Blender, background, one process by one) | renders each silhouette in three quarters, orthographic camera, light as in `godot/hero_equipment.gd:13-42`, flat background `#f1e4d3`, 256×256; clothes - on a neutral torso block | `.bench/gear-icons/renders/<id>.png` |
| 2. Reference sheets | Agent, `node tools/build_gear_icons.mjs sheets` | folds renders into 5×5 sheets (according to 25 icons) in the order of `icons-prompts.json` | `.bench/gear-icons/sheets/sheet-01..03.png` |
| 3. Tasks. | agent | Transfers the finished lines from [icons-prompts.md](icons-prompts.md) (all 75 icons, four sheets) to `references/icons-prompts.json`, adding the names of the reference sheets | `openspec/changes/gear-constructor/references/icons-prompts.json` |
| 4. Generation | Sergey | Launches ImageGen (`use case: illustration-story`), references - style standard and render sheet; saves sheets in `.bench/gear-icons/generated/sheet-01..03.png` | sheet-generated |
| 5. Assembly | Agent, `node tools/build_gear_icons.mjs build` | Cuts the sheet into cells, removes the background, aligns and collects the atlas with the manifest | `hero_remote/static/art/gear-icons.webp`, `gear-icons.json` |
| 6. Acceptance | Agent, then Sergey. | Automatic checks of the 5 partition, then a contact sheet for viewing | Accepted icons in the atlas, rejected in the list for regeneration |

1–2 steps go one Blender process at a time (plan load rule). 4 step is not automated: the agent does not have ImageGen.

## 2. Composition

75 icons: 59 hard pairs, 13 silhouettes of clothing, 3 starter things (`rolling_pin`, `pot_lid`, `starter_outfit`). The icon key is the silhouette ID `<base>_<conversion>`; the starter ones have their outdated identifiers. Ammunition remains the icon `bow`.

Atlas: WebP, 96×96 cell, 8 columns × 10 rows (768×960), ≤ 120 KB. Manifesto `gear-icons.json`:

```json
{"version": 1, "cell": 96, "columns": 8, "source": "sheet-01..03",
 "icons": {"door_guard": [0, 0], "seal_blunt": [1, 0]},
 "fallback": {"main_hand": "sword", "off_hand": "shield", "outfit": "armor", "accessory": "gem"}}
```

A spare icon is a valid icon of a slot from `sheet-icons.svg` (`gearIcons`, `hero_remote/static/play.js:442`): it is displayed by any thing whose icon is not in the manifest or whose file is not loaded.

## 3. Task for ImageGen

Prompt is assembled from a permanent cap and list 25 cells. Cap (English, as an active task in the `openspec/changes/hero-remote-mvp/references/visual/catalog-portraits/README.md`):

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

Cell line: `Row R, column C: <object> — <large form>; <characteristic detail>; <conversion parts>.` Descriptions Agent takes from the content: the base (`name`), large form and detail from the table `models-v1.md` section 2.1, details of the reworking from the section 2.2. Example: `Row 1, column 1: door shield — narrow warehouse door plank with an iron handle and a latch on the front; leather grip straps on the back; brass origin seal on the plate.`

References to the sheet: (1) style standard - `openspec/changes/hero-remote-mvp/references/visual/starter-equipment/pot-lid-shield-v1.png` (subject sheet in the desired manner); (2) sheet renders of this sheet. Each finished prompt is stored in `icons-prompts.json` along with the reference names.

## 4. Atlas assembly

`tools/build_gear_icons.mjs` (Node, `ffmpeg` and `cwebp`, as `build_catalog_portraits.mjs`):

1. Cut the sheet on the 25 cells on the 1/5 side, shoots on the 2 px from each edge (as in portraits).
2. Removes background: pouring from the edges by background color with a tolerance of 18/255, the edge is excavated on 1,5 px.
3. It trims in transparency, fits into 80×80 inside the 96×96 cell with alignment along the lower central axis; scale common to the sheet over the median area so that the things of one sheet are proportional.
4. Puts the cells in the atlas in order `icons-prompts.json`, writes the manifesto.
5. Writes a report `gear-icons-report.json` (section 5) and contact list `.bench/gear-icons/contact-<N>.png` - render and drawing next.

## 5. Acceptance of the icon

Automatically (`build --check`, falls in violation):

| Verification | Limit. |
|---|---|
| the proportion of opaque pixels in a cell | 25–75 % |
| opaque pixels in the ring 4 px from the edge of the cell | no |
| cell-base | transparent (α < 8) |
| satin | ≤ 120 KB |
| leaf-cell | exactly 25, each corresponding to its own line of manifesto |

In view (agent on the contact list, then Sergey):

- the basis is recognized and a characteristic detail is read: three signs from the manifest line are visible next to the render on the contact list;
- visible detail of the alteration (winding, belt, pole, tinder), it is different from the neighbors on the sheet;
- matte painting, wide spots, without photorealism and fine texture;
- light from the top left, as in the render; palette of the game, without neon colors;
- One object, without characters, hands, text, and frames; nothing is cut.

The icon that has not been tested remains on the backup icon and is listed as `rejected` manifesto, and regeneration is a separate page on 25 of the rejected and not yet made cells.

## 6. Pilot.

The first run checks the conveyor to the full series: 15 icons on one sheet 5×5; ten free cells in the prompt are asked to leave the background, when assembled they are ignored.

| № | Identifier | What to check. |
|---|---|---|
| 1 | `door_guard` | shield "Spare exit": pen and chip on the front side, uneven top |
| 2 | `seal_blunt` | The last seal: a large finishing-print |
| 3 | `crutch_cast` | “The staff that was prescribed”: a crutch with a shading and suspension |
| 4 | `lantern_focus` | “Lightlight for covert operations”: a flap and a loop |
| 5 | `bell_heavy` | “Parade armor for the back rows”: a bell-kirass with shoulder pads |
| 6 | `ladle_blunt` | ladle-dresser |
| 7 | `apron_padded` | torso apron: breastplate and belt |
| 8 | `baking_tray_guard` | Shield: side and belts are not visible from behind |
| 9 | `anchor_two_handed` | pole-anchor |
| 10 | `net_focus` | loop-net |
| 11 | `crate_heavy` | kyrass-box |
| 12 | `mug_trinket` | lace-cup |
| 13–15 | `rolling_pin`, `pot_lid`, `starter_outfit` | The starting points are similar to the current models. |

The pilot is accepted by Sergey on the contact list. If the style or background does not match, only the prompt cap is corrected, the sheet is regenerated. After the pilot is received, the remaining 60 icons go in three sheets: 25, 25 and 10 (the last sheet is 5×5 with fifteen background cells).
