# Transfer Plan: Equipment, Fight and the Living World

## Release status of v87

You can see a new well in the launch area. The market has five different shops and an auction platform. The port has a crane and a network frame, the tavern has a carved rack. The models are assembled in Blender with built-in textures. The meadow, the forest litter, the quarry rash and the shore use four painted materials.

Backpacks, cards, trades and inventory use 278 thumbnails of recipes from game models. All pairs are checked by downloading in Godot. Weak find is stored in the backpack and inventory without showing, and the chosen item gets the card and the replica. The summary highlights the main message. Its titles open the associated journal entries and find cards. For the lighthouse, the frame is used from Godot, for the finds is the model miniature.

Added four seasons, holiday errands and a board of honor with the current season, last season's results and the winner's award, the holidays and the results of the season are included in the summary of absence.

Helmets and cloaks fit into the proportions of the hero. The shield hangs from the left hand on the side and turns forward when defended. With two-handed weapons, the back mount takes into account the volume of the cloak. Shields, base blades, rollers and some armor have received new models and materials with wear.

In the field of study, the sign, the trackstone and the dummy are replaced with textured models. The same replacement covers the props of the settlement, the outpost and the port, festive decorations, furniture and interior masonry, NPC tools and accessories. The tavern route leads through the new march and through the bedroom door. The sleeping position coincides with the mattress. In the hospital, the camera above shows the room through low sections of the walls. The surrounding decor takes into account the cornices and verandas.

The arena decommissions 75 Prana, stops the hero at the call site and carries him after four seconds of searching. The build features a new battlefield and arena model from Blender. Mixamo is on by default. Adds facial expressions in the game and editor. Wind sways loose edges of fabric, stronger in a thunderstorm.

The catalog contains 278 base x rework pairs, six slots, five class sets and ten new icon models. The "extinguished lighthouse" goes through four stages, is saved in the general world and appears in the absence summary. The experience curve and the band rewards are calculated up to 60-level.

### What's left?

1. **Reception at the stand.** Check the pair arena, 2D and window sizes. Take it off. 12 position, grip and landing gear on six bodies. Measure the crowd frame and effects of the kits. Check out DeepSeek live replicas, return to the topic and transitions from the summary. [arena](arena-release/tasks.md) · [Animations.](animation-library/tasks.md) · [contextuality](conversation-context/tasks.md)
2. **Balance.** Run eight seeds per strip, check the pace to 60 level, income, filling six slots and collecting kits. [Balance](level-cap-rebalance/tasks.md) · [Equipment](gear-expansion/tasks.md)
3. **Next piece of content.** Bring the events of the seasons, check the frames and density of props in rare combinations of zones and seasons. Models cook in Blender, drawn materials and references - if necessary in ImageGen. [Seasons.](retention-loops/tasks.md) · [Surfaces.](surfaces-and-biomes/tasks.md) · [Interiors](interior-layout/tasks.md) · [ensemble](landmarks-rework/tasks.md)

## 0. Original plan from 2026-11-30

### Which is different than in the current code.

| Now | Stanet |
|---|---|
| Catalogue of 1000 records drawn by 38 models | Constructor: thing = base × rework × origin × rank; 72 pairs, traces of history, view by quality |
| The thing is chosen by one number. | Choice band, brain decision, memory, taste, “memory” – a favorite thing will never beat the best |
| One Attack on All Animation, Magic – Blue Number Blow | Sets of movements on weapons, spell with a household object, dressing, effects, last blow to the end, victory gesture, mobs do not disappear |
| One clip of `Idle` on the character | Library of Mixamo clips on the 15 bone skeleton, mixer poses, character occupation from the server |
| The Sun and Shadows are Renewed Once a Second | Sun every frame, a real sunrise and sunset with red glows |
| Weather - cosmetics on the client | Weather is a fact of the server: behavior, replicas, wet earth, puddles, wind, thunderstorm |
| NPC: Work/Track through Jev | Simple brain without a model: work in the day, in the evening the tavern, sleep at night; ten residents |
| Remarks single, no subject matter | Thread-talk with theme, memory and promises |
| Sign - boxes on 0,7 c, the hero is silent | A pillar of light or a cloud with lightning, the phrase of the hero, always wakes up, a brain-brain analysis with a conclusion-rule |
| Pulse of Induction: 5–15 Trust for Pressing, Look at Six Points | “Look around,” “Look in,” “Spread away,” “Hunting” with “Fury”; Prana fee only for applicable |
| Effects of the state only from signs | 29 states from life; the character notices and acts (wetting - under the roof), remembers, draws conclusions |
| Three textures of 256 px on the entire environment, biomes - flat colors | Package of 18 handwritten textures, expressive biomes, flooded cellar |
| Tavern 7,3 × 5,2 m, one room at home, all in a pile | 12 × 8 Tavern with upstairs rooms, houses with rooms, buildings four meters away, private space |
| The auction is invisible, the square is a tent without NPC | Square with a platform, five traders, common bidding with lots of hero, adventurers and traders |
| Guild - one hall, outposts - one model | Guild-complex, ensembles of outposts, cordons and a working port |
| No arena. | Arena on the map, teleport with search effect, matches in copies, pairing of two heroes, prize gold and thing |
| The village without a name, the fortress was never seen. | Orakulovo village; demo world for fortress; register of licenses |

### Implementation plan by phase

The first pass and replacement queue for Asset manufacturing tasks are described in [plan-no-assets.md](plan-no-assets.md).

**E 1 Spectacle** — `asset-licence-register` → `animation-library`→ `daylight-arc`> `weather`.

**E Step 2 Equipment and combat** — `gear-constructor` → `combat-presentation` → `gear-attachment` → `item-journal` → `gear-rarity-look`.

**Step 3 Living World** — `npc-life` → `conversation-context` > `sign-impact` < `possession-impulses`> `life-effects`.

**Step 4 Location** — `surfaces-and-biomes` → `interior-layout` → `landmarks-rework` → `interface-fixes` → `village-name`.

**Stage 5 Arena and Service** - `arena-release` → `fortress-demo-world`.

**Step 6 Release** - full unittest and view diff for each change; measurements of the build and frame; long run economy; single-time wip with backup when switching the directory; 3D acceptance in a live client.

The first pass is without generation and modeling: everything new, for which there are no models and textures, is replaced by primitives and standard textures and effects according to [plan-no-assets.md](plan-no-assets.md).

166 prepared Mixamo's original clips, transfer sample report and visual asset briefs, and clip bakes and acceptances are included in the first pass.

## 1. Sergei's decisions (2026-11-29)

- "Munchkin" equipment = thing, rule and the attitude of the hero to the thing.
- The builder of things is a must. The old catalogue of "40 families × 5 levels × 5 finishes" is leaving.
- Things are clean: it's a big refactoring with a new wip of all worlds. Migration of old things is not necessary.
- The brain, the memory and the character matrix are used in full, and the interactions with things are captured in memory and in the learning sample of character.
- Characters attach, prefer types of things and recall them, but **does not wear the beloved 3 level pan at the epic 20-th chainsaw in the** inventory: the brain prefers what is better, stronger and fits the class and style.
- Icons of things are rendered through ImageGen in the style of model-based play (ImageGen is run by Sergey).
- A village needs a name; it's not a city, the city will come later.
- The text of things is checked by DeepSeek.
- Mixamo clips are taken by the agent himself (Hugg Face mirror allowed).
- More animations are needed, Mixamo is the source, the goal is the living world.
- Agreed: new player actions around things, inventory-collection, tags of opponents, sound, budget web-assembly, demo-world for the fortress, license register, reception with telemetry.

2026-11-30 expansion for the same release:

- Arena enters release; The teleport button stands next to the "Occupy", does not change the width of the frame and shows the progress of the break as an intervention. Clarified by Sergey: the ceiling one call in three hours; The prize is gold, with little chance of an "Epic" thing and a meager "Legendary" one.; place above the guild, behind the road, closer to the mountains; We need new models – flags, spectators and so on.; Rival adventurer within ±3 level. Teleportation: The Search Effect Around the Hero 4 seconds and transfer; Each match is held in its own copy, without queue for any number of heroes.; Two cross-examined searches mate. Speck. [arena-release](arena-release/proposal.md).
- The thing is different in appearance: "Junk" and "Ordinary" are smaller and faded, with belted textures; the higher the quality, the cleaner and clearer the textures; "Epic" is light special effects, "Legendary" is weak glow and special effects. Speck - [gear-rarity-look](gear-rarity-look/proposal.md).
- The sun and shadows move smoothly: a real sunrise and sunset with red glows in clear weather, no jumps once per second. Specta - [daylight-arc](daylight-arc/proposal.md).

Environment and interaction "by beauty", 2026-11-30:

- Fight: the last blow is played to the end, the hero makes a victory gesture on the character; Mobs do not disappear - each group has displays of defeat, "sees out" and escapes.; flashes upon hitting and cartoon splashes with a switch "Blood". Written in [combat-presentation](combat-presentation/proposal.md).
- The textures of the guild, the houses and the surfaces are poor, the biomes are inexpressive: a bag of hand-painted surfaces, textures on biomes, a flooded cellar with streams and puddles. Speck — [surfaces-and-biomes](surfaces-and-biomes/proposal.md).
- Weather does not affect the environment: wet earth, puddles, drops, wind and thunderstorms. Written in [weather](weather/proposal.md).
- Impulses of induction are useless, the hero “only offended”: God invades to see the world, beauty and feel himself a hero, there is usually no danger in the universe. Three impulses about the world and the hero - "Look" (everywhere, a find with a chance not to farm), "Look", "Distribute", and "Hunt": the hero throws everything, breaks down to the nearest enemy with "Fury" ("Fury")+10 to the damage, +5 the result is just an attack, 5 seconds, red glow, God throws out of the body; There is no “Go” impulse – there is no camera control. Payment of prana only for the applicable, trust in the end, responds to the brain of the hero. Speck. [possession-impulses](possession-impulses/proposal.md).
- The signs are ugly and not felt by the hero: a new kind of sign, a hero's phrase after the intervention, any sign wakes up, a brain-based analysis of the sign (Jev - cause analysis, DeepSeek - text) with a conclusion that changes behavior. Speck - [sign-impact](sign-impact/proposal.md).
- Tasks for ImageGen are written in advance, so as not to waste time and tokens when implementing: [18 texture 10 alteration](surfaces-and-biomes/references/imagegen-textures.md), [everything 75 icon](gear-constructor/references/icons-prompts.md), [14 species 20 sheets of models for the square, guild, outpost and port](landmarks-rework/references/imagegen-landmarks.md). Pictures aren't being generated right now.
- The premises are cramped and one-room: the buildings grow, between the buildings at least four meters, the interiors have rooms with partitions, in the tavern a hall for thirty seats and three rooms upstairs, the characters occupy marked points and do not circumvent the hero. Speck. [interior-layout](interior-layout/proposal.md).
- The guild, gatehouses, port and other buildings on the map need to be redesigned; especially the auction and the trading floor — now it's a tent without an NPC. Market square with a platform and five merchants, auction — real common bidding with lots of hero, adventurers and traders, the guild — complex, each point of the map — ensemble. Speck — [landmarks-rework](landmarks-rework/proposal.md).
- Conditions from interaction with the world: a catalog of 29 buffs and debuffs - intoxication in three steps and a hangover, "Rest" after sleep with increased learning, awakened by a sign sleeps poorly, wet in the rain, quarrel, excitement and others. The character notices the state and acts on the situation (wet - hides under the roof), remembers it and draws a conclusion.; “Fury” is balanced by the strength of the hero. Speck. [life-effects](life-effects/proposal.md).
- Three interface changes: the NPC type in the replica frame is written in small print at the bottom, like the adventurer class; goods are shown instead of the icon in the corner; behind the walls of dangue is an impenetrable fog, at least in the universe.
- Weather and external factors influence the dialogue and behavior of all characters.
- NPCs have their own simple brains: they work during the day, they rest at night, they go to the tavern, and NPCs go around the village without errands; animals remain functional logic.
- The dialogues are connected and keep the context of communication.

## 2. What is verified in the code (facts for the performer)

Equipment.

- Catalog: `hero_remote/equipment.py` - 40 families × 5 levels × 5 finishes = 1000 records, 20 common joke captions.
- The client draws 38 models `godot/assets/gear/*.glb`. Finish for models from Meshy does not change anything, the level shifts the color approximately to 3% (`godot/equipment_visuals.gd:19`, `:77`).
- Clothing: 10 families are laid on tunics of one silhouette (`SHAPE_STYLES` in `godot/assets/hero_avatar.gd`).
- The choice of the thing is one number: `_gear_rating` and `_is_upgrade` in `hero_remote/campaign.py:4764-4778`. The brain chooses only to take or leave (`_collect_loot`, `:5372`) and the action in the blacksmith (`_smith`, `:4603`).
- Lot falls by seed from the directory: `Random(f"equipment-v1:…")` in `_drop_loot` (`:2899`). Backpack - 8 cells (`hero_remote/inventory.py:8`).
- Icons in the interface are a handful of common pictograms (`hero_remote/static/play.js:442`), the card of the thing is `:537`.
- Classes and permissible forms: `hero_remote/progression.py:48`.

Fight.

- Round actions: `attack`, `strike`, `magic`, `defend`, `flee`, `potion`, class abilities (`hero_remote/world.py:199`, damage - `:302`, round resolution - `:345`).
- `attack`, `strike`, `magic` follow one curve of the hand (`godot/assets/hero_avatar.gd:554`) and one hull protrusion (`godot/actor_performance.gd:150`); `magic` differs only in color of the number. The shell is an arrow. The magician's ability is called the "Household spell" (`progression.py:56`).

Skeleton and animation.

- The skeleton of all characters is 15 bones: `hips`, `spine`, `head`, `upper_arm/forearm/hand.{L,R}`, `thigh/shin/foot.{L,R}` (`tools/prepare_avatar_rig.py:61`). Elbows and knees bend; necks, collarbone and fingers are not; tails are mixed shapes `GripL`, `GripR`.
- Rest position of the catalog body (`godot/hero_catalog/male.glb`): A-pose, hands under 30°, growth of 1,0245 m to scale 1,82, face to −Y in Blender.
- In the body model, one clip of `Idle`; NPCs are animated only by `godot/view.gd:1666`. The gait of the pilot pair is `godot/assets/meshy_walk.json` from `tools/bake_mixamo_walk.py`, which is not used by catalog bodies.
- Transfer of Mixamo clips to this skeleton is checked on 20 clips: [retarget-probe.md](animation-library/references/retarget-probe.md). Conclusion: **skeleton does not change**, neck and shoulders do not add.

Other.

- World: 64 errands, all handwritten; 25 level, the guild is empty; 29 level is 30 level, you need 3,4 million experiences. The settlement has no name. The Mountain Shutter Fortress is simulated in its entirety, but no one has seen it in the game.
- The word “Munchkin” in the interface does not occur (only in internal documents) – so keep.

## 3. General architecture (mandatory for all changes)

### 3.1.

**Recipe** - stable description: `base × conversion × origin × rank`.

| Part part | What does it ask? | Example |
|---|---|---|
| The basis of `base` | household item or ordinary weapon: a mesh, domain, material, what alterations are permissible | `door`, `rolling_pin`, `sword` |
| Reworking of `conversion` | slot, set of movements, classes, characteristics by rank, fasteners | `guard`, `blunt`, `slash` |
| Origin of `origin` | Who “improved”: stamp on the model, the conditional rule, where it falls | `archive`, `smith`, `guild` |
| Rank `tier` 1–5 | material of fastener and plus to the characteristic | iron-runes |

- Recipe ID: `{base}.{conversion}.{origin}.{tier}`, such as `door.guard.archive.3`. Lines are stable and stored in storage.
- Starting things remain under the old identifiers (`rolling_pin`, `pot_lid`, `starter_outfit`) and are described by the same table.
- **Example** things: recipe + `durability`, `rarity`, `scars`. `scars` - traces of events (no more than 3): a canine trace, a Seed patch, a "passed" seal. The trace is a biography and a sticker on the model; a numerical bonus is optional.
- The quality of production (`gray/white/green/blue/purple/gold`) and strength remain as is.
- Motion sets (`moveset`), common to things and combat: `slash`, `thrust`, `blunt`, `polearm`, `two_handed`, `ranged`, `cast`, `focus`, `guard`, `wear`, `trinket`. Without weapons - `blunt`.
- Compatibility with the class is set by the alteration: knight - `slash/thrust/blunt/polearm/two_handed/guard` and any armor; magician - `cast/focus` and fabric; specialist and hunter - `thrust/slash/ranged/guard` and light armor; healer - `cast/focus/blunt` and fabric.

**Rules of Origin** is a closed set of seven types, v1 is not extended:

| Type | The effect | The server thinks |
|---|---|---|
| `on_quest` | +1 to all characteristics of the thing, while the guild is actively instructed | flag |
| `in_place` | +2 in the specified places (coast, dungeon) | current location and route plan |
| `sturdy` | durability ×1,5, repair −25% | always |
| `wounded_heal` | +2 treatment in health below 50% | healthily |
| `vs_tag` | +2 damages against enemies with tag | tagged |
| `at_night` | +1 at night | daytime |
| `when_guarding` | +2 Armours in the Defend and Flight Rounds | action-wise |

Origins: `guild` (`on_quest`), `port` (`in_place: coast`), `smith` (`sturdy`), `hospital` (`wounded_heal`), `archive` (`vs_tag: undead, construct, bureaucrat`), `tavern` (`at_night`), `temple` (`when_guarding`), `quarry` (`vs_tag: beast, vermin`), `forest` (`vs_tag: beast`).

**Tags opponents** (dictionary common to things and future inventory): `beast`, `vermin`, `undead`, `construct`, `mimic`, `bureaucrat`. The enemy may have several tags.

**Texts.** The title of the item is the author's name for the base × rework pair and is stored in cases that the interface needs; origin and traces add their forms. The title is only a substitution in the same cases. Each text is structurally checked and edited by DeepSeek (`tools/validate_gear_texts.py`, the report is stored in the repository).

**Models.** Designer: Base mixes + general reworking details (hands, belts, edges, shafts, strings) + 9 stamps. One set of common materials (wood, iron, brass, fabric, leather, bone, stone, paper), one small texture. Origin is read on the model with a stamp. Clothing - 6–8 of removable large parts on top of a tunic. The same library gives props for NPCs.

### 3.2 Attachment and Choice

- **Rating** Things in Context = Current `equipment_rating` + Bonus Rules, if applicable to the current case.
- **The rule of dominance.** The hero immediately puts on the permissible thing with the maximum rating in the context.
- **The attachment of** to instance: `−10…+30`, grows from events (found, rule helped, trail, repair, card win) and falls from breakdowns. Counted for equal rating, quality and strength residue.
- **Taste** – weights on the facets of a thing (domain, material, origin, set of movements) in `−1…+1`, start from character traits and change from experience.
- **For a memory.** No more than one thing per character: the old thing with attachment 15 The one that has been overtaken can stay in the backpack instead of selling. You can't wear it over the best one. If the cell is needed for improvement - sold with a replica.
- **Memory.** The events of the thing are recorded in the mind of the character with recipe tags. The narrator receives the fact of a thing only at an appropriate event and according to the rule of non-repeatable motives.
- The mechanism is common to the hero and all adventurers.

### 3.3. The server says the client shows

- The server owns the facts: what is worn, what action, what set of movements, what object cast the spell, what is the character engaged in (`activity`).
- The client only draws: clip, effect, sound, shaking.
- The storyteller (DeepSeek) gets the same facts and doesn't come up with new ones.

### 3.4: Vipe and versions

- One wiping of all worlds before releasing gear changes: an explicit command with a backup, then an upgrading version of the world schema. Old worlds don't load, no migration of things.
- Seed namespaces vary: `equipment-v2:`, `smith-v2:`. Sequence-dependent tests are re-run after measurements in long runs; no test is turned off.

### 3.5 Acceptance (general)

- `openspec validate <change> --strict` is coming through.
- Any change in 3D, animation, and effects is checked in a live Godot client on the stand and applied to the task. Offline renders are not considered proof.
- Each change is reversible at the branch level and does not break the 2D mode.
- Budgets (configurable): animation library ≤ 1,0 MB in the assembly; effects atlas ≤ 0,5 MB; folder equipment models are not heavier than the current 7,4 MB; frame time on the control scene (squad + 20 NPC + fight) grows no more than 1,5 ms. Measure before and after - in the task.
- Tests are written only on critical server paths and after discussion.

## 4. Changes and execution

| № | Change of change | What's he doing? | Depends on |
|---|---|---|---|
| 1 | [animation-library](animation-library/proposal.md) | Transfer of Mixamo clips to skeleton, library, mixer poses, `activity`, life of NPC | — |
| 2 | [gear-constructor](gear-constructor/proposal.md) | New model of the thing, content table, model designer, loot, vape, card, icons, first finds, text check | — |
| 3 | [gear-attachment](gear-attachment/proposal.md) | Memory, taste, attachment, memory, brain choice, rule of dominance | 2 |
| 4 | [combat-presentation](combat-presentation/proposal.md) | Movement sets, castes and treatment, household projectiles, effects, sound, shaking | 1, 2 |
| 5 | [item-journal](item-journal/proposal.md) | The moment of discovery, “Inventory of finds”, the reason for choosing in the tape | 1, 2, 3 |
| 6 | [village-name](village-name/proposal.md) | Name of the village | — |
| 7 | [fortress-demo-world](fortress-demo-world/proposal.md) | Demo world of 30 level with key on the stand | 2 in first pass |
| 8 | [asset-licence-register](asset-licence-register/proposal.md) | Register of Asset Licenses | — |
| 9 | [weather](weather/proposal.md) | Weather as a fact of the server: behavior, replicas, display | — |
| 10 | [npc-life](npc-life/proposal.md) | Simple brain NPC, day and night routine, villagers, animals | 1, 9 |
| 11 | [conversation-context](conversation-context/proposal.md) | Conversation as a thread with theme, memory and promises | 10 |
| 12 | [interface-fixes](interface-fixes/proposal.md) | NPC signature, trade offer, fog in dangue | 1, 2 |
| 13 | [arena-release](arena-release/proposal.md) | Arena on the map: server, platform with new models and viewers, button next to "Occupy" with break progress, prize gold and thing | 1, 2, 4, 10, 21 |
| 14 | [gear-rarity-look](gear-rarity-look/proposal.md) | Appearance of things in quality: size, fading, wear, effects | 2, 4 |
| 15 | [daylight-arc](daylight-arc/proposal.md) | Smooth arc of the sun: continuous movement of light and shadows, rising and sunset with red glows | — |
| 16 | [surfaces-and-biomes](surfaces-and-biomes/proposal.md) | Package of handwritten surfaces, textures on biomes, flooded cellar | 2, 9 |
| 17 | [possession-impulses](possession-impulses/proposal.md) | Impulses of induction: "Look", "Look", "Distribute", "Hunting" with "Fury" and the release of God; payment for the result, trust in the outcome, the response of the hero's brain | 1, 4, 11 |
| 18 | [sign-impact](sign-impact/proposal.md) | Sign of God: a new kind, the phrase of the hero, awakening by any sign, analysis in the brain with a conclusion-rule | 1, 4 |
| 19 | [life-effects](life-effects/proposal.md) | 29 states from life: intoxication, hangover, rest with learning, wetness, quarrel, excitement; remark, countermeasures, memory and conclusions; six new characteristics | 9, 10, 11, 17, 18 |
| 20 | [interior-layout](interior-layout/proposal.md) | Spacious interiors with rooms, village plan with four-meter intervals, capacity, personal space, navigation inside | 10, 16 |
| 21 | [landmarks-rework](landmarks-rework/proposal.md) | Market square with auction of general auctions and five traders, guild-complex, ensembles of outposts, cordons and port, signs without inscriptions | 2, 10, 16, 20 |
| 22 | [gear-expansion](gear-expansion/proposal.md) | Six slots: head and back; catalog with 72 to ≥ 278 pairs, hood/cap/helm/cloak reworks, five Legendary class sets on 6 items with 2/4/6 bonuses and surge effects; tasks for ImageGen and Meshy are ready | 2, 3, 14 |
| 23 | [level-cap-rebalance](level-cap-rebalance/proposal.md) | Curve under the year of life of the world: ×1,5/×1,12/×1,06/×1,03, bands of danges to 60, breeding experience mobs and errands, measured on the living world | 21, 22 |
| 24 | [retention-loops](retention-loops/proposal.md) | Digest absence, four seasonal holidays, guild honor board, plot quarters; "hero asks for a sign" - in sign-impact | 9, 10, 16, 21, 23 |

The first pass queue is given in §0. With the implementation of the 2 change, the performer updates the requirement "Procedural Equipment Catalog" in the [base speck](hero-remote-mvp/specs/character-equipment/spec.md).

## 5. Materials

- Mixamo clips (166 FBX, 94 MB, outside git): `.bench/mixamo-library/clips/`. The `selection.tsv` manifesto and its copy of `animation-library/references/clip-manifest.tsv`: group, length, description, Mixamo ID. The FBX repository does not get - only baked tracks and manifest. How to download: `curl -L -o <Name>.fbx "https://huggingface.co/datasets/Linzhan/Mixamo-Animations-Characters/resolve/main/animation_motion/<Name>.fbx"`.
- Transfer sample: `.bench/mixamo-probe/retarget_probe.py`, sheets in `.bench/mixamo-probe/out2/`, copies in `animation-library/references/`.
- Renders of the current form: `.bench/stylized-wardrobe.png`, `.bench/weapon-size-39.png`, `.bench/gear-grip-sheet.png`.
- Sperks after Codex (already agreed, not reopen): `hero-remote-mvp/specs/character-equipment/spec.md` (Equipment Distinction, Item Choice for Business, Asset Reuse), `hero-remote-mvp/design.md` (DeepSeek Equipment Prompts), `hero-remote-mvp/asset-production-handoff.md` (Equipment Pilot).

## 6. Name of the village

Sergey chose **Orakulovo** on 2026-11-29. The starting settlement is a village. A town may appear later. Store the Russian forms in one place and use them directly. The forms are Оракулово, Оракулова, Оракулову, Оракуловым, and об Оракулове. The Russian demonym is оракуловцы. [Settlement name](village-name/proposal.md)

The origin of the name in the game is not told: the narrator does not invent it without the author's fact.

## 7. How to write these specks (rules for the compiler and performer)

1. **Scope.** Write specification files in the relevant `openspec/changes/<change>/` directory and keep local drafts in `.bench/notes/<change>/`. Check the latest file before editing a shared checkout. Commit only when asked.
2. **Language.** Write specifications, documentation, filenames, and code terminology in English. Use the OpenSpec structural headings and normative keywords such as SHALL and MUST. Use Russian for discussions and Russian game content.
3. **Format.** Use `## ADDED Requirements` while the baseline specifications are pending archival. Keep each `### Requirement: <name>` within 500 characters and include at least one `#### Scenario:` with `- **WHEN** …` and `- **THEN** …`. Put examples and edge cases in scenarios. For claims about existing code, verify the reference and cite both `path:line` and the function name.
4. **Structure.** Use a title, Why, What Changes, and Impact in `proposal.md`. Include the approval date and implementation status. In `design.md`, include Context, Goals / Non-Goals, numbered Decisions with their trade-offs, Risks / Trade-offs, and provisional defaults. In `tasks.md`, group verifiable checklist items by phase and end with exit criteria.
5. **Provisional defaults.** When the plan and code leave a choice open, use the simplest option consistent with the plan and record it with its rationale so Sergey can revisit it. Identify tunable values.
6. **Project rules.** The server owns facts and numbers. Cover critical server paths in tests and keep existing tests enabled. Use original game names and copy. Keep the word “munchkin” out of player-facing text. Verify 3D assets in the running Godot client.
7. **Verification.** Run `openspec validate <change> --strict`. Report the files, validation result, and any defaults chosen.
8. **Build machine.** The staging environment runs locally in OrbStack on the same Mac. Run Blender and Godot exports one at a time.

## 8. Status at 2026-11-30

All twenty-four changes are written, and each passes through `openspec validate <change> --strict`. Each includes `proposal.md`, `design.md`, `tasks.md`, requirements in `specs/`, materials in `references/`.

| Change of change | Files. | What's inside |
|---|---|---|
| animation-library | 8 | three capabiliti (library, character animation, `activity`), design from 16 solutions, clip set v1, trial report |
| gear-constructor | 11 | design from 21 solutions, content v1 (64 basics, 14 reworks, 9 origins, 17 traces, 72 pairs, names in six cases), models, icons, text check, three capabilititi |
| gear-expansion | 8 | head and back slots with hood/cap/helm/cloak reworkings, catalogue up to ≥ 278 pairs, touched 38 pairs of new slots, five Legendary sets with effects, tasks for the icons of D-G and 30 sheets of sets, six lines in the card |
| gear-attachment | 7 | contextual rating, attachment, taste, "for memory", memory, 12 spare replicas, four capabiliti |
| combat-presentation | 5 | Round facts, table of enemy sets, contact times, effects table, sound, "Less move", two capabiliti |
| item-journal | 5 | the moment of finding, “Inventory of finds”, the hero’s decision in the tape |
| village-name | 4 | Orakulovo: constant, ten line substitutions, rule for narrator |
| fortress-demo-world | 4 | The action of the "Demo of the fortress" only on the stand |
| asset-licence-register | 4 | `LICENCES.md`: Eleven Asset Families and Actions Before Sales |
| arena-release | 4 | arena on the map above the guild with six new models, teleportation with search effect, each match in its copy without queue, viewers-copies, button in the block of interventions with break progress, one call ceiling in three hours, prize gold and thing |
| gear-rarity-look | 4 | a view table for six qualities, one wear mask and one shader, sparks and halo, the glow of the frames in the interface |
| daylight-arc | 4 | sun each frame in continuous time, real arc with rising in 5 and sunset in 23, colors in height, light floor 6°, shadow settings, debugging `?time=` |
| surfaces-and-biomes | 4 | 18 texture (ten ImageGen, eight procedural), triplanar for architecture, textures by biomes with variation, flooded cellar |
| possession-impulses | 4 | Three impulses about the world and the hero, "Look around" with a find on chance, "Look around" the nearest object, "Scatter" in place, "Hunting" with "Fury" and the release of God, the payment of prana for the result, trust in the outcome, the response of the brain of the hero |
| sign-impact | 4 | a column of light and a cloud with lightning, the phrase of the hero, awakening by any sign, deconstructing the sign (Jev - cause and rule, DeepSeek - text), the rule for the day |
| life-effects | 6 | catalog of 29 states in six groups, slots with replacement, learning, courage, sociability, resourcefulness, prices, wear, situational resistance, memory and conclusions, balance bands, state string |
| interior-layout | 6 | new dimensions of buildings and rooms, 12 × 8 tavern with a hall for thirty seats and three rooms upstairs, village plan, capacity, points with personal space, walking graph and camera collision |
| landmarks-rework | 7 | 14 × 12 with platform and shops, five merchants, auction of general bidding with the commission 10 %, guild-complex, ensembles of ten points, working port, 34 assignments for ImageGen |
| interface-fixes | 5 | NPC signature, trade offer in stage tape, fog in depth in dungeons |
| weather | 7 | weather from seed world on slots in four game hours, slowing down the path, facts for the brain and narrator, showing |
| npc-life | 6 | simple brain without a model, clock schedule, ten residents, animals on the client |
| conversation-context | 6 | conversation as an object, a topic of facts, connection testing, memory, three types of promises, thread in the tape |

How to read before launch:

1. The 1–3 sections of this file are solutions and the overall architecture.
2. In each `design.md`, the Default (Controversial) section is a decision made without Sergey; each can be reversed without remaking the speculation.
3. The order of execution is partition 4. The changes 1 and 2 are independent of each other; both are heavy: do one at a time.

In the first pass, the `equipment-fit` fitting is adapted on top of the current code and switched to the new directory in the last phase of the 2 change. The motion sets and contacts set the change 1. The 4 change reads them and adds them to the hit and drop reaction library.
