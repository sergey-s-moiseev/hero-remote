# First Pass Plan: No Generations and Modeling

Sergey's solution, 2026-11-30, is to implement the whole plan, but not yet ImageGen, Meshy, and hand-modeling. Everything new, which doesn't have models and textures, is made from primitives and standard textures and effects. Specks remain targeted, and this document tells you what to temporarily replace each asset and how to work.

The first pass covers the 21 change from the [transmission plan](README.md#4-changes-and-execution). `equipment-fit` is already in code and translated to the new directory as part of `gear-constructor`. `hero-remote-mvp` sets the basic requirements. Drafts `guild-contract-board` and `character-learning` are outside this queue.

## 1. Principles

- **Primitives instead of models.** Box, cylinder, sphere, torus, quad. So the customer is already building a weapon.`godot/equipment_visuals.gd` ), interior walls (`godot/town.gd` ) and signs (`godot/sign_visuals.gd`).
- **Asset Slot.** Each new visual object has a slot ID. Now the slot fills a primitive, later a model or texture, without editing logic. The primitive repeats the dimensions, grip point and proportions of the future asset from the speck, so replacing it won't shift the landing.
- **Standard Textures and Materials.** Existing `paving-grain.png`, `meadow.png`, `water-grain.png`; `StandardMaterial3D` flat colors; water shader and shaders of sky and rain; existing models of surroundings and furniture.
- **Procedural textures permitted.** Eight materials of the designer, wear mask, atlases of stamps, traces, runes, icons of states and effects are drawn with numpy scripts - this is calculation, not generation.
- **Animations allowed.** 166 mixamo's videos have already been downloaded `.bench/mixamo-library/`; The transfer to the skeleton makes a script.
- **Sound.** Current ones 20 effects and procedural generation in `tools/build_audio_assets.py`.

### Start-up check

- `e771172`: `.venv/bin/python -m unittest discover -s tests` - 392 test code revision, 5 is omitted without a separate PostgreSQL database, no drops.
- Locally, there's Godot 4.6.3 and web templates. All 166 FBX from the manifesto are present and match in size; the main clipset sources and additional combat sources are in place. On the other machine, the sources are taken from the [Manifesto](animation-library/references/clip-manifest.tsv), the local cache is not included in git.
- Before the scene changes, remove the original web-assembly and record control frames and measurements, and until the catalog and auction changes, keep comparable run-throughs of the economy using the 6 stage protocol.

## 2. What is delayed until the next passages

| What? | How many? | Where are the assignments? |
|---|---|---|
| Drawn surface textures | 12 according to the source table | [surface design](surfaces-and-biomes/design.md), [Texture Brief](surfaces-and-biomes/references/imagegen-textures.md) |
| Types of "how it should be" | 24 | Ibid. and [landmarks-rework/references/imagegen-landmarks.md](landmarks-rework/references/imagegen-landmarks.md) |
| ImageGen icons of things | 75 | [gear-constructor/references/icons-prompts.md](gear-constructor/references/icons-prompts.md) |
| Model sheets for Meshy | 20 | [landmarks-rework/references/imagegen-landmarks.md](landmarks-rework/references/imagegen-landmarks.md) |
| The renovated arena models | 6 | [Arena Brief](arena-release/design.md#briefing-on-the-model) |

In the 19 surface package, the lines, including the existing paving stones, the working list is from the source table: 12 drawn, 6 procedural and 1 existing. In the first pass, we use all the keys, including the paving stone, and substitute the palette, existing grain and procedural materials.

## 3. Slot table

| Slot | Change of change | Primitive now. | What's coming later? |
|---|---|---|---|
| `gear/<base>_<conversion>` | gear-constructor | assembly of primitives by dimensions `models-v1.md` | Models provided if desired |
| materials of wood, iron, brass, fabric, skin, bone, stone, paper | gear-constructor | procedural 96×96 | packet-like texture |
| atlases of stamps, footprints, runes | gear-constructor | silhouette | — |
| icon | gear-constructor | existing pictograms with a color of quality; in the inventory - a darkened silhouette for the unfound, according to the same key | 75 icon ImageGen |
| wear-mask | gear-rarity-look | procedural 128×128 | — |
| effects-box | combat-presentation | procedural 512×512 | ImageGen footage at will |
| spell-shell | combat-presentation | same base of the constructor of primitives | — |
| splashes | combat-presentation | spheres and disks from the effects atlas | — |
| light-post | sign-impact | cone without lighting, three spheres, quad | — |
| state-mark | life-effects | procedural atlas 8×4 | — |
| Halo "Fury" and "Wet" | possession-impulses, life-effects | additive torus, luster of material | — |
| pancake, coin, postcard | possession-impulses | sphere, cylinder, first-person camera frame | — |
| textures of walls, roofs, floors, earth | surfaces-and-biomes | `paving-grain`/`meadow` and procedural tiles, variation of noise in the shader of the earth | packet-drawn |
| wet-brick | surfaces-and-biomes | dark color, strip-quad on the walls, puddles - quads with a water shader, drops - spheres | — |
| partitions, stairs, furniture | interior-layout | boxes; tables, stools, lanterns - existing models; beds - a box on legs | — |
| platform, benches, scales, boards | landmarks-rework | boxes and cylinders with materials of the designer | 20 models on sheets |
| Guild gate, bell tower, gallery, canopy | landmarks-rework | boxes, cylinders, quad flag with shader signs | model-sheet |
| port crane, office, lighthouse | landmarks-rework | boxes and cylinders; lighthouse - striped cylinder with light | model-sheet |
| lodges, stoves, tents, pier, warehouse | landmarks-rework | Existing models remain, primitive utility items are added | — |
| circle, fence, poles with flags, benches, judge's table, arena gates | arena-release | disc cylinder, thin boxes, cylinders with quadrague flags, boxes | 6 models by brief |
| teleportation | arena-release | rings and slacks, like signs | — |
| seagulls | landmarks-rework | two-triangle sprite | — |

## 4. Procedure and result of the stage

This is the order of the first pass, and within the step, the changes go one at a time, top at a time, and the tasks in each `tasks.md` are replaced by §4.1.

### Stage 1 Spectacle.

| Change of change | No Assets. | It's working out. |
|---|---|---|
| asset-licence-register | Existing sources and scripts | `LICENCES.md` is operated, and subsequent changes will add to it as new sources become available. |
| animation-library | local clips and script transfer | characters walk, sit, sleep, work; `legacy` defaults to acceptance, then `mixamo` |
| daylight-arc | shaders and light settings | sunrise and sunset, shadows without leaps |
| weather | parameters of materials, quad puddles, spheres of drops, flash of light | weather from the server, wet ground, wind, thunderstorm; uses a common "Less Motion" switch that is entered here |

### Stage 2 - Equipment and combat

| Change of change | No Assets. | It's working out. |
|---|---|---|
| gear-constructor | hard objects from primitives, clothes from the existing wardrobe and primitives, icons from pictograms | new catalog, rules, loot, vape command and rehearsal for copies, card, first finds, text checking, fitting room on the new catalog |
| combat-presentation | procedural atlas and projectiles from the designer | sets of movements, castes of the object, effects, splashes, last blow, victory gesture, mobs do not disappear |
| gear-attachment | no need for assassets | contextual rating, memory, taste, “memory” |
| item-journal | slot icons above | the moment of finding, "Inventory of finds", the recording of the selection in the tape |
| gear-rarity-look | mask and shader procedural | thing reads by quality |

### Stage 3, Living World

| Change of change | No Assets. | It's working out. |
|---|---|---|
| npc-life | no need for assassets | NPCs, residents, and animals by facts |
| conversation-context | no need for assassets | threads of conversation, memory, promises |
| sign-impact | light-shaft | sign, phrase, awakening, brain-scanning |
| possession-impulses | primitives for "Distribute," halo from torus | Three Impulses on Peace and The Hunt with Fury |
| life-effects | procedure-mark | 29 states, countermeasures, conclusions, learning |

### Stage 4.

| Change of change | No Assets. | It's working out. |
|---|---|---|
| surfaces-and-biomes | Color, existing grain and procedural tiles | triplanar on architecture, variation against tile, flooded cellar |
| interior-layout | Partitions and furniture from boxes and existing models | dimensions, rooms, village plan, capacity, personal space, navigation |
| landmarks-rework | ensembles of primitives and existing models | square, five traders, general auction, guild-complex, outposts, port |
| interface-fixes | fog-tuning | NPC signature, trade offer, fog in dang |
| village-name | — | Orakulovo |

### Stage 5 Arena and Service

| Change of change | No Assets. | It's working out. |
|---|---|---|
| arena-release | primitive-place | teleport, matches in copies, mating, prize, button with progress |
| fortress-demo-world | — | fortress-world |

### 4.1 Tasks that Change in First Pass

| Challenges | How to execute now |
|---|---|
| [gear-constructor](gear-constructor/tasks.md), phases 0, 6–8, 10 | Adapt the fitting room on top of the current code and switch to pairs in phase 10. Implement everything 72 pairs 10 shells, props and 13 silhouettes on six bodies [brief](gear-constructor/references/models-v1.md). For clothing, use already skinned wardrobe details, select the nearest shape and material on each body; Separate hard parts are attached to the appropriate bone. The verifier checks the availability of each slot through the client bootloader, anchors and the size of the resources supplied. V. 7.1 the builder of primitives as the implementation of the slot; into 7.3–7.4 old pictograms are used through the silhouette key. Phase. 8 with the renders of the pilot and ImageGen move the whole. Remove old models only after checking the links in the game and fitting room. |
| [gear-constructor](gear-constructor/tasks.md), phases 4–5, 9, 11 | Check for incompatibility of old saves, rehearse the team and check the first findings on a separate basis. The full editorial run of DeepSeek is provided by [text check](gear-constructor/references/text-validation.md); structural run is performed locally, the editorial result and the print of the content are attached to the reception. |
| [weather](weather/tasks.md) 3.1 and [combat-presentation](combat-presentation/tasks.md) 5.1 | One browser switch and one settings transmission field are entered in Godot in weather. In combat, the same flag applies to the camera and effects. |
| [surfaces-and-biomes](surfaces-and-biomes/tasks.md) 2.1–2.4, 5.3 | 2.1–2.2 and the line about ImageGen move into the second pass. 2.3 collects materials using the same keys from existing and procedural sources. 2.4 checks the distinguishability of materials from the game camera, 5.3 captures the actual sources. |
| [landmarks-rework](landmarks-rework/tasks.md) 4.1 and [arena-release](arena-release/tasks.md) 2.1, 3.3 | Geometry is collected in Godot by briefs and check the sizes, flags, seats, aisles and camera. For market ensembles, transfer the generation of species, sheets and models. For the arena, register the real sources of primitives and existing resources. |

The `visual.asset` keys, materials, and icons are saved when resources are replaced. Geometry, supports, grip points, collisions, and navigation points remain in the same coordinates. The procedural view allows for a simplified silhouette if the thing, its slot, and the way it is used are read from the game camera and in the fitting room.

### 4.2: The interface between changes

- `daylight-arc` uses the current clouds before connecting the server `weather`. Weather gives facts and immediate odds, `npc-life` adds NPC response, `life-effects` - delayed states and a general deceleration limit.
- `gear-constructor` includes `moveset` reworkings into a visual description of the thing and provides a list of `projectile` from the content; `combat-presentation` forms from them server facts of the `movesets` and `spell.object` round and complements the library with reactions and falls. Atlas on the 3.0 problem: nine strips, 512×512, ≤ 0,5 MB.
- `sign-impact` introduces awakening and stored inference about the sign. `possession-impulses` enters "Fury" with its original numbers. `life-effects` connects "Broken Dream" and resentment to the fact of the sign, reuses the inference mechanism and accounts for "Fury" through one state record.
- `interior-layout` updates workstations, beds and timetables for `npc-life` and anchors for `animation-library`. `landmarks-rework` places merchants and crowds in this layout. Arena bench seats are included in the evening routes after the venue has appeared.
- Before implementing `arena-release`, reconcile the [base specification](hero-remote-mvp/specs/arena-duel/spec.md), [delta](arena-release/specs/arena-duel/spec.md), design, and tasks. The working plan puts the challenge at the guild and the arena within walking distance on the shared map. Each match runs in its own instance. Place the button fourth, after the two signs and Possess. With `arena_pair_heroes` enabled, two eligible heroes whose search windows overlap can share a match. Reserve an adventurer as a fallback and release both reservations when pairing the heroes. Transfer both participants at the same time. Before implementation, define comparable equipment, how long the pair transfer takes, when both cooldowns start, and how the prize rank is chosen. For paired duels, verify that both participants and the match persist, including across restarts. Check repeated confirmations, prize delivery, and refunds on technical cancellation. Verify arena placement and the route against the final guild map.

### Stage 6 Release

1. Record SHA, `python3 -m unittest discover -s tests` result and control web-assembly through `./tools/export_web.sh`. For the economy, record eight 1–8 seeds, at least six play hours per seed, the same starting conditions, balance and settings of providers before and after. Count the gold received, spending and accumulated experience taking into account level transitions, save the figures for each seed. For the auction, compare the average income and experience with the last revision before it is included. Admissssible change - ±15% for each metric.
2. For each change, view diff, full unittest, `openspec validate <change> --strict --no-interactive` and the scripts of its `tasks.md`. For PostgreSQL, use a separate test base with `HERO_REMOTE_TEST_POSTGRES_DSN`. For 3D, save frames and measurements from live web-assembly, check 2D and `/api/version` compliance with the exported scene version. The next free `CLIENT_VERSION` changes to the web-scene.
3. Pass the final scenarios on the stand with a separate base: new hero and first finds, equipment and combat, rain and shelter, wake-up sign, impulses, talk and promise, auction, both arena modes and demo fortress. For compatible changes check the download save previous build. Write down the final size of `index.pck` and frame time; comparisons for individual budgets to do under the same scene, camera, resolution and settings.
4. One vape on the target environment when switching the directory. Before switching, stop the application and check for copies to restore the backup with the previous version of the application. The team must check the copy and number of worlds, delete the worlds with a single transaction, save `game_balance` and report the rest of the lines. Run the build with the new version of the schema and directory, check `/health`, create, save and reboot the new world. When you roll back up, restore the backup with the previous version of the application. If the environment is already switched to the new directory, its worlds are saved on the general release.

## 5. Acceptance of first pass

- **Logic is accepted in full:** numbers, behavior, saves, tests - on the specks, without simplifications.
- **View is accepted as "read what it is":** from the game camera it is clear that the hero is facing a door with a handle, not just a plate.
- **Budgets are in effect in both aisles.** The first measures primitives and reusable resources, the second measures the final models and textures.
- **Landing and grips are being checked now:** six bodies, work and combat postures, slots in hands and retracted items. After changing models, the landing and clipping are checked again.

## 6. Second pass - replacing slots

When the images and models are ready, close the transferred tasks of the production of assets, substitute resources in slots from §3, check the landing, clipping and passages, repeat the measurements and reconciliation with the views of "as should become." In `LICENCES.md` enter the sources of the supplied resources. The status of commercial rights is checked separately from the technical acceptance of the stand.
