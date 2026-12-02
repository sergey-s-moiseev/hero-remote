# Designer models, v1

Content is [content-v1.md](content-v1.md) (source `content-v1.json`). Here: what models are made of, how the recipe is turned into a file, and how models are friends with the landing file and the fitting keys. Plan principle: basics mix + general alterations + 9 stamps, one set of common materials, the same library gives clothes, NPC props and projectiles. The client doesn't count: the server sent a visual dictionary - the client downloaded the file and framed the materials.

## 1. Conditions

- The Godot scene builds an object in `EquipmentVisual.build()` (`godot/equipment_visuals.gd:16`) and puts it in the hand, behind the back or on the chest in `HeroAvatar._update_generated()` (`godot/assets/hero_avatar.gd:288`, HEAD `ec8dcc5` numbers). Clothing is worn through `CatalogHero.wear()` and `_take_garments()` (`godot/assets/catalog_hero.gd:123`, `:144`): a skinny mesh is taken from the wardrobe file and attached to the character's skeleton.
- Grap: origin of the model — grip point, long axis — +Y, face — +Z (commented in `tools/hero_pair_preview/fit_gear_props.py:15`). The lengths of the current models — tables `LONG_ITEMS`, `SHIELDS`, `CARRIED` in the same; for new basics, length is given by `length` in content.
- Body: skeleton 15 bones`tools/prepare_avatar_rig.py:61` ), three physiques per profile. Clothing is built according to the `PROFILES`, `body_shape()` (`tools/hero_pair_preview/build.py:24`, `:99` and `section()` (`fit_wardrobe.py:30`). The character looks at +Z, +Y vertical`godot/assets/README.md`).

## 2. Library of details

One `tools/build_gear_assets.py` script (Blender, background) holds generators on the primitives `box`, `cylinder`, `ellipsoid`, `pivot` (`tools/build_avatar_assets.py:58-80`, `tools/build_world_characters.py:22`) like the rest of the project's assets. Meshy is not needed; the complex shape can be manually brought and put into `.bench/gear-sources/<base>.glb` - the script takes it, if the file is there, otherwise builds from primitives.

### 2.1 Basic Mesh (61 in recipes, 3 over-the-counter, 5 props)

Each base is a real-scale mesh, origin at the grip point, facing +Z. The game camera reads the large shape and one characteristic detail. The material and color are from the content.

| Group of foundations | Large form | Characteristic detail | Grap (share of length from the lower end) |
|---|---|---|---|
| `rolling_pin`, `pot_lid` | Starting things: former `godot/assets/gear/rolling_pin.glb`, `gear/pot_lid.glb` | — | unchanged |
| `ladle`, `spoon`, `frying_pan`, `baking_tray`, `grater`, `colander`, `kettle`, `mug` | dishware | scoop, board, holes, nose, whistle | 0,66 long, center short |
| `door`, `shutter`, `signboard` | frame-board | pen and latch, loops, brackets | 0,5 (center of plate) |
| `oar`, `scythe`, `rake`, `shovel`, `pitchfork`, `broom`, `mop`, `crutch` | pole | blade, teeth, bristles, crossbar, support | 0,34 |
| `anchor`, `wheel`, `millstone`, `bell`, `barrel_lid`, `trough`, `crate` | massive | spindle and paws, spokes, rim, ear, filling | 0,5 |
| `net`, `rope`, `fish`, `herring`, `cabbage`, `wet_towel`, `chamber_pot`, `boot` | soft-and-small | knots, scales, leaves, lace, pen | 0,2 |
| `key`, `ledger`, `seal`, `scroll`, `candle`, `horseshoe` | office-house | keybeard, root, surgut, wick | 0,3 |
| `pick`, `crowbar` | tool | peck, paw | 0,5 |
| `sword`, `dagger`, `axe`, `spear`, `great_axe`, `war_hammer`, `bow`, `crossbow`, `sling`, `staff`, `wand`, `shield`, `tome`, `medallion` | prairie | `LONG_ITEMS` table | tablewise |
| `lantern` | lamp | damper, window | 0,92 |
| `hammer`, `basket`, `herbs`, `kite_shield`, `tray` | prop | As in the current `gear/*.glb` | according to the tables `CARRIED`, `SHIELDS` |

`leather`, `mail`, `robe` – do not interfere: clothes are built from parts of the 4 section.

### 2.2 Details of alterations (mounting)

The part is a common mesh with the `fastener` material. The position is counted from the dimensions of the base (the script measures the bounding box and puts the part in a fraction of the length), so one detail fits all the basics of reworking. The grip point after assembly remains the grip point of the base.

| Remaking. | Details. | Accommodation |
|---|---|---|
| `slash` | `grip_wrap` (winding), `cross_guard` (guard), `pommel` | strap-coil, guard on the edge of grip and blade |
| `thrust` | `grip_wrap`, `pommel` | Like `slash`, no guard. |
| `blunt` | `handle` (handle if the base does not have it), `band` (hoop), `head_cap` (top) | hoop at the end of the handle, finished at the far end |
| `polearm`, `two_handed` | `shaft` (tree 1,3–1, 5 m), `binding` (two windings) | pole along long axis, base at far end; grip on 0,34 length of pole |
| `ranged` | `string` (tetete), `grip_wrap`; for `crossbow` - `stock`, `prods` | bowstring between the ends of the bow, winding in the middle |
| `cast` | `ferrule` (end cladding), `grip_wrap`, `charm` (suspension) | slingshot at the far end, suspension at the grip |
| `focus` | `frame` (rest-holder), `loop` (grab loop) | rim around the base, loop behind |
| `guard` | `grip_strap` (seat belt), `rim` (edge clap), `bracket` (spin) | belt on the back, edge slat, brace between belt and plate |
| `trinket` | `cord` (lace) or `pin` (pin) | slats on flats, pins on bulky |

### 2.3 Origin stamps and trace stickers

The stamp is a round medallion Ø 2,5 cm, thickness 4 mm, of fastener material, with the emblem of origin on the front. On the model it stands in the node `StampAnchor`. The emblem is quad 2×2 cm with a common atlas; the client builds the medallion and quad himself, there are no separate glb.

| Origins | emblem |
|---|---|
| `guild` | coat-mark |
| `port` | anchor |
| `smith` | hard-hammer |
| `hospital` | cross-crut |
| `archive` | scroll |
| `tavern` | wick-cup |
| `temple` | candle-cup |
| `quarry` | pickaxe |
| `forest` | spruce |

The trace sticker is quad 4×4 cm with a transparent picture of the satin, up to three pieces per thing, with a shift of 4 cm along the long axis from `ScarAnchor`. Rune of the rank 5 - quad 1,5×1,5 cm in `FastenerAnchor`.

| atlas | Cells. | Size |
|---|---|---|
| `godot/assets/gear/stamps.png` | 3×3 by 128 px, emblems in order of `origins` content | 384×384 |
| `godot/assets/gear/scars.png` | 5×4 by 64 px, traces in order of `scars` content | 320×256 |
| `godot/assets/gear/runes.png` | 4×1 by 32 px, runes of rank 5 | 128×32 |

The atlases draw the same script (`numpy`, as `paint_game_assets.py`): flat silhouettes of `#3b2a1c` color on a transparent background, without text.

### 2.4 Files

| What? | Way | Contents |
|---|---|---|
| prescription model, hard. | `godot/assets/gear/<base>_<conversion>.glb` | base, parts of the rework, nodes `StampAnchor`, `ScarAnchor`, `FastenerAnchor` |
| baseless | `godot/assets/gear/<base>.glb` | `staff`, `axe`, `sword`, `bow`, `tome`, `mug`, `lantern` and props `hammer`, `basket`, `herbs`, `kite_shield`, `tray` |
| shell | `godot/assets/gear/projectile_<base>.glb` | base without parts, origin in the center, 10 bases with the flag `projectile` |
| dress-room | `godot/assets/wardrobe/gear_<profile><suffix>.glb` | 13 silhouettes of clothing, one skinned bag per silhouette |
| material | `godot/assets/gear/materials/<material>.tres`, `textures/<material>.png` | 8 materials, textures 96×96 |
| satin | `godot/assets/gear/stamps.png`, `scars.png`, `runes.png` | section of 2.3 |
| ammunition | `godot/assets/gear/arrow.glb`, `bolt.glb`, `sling_stone.glb` | old, not changing. |

Body suffixes - as in `BODY_SUFFIX` (`catalog_hero.gd:5`): `""`, `-slim`, `-fuller`. File and silhouette names - only `[a-z_]`, as required by the regular expression of the keys `ITEM_KEY` (`hero_remote/equipment_fit.py:23`).

## 3. General materials (8)

Texture is one texture per material, neutral (shades of gray), in the client is multiplied by the color of the base. In glb, the materials are only colored, without maps: the client substitutes textures from `.tres` by the surface name.

| id | Texture | Roughness/metallicity | Where |
|---|---|---|---|
| `wood` | year-rings, broad strokes | 0,88 / 0 | poles, boards, dishes |
| `iron` | scratches, stains | 0,69 / 0,23 | base-and-stick |
| `brass` | polish, light shine | 0,69 / 0,23 | keys, seals, bells, fasteners 3–4 ranks |
| `cloth` | weaving | 0,88 / 0 | nets, towels, aprons |
| `leather` | grainy-skin | 0,88 / 0 | boots, jackets, ropes |
| `bone` | warm-wax | 0,88 / 0 | candle |
| `stone` | ceramic | 0,90 / 0 | millstones, nightpot |
| `paper` | fiber-sheet | 0,90 / 0 | books, scrolls |

The fortification (`fastener`) is the same `iron` (1–2) or `brass` (3–4 ranks); the rank of 2 and the rank of 4 is lighter on 8 %, the rank of 5 - `iron` with rune. There are no separate materials "steel", "silver" and "Runs".

## 4. Clothing: 8 removable parts

Clothing is skinned mesh tied to the bones of the body. In the 8 library, large parts are on top of a tunic; each is built on a `section()` from the build, so it sits on all three physiques without manual fitting.

| Detail | What is it? | Bones. |
|---|---|---|
| `bib` | breastplate | `spine` |
| `mantle` | back-cover | `spine` |
| `pauldrons` | shoulder-pad | `upper_arm.L`, `upper_arm.R` |
| `skirt` | hem | `hips`, `spine` |
| `belt` | belt | `hips` |
| `sleeves` | sleeve | `upper_arm`, `forearm` |
| `collar` | gateway | `spine` |
| `greaves` | leg-tibia | `thigh`, `shin` |

The silhouette of clothing (`style` in visual dictionary, the name of a mesh in the wardrobe) is a set of parts and a palette of the base. The script bakes each silhouette into one skinned mesh per physique.

| silhouette | Details. |
|---|---|
| `wet_towel_cloth` | `collar`, `mantle` |
| `robe_cloth` | `bib`, `skirt`, `sleeves`, `collar` |
| `net_cloth` | `mantle`, `belt` |
| `apron_padded` | `bib`, `belt`, `skirt` |
| `scroll_padded` | `bib`, `belt`, `pauldrons` |
| `leather_light` | `bib`, `sleeves`, `belt`, `collar` |
| `boot_light` | `greaves`, `belt` |
| `crate_heavy` | `bib`, `mantle`, `belt` |
| `ledger_heavy` | `bib`, `mantle`, `belt` |
| `signboard_heavy` | `bib`, `belt`, `pauldrons` |
| `mail_heavy` | `bib`, `mantle`, `sleeves`, `skirt`, `collar` |
| `shutter_heavy` | `bib`, `mantle`, `pauldrons` |
| `bell_heavy` | `bib`, `pauldrons`, `collar` |

The shape of the part comes from the base: the `bib` box is a board with sticking slats, the `bib` ledger is a root and pages, the `mantle` shutter is two flaps, and the starting garment (`starter_outfit`) is the same as the tunic.

## 5. Recipe → file

1. The `base.conversion.origin.tier` ID is disassembled; the model identifies the pair `base.conversion` → the `<base>_<conversion>` file; clothing → the `<base>_<conversion>` mesh in the current profile and build wardrobe.
2. The main material and color are at the base; the rank defines the material of the fastener, hue and rune; the origin is the stamp emblem.
3. Clutch: `guard` and `focus` hold vertically (`grip: upright`), bow - `grip: bow`, crossbow - `upright`, the rest - `grip: shaft` (inclination by default, like current staffs and spears). Two-handedness (`two_handed`) and shooting (`ranged`) come in flags: two-handed receive alignment on the second hand, shields - on the torso.
4. The accessory is worn in one of three points: `neck` (`medallion`), `belt` (`rope`, `mug`, `key`), otherwise `chest` is the `wear` field at the base in the content.
5. Starting things do not change: `rolling_pin`, `pot_lid` - the former `godot/assets/gear/rolling_pin.glb`, `gear/pot_lid.glb`, `starter_outfit` - tunic.

## 6. Client

`EquipmentVisual.build()` reads the server's visual dictionary: `shape` (base) `asset` (silhouette) `level` (rank), `origin`, `grip`, `two_handed`, `ranged`, `guard`, `color`, `accent`, `scale`, `style`, `wear`, `stamp`.

- Hard object: `gear/<asset>.glb` is loaded; each surface is replaced by a common name (eight materials and `fastener`), with base color and rank hue. Then `StampAnchor` is placed a medallion with the emblem, `FastenerAnchor` - rune (5 rank), `ScarAnchor` - stickers tracks from `equipment_scars`.
- Clothing: `meshy.dress(style, palette)` → `catalog.wear(style)`; `_take_garments()` looks for a mix first in `wardrobe/<profile><suffix>.glb`, then in `wardrobe/gear_<profile><suffix>.glb`. Stamp and traces of clothing are attached to the bone of `spine` through `BoneAttachment3D` on a fixed indentation from the front wall (`section()` gives depth); the initial values are verified by the performer in a live client.
- Procedural builders `_weapon()`, `_offhand()`, `_armour()`, `_accessory()` (`equipment_visuals.gd:110-278` ) and form lists `SHIELDS`, `UPRIGHT_HAND_GEAR`, `TWO_HANDED_MELEE` (`:5`, `hero_avatar.gd:30-32` ) removed: the dictionary flags now define the shape of the subject. Spare appearance of the adventurers (`FIXED_HAND_GEAR`, `hero_avatar.gd:18` ) stays and loads the bases without alteration.
- The castings are a `projectile_<base>` model; the server decides which object the spell is cast, show [combat-presentation](../../combat-presentation/proposal.md).

## 7. Props and shells

- NPC: `hammer` (smith) `lantern` (Shipwoman, quarry master, pier master), `tome` (Healer, port caretaker, trainer), `basket`, `herbs` (Pedestrians) - listed in `TOWN_LOOKS`, `STREET_LOOKS` (`hero_remote/actor_appearance.py:25-59`). The script reassembles them from the same library under the same names.; `lantern` and `tome` - bases without alterations, `actor_appearance.py` it doesn't change.
- Tables: `mug` and `tray` tray replace the treatment mug and tray in `HeroAvatar._make_mug()`, `prepare_table_service()`, `carry_tray()` (`hero_avatar.gd:443`, `:424`, HEAD).
- Projectiles (10): `ladle`, `kettle`, `broom`, `trough`, `boot`, `mop`, `wet_towel`, `chamber_pot`, `herring`, `cabbage`.

## 8. Budgets

Customizable; checks `verify_gear.gd` (10 section) and measures on the control scene.

| What? | Limit. |
|---|---|
| sum of file sizes in `godot/assets/gear/` | ≤ 7,4 MB (current 37 GLB - about 7,39 MB) |
| hard model, projectile, props | ≤ 40 KB and ≤ 900 triangles each |
| silhouette | ≤ 1200 triangles per physique, ≤ 4 surfaces |
| `gear_*.glb` wardrobe file | ≤ 350 KB each |
| hard-model | ≤ 3 (base, fastener, third - only for onions and crossbows) |
| textures and atlases | 8 × 96×96 and 3 atlas, total ≤ 80 KB |
| screen-time | no more than +1,5 ms (total plan acceptance) |

## 9. Landing and fitting keys

- The key is `gender/slot/shape[/model][/stowed]` ([equipment-fit](../../equipment-fit/specs/equipment-fit/spec.md)): `shape` is the base, `model` is the silhouette of `<base>_<conversion>`. The dot-key recipe ID doesn't get into the key. The record without `model` rules all the reworkings of the base, with `model`, one pair.
- The basic transformation of every thing is transforming its glb (origin in grip); landing records are superimposed over it, as in today's `_update_generated()` (`EquipmentFit.settle`, `godot/equipment_fit.gd:34`). Stamp, rune and traces — daughter nodes of the model and follow the edits.
- Clothing: The `gender/build/outfit/<silhouette>` key acts on the entire silhouette (shift, turn and scale around the center of the product).
- Catalogue fitting (`equipment_fit.catalog()`, `hero_remote/equipment_fit.py:113`) is grouped by bases: group - base, positions - pairs of this base in the first rank with the origin of `smith` (he has a stamp), each position - `id`, `level`, `name`, `visual`.
- The `hero_remote/equipment_fit.json` file for release contains only records found on the reception in a live client; empty `entries` means "base landing is correct."

## 10. Assembly and inspection

```sh
blender --background --python-exit-code 3 --python tools/build_gear_assets.py
godot --headless --path godot --editor --import --quit
godot --headless --path godot --script "$PWD/tools/hero_pair_preview/verify_gear.gd"
```

`verify_gear.gd` (simulated) `verify_equipment.gd` reads `hero_remote/gear_content.json` and falls if: the pair does not have a file or anchor nodes; model length differs from `length` content more than 5 %; The silhouette of clothing is absent on at least one of the six bodies.; The stamp and the three tracks don't fit in.; in postures of rest, step, attack and defense, the grip moves away from the nest of the palm more than on 2 mm; sectional 8 3D is accepted only in a live Godot client: frames from the game camera and from the fitting room are attached to the task.
