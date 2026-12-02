# Animation Library - Design

## Context
Line numbers are a working tree on 2026-11-29 with uncommitted edits to `equipment-fit`; next to it is the function name because the lines are shifted.

Client.

- Pose chain: `HeroAvatar.animate()` (`godot/assets/hero_avatar.gd:492` ) considers the step phase from the traversed path (`:496` ) and gait weight from speed (`:497` ), puts the angles with four hinges of the prototype body; `HeroAvatar._process()` (`:220` ) once framed calls `MeshyHero.pose()` (`godot/assets/meshy_hero.gd:187` ), that through `_rotate()` (`:168` transferring 13 the bones are on the skeleton and puts the nests of the palms to the hands.`:209–218`).
- Skeleton. 15 bones`tools/prepare_avatar_rig.py:61`, `make_rig`). `MeshyHero.pose()` flattened `hips` and `head`: `hips` eat `DRIVEN` (`meshy_hero.gd:28` but `_rotate("hips", …)` it's not called. `head` not included `bones`. Shifts of the body make the position of the node `HeroAvatar.present()` (`hero_avatar.gd:576`).
- Bodies: six catalog assemblies `godot/hero_catalog/{male,female}[-slim|-fuller].glb` collector `tools/export_web.sh:5–14` , git doesn't have them. GLB breakdown 2026-11-29 :rest postures are different. Tain. 0,213 at `male` and 0,168 at `female`; rest-turn 65,6 oh 55,4°; brushwork 11,4 oh `male` and 33,9 oh `male-slim`; shoulder 178,8 oh `male` and 172,9 oh `female`. The order of the bones is the same in all six. There are three clips in each GLB. `Idle`, `Walk`, `Wave`; In the game they are played only by the hero's editor.`godot/hero_creator.gd:137`, `:203` through `CatalogHero.play_idle()`, `godot/assets/catalog_hero.gd:192`).
- All web-build characters in the catalog: `actor_appearance._appearance()` (`hero_remote/actor_appearance.py:69`) puts `"model": "catalog"`, `MeshyHero.configure()` (`meshy_hero.gd:51`) selects the catalog when `CatalogHero.available()` (`catalog_hero.gd:34`).
- Fight: `godot/actor_performance.gd` keeper `ROUND_TIME = 0.95`, `HERO_CONTACT = 0.28`, `ENEMY_CONTACT = 0.62` (`:9–11`); `play_round()` (`:89` ) takes the action of the hero from `details.choices["hero"]`; `animate_round()` (`:144` ) protrudes the body and shows the damage when `round_age` cross `HERO_CONTACT` (`:169–172`).
- Table, sleep, prayer: `_pose_at_table()` (`godot/view.gd:1575` ), rest on the bed (`view.gd:1674–1677` coordinate of the bed - constant, landing of satellites`view.gd:903–910`, `_update_adventurers` ), the hero's prayer (`view.gd:1697–1705`). Tavern stool 0,42 (`godot/town.gd:450`, `_ale_table`); Today, the sitting character is lowered to 0,31 (`sit_at_table`, `hero_avatar.gd:418`).
- NPC: `position_npcs()` (`view.gd:599` puts 20 characterize `npc.location`; stand-up `view.gd:1661–1666` (`animate(…, "idle", 1.0)` wobbling `rotation.z` ), waiters, `_update_table_service()` (`:661` ) with a tray (`carry_tray`, `hero_avatar.gd:458`). Street people lead `StreetLife.Walker.advance()` (`godot/street_life.gd:45` challenge `animate` on `:62–64`).
- Photo: `SessionStore._snapshot()` (`hero_remote/session.py:416` collects `campaign.snapshot()` (`hero_remote/campaign.py:398` ) and gives through `/api/world` and `/api/heartbeat` (`hero_remote/game_server.py:525`, `:564`). `play.js` put it in `window.heroRemoteSnapshot` (`hero_remote/static/play.js:1661`, `render` The scene reads each frame ()`view.gd:1588–1593`). `/api/view` (`game_server.py:294` ) gives only service fields (`godot`, `scene_url`, `neural_speech`, `sound_effects`, `fit`); reads `start()` (`play.js:2600`).
- Export: `tools/export_web.sh` (catalog assembly, import, check, export to `.bench/godot/`); stage version - `CLIENT_VERSION` (`session.py:25`); `godot/export_presets.cfg:7` explicitly includes `assets/meshy_walk.json` - the gait track of the pilot pair (`tools/bake_mixamo_walk.py:22`).

Server.

- Hero: `snapshot()` knows the fight`combat`, `campaign.py:488` ), recovery (`recovery_end_tick`, `:511` ), prayer (`praying`, `:446` ), rest (`rest_until`, `:510` ), chest (`chest_visit`, `:458` ), path (`travel`, `:426` ) and occupation (`pastime`, `:438`). Actions `pastime`: `tavern_drink`, `tavern_chat`, `guild_chat`, `guild_cards`, `tavern_sleep`, `practice_ability`, `pray` and hunting `HUNT_ACTIONS` (`:174`; `_run_pastime`, `:3330`). Tact-- 0,25 c`TICK_SECONDS`, `hero_remote/world.py:14`).
- NPC: `NPCS` (`campaign.py:46–70` ) - name, place of work, house; `_npc_job()` (`:924` gives `work` or `take_break`; `_npc_location()` (`:938` Work, home or hospital after an attack; wound preserves windows `attacked → flee → until` (`_attack_exposed_civilians`, `:867–888`); speaker `_conversation()` (`:1004`).
- Adventurers: `outing_snapshot()` (`hero_remote/solo_adventures.py:205`) gives place, path, `pastime`, `fighting`, `praying`; `_adventurer()` (`campaign.py:608`) collects a card; guests of the world come from `SharedWorld.public_presence()` (`hero_remote/shared_world.py:525`).
- The appearance of street residents gives `street_looks()` (`actor_appearance.py:98`); the server does not know anything about their movement - the rings and stops are led by the client.

## Goals / Non-Goals
Goals:
- Mixamo clips are laid on the skeleton by a conveyor, which any performer repeats with one team, and the result passes the budget of 1,0 MB;
- one writer of poses: stand, walk, downtime variations, one overlay and procedural corrections - for the hero, adventurers and all NPCs;
- The server calls the employment of each visible character, the client only selects the clip.
- The former look is returned with one flag without reassembly.

Non-Goals:
- Change the skeleton, bodies, clothes and wardrobe; add neck, collarbone or fingers;
- sets of movements of things, projectiles of spells, effects, sound and shaking - `combat-presentation`; reactions to hit, fall and rise - there too;
- NPC prop models - `gear-constructor`; here only the mounting and plugs until it is ready;
- Animals (cat, dog, chicken, pets), hero editor (`?creator`) and fitting room (`godot/hero_fitting.gd`, `godot/equipment_fit.gd`) are not entry points.
- remove the old posture writer, `meshy_walk.json` and clips inside the GLB: the old way remains a working rollback.

## Decisions

### 1. One Pose Writer – `AnimationTree` with Hand Tactics
In `mixamo` mode, the skeleton writes only `PoseMixer` (`godot/assets/pose_mixer.gd`): `AnimationTree` in `ANIMATION_CALLBACK_MODE_PROCESS_MANUAL` mode, `advance(delta)` once per frame from `HeroAvatar._process()` where `meshy.pose()` stands today. The library is connected by the named section of `mix` to the `AnimationPlayer` of the body (`CatalogHero.animation`, `catalog_hero.gd:78`), `root_node` - the root of the body model. The tracks are selected and mixed with the engine; the GDS is corrected and the engine remains.

Rejected: a selection of tracks in GDScript (`Animation.rotation_track_interpolate`) with quaternion arithmetic on 15 bones and four clips - about a hundred calls per character per frame, on the web budget 1,5 ms can not hold; cross-fabs `AnimationPlayer.play()` - do not know how to layer on top of the gait.

The spare mechanism is the same: if in Godot 4.6.3 `AnimationTree` will not allow you to change the clip of the node on the fly, the layers are mixed manually by the same sample of tracks - tables, weights and timings do not change.

### 2. Four layers, no more.
```
output
 ← OneShot «overlay»    input: lower layer. Trigger: overlay clip
 ← OneShot «variation»  input: lower layer. Trigger: variation clip
 ← Blend2  «gait»       gait weight. Inputs: lower layer and TimeScale «walk_rate» ← gait clip
 ← Blend2  «stance»     second stance weight. Inputs: `idle` and the second stance clip
```
- The first stand is always `idle`. Second rack (slot) `stance` weight 1 When you need it: `aim`, `sit_idle`, `write`, `type`, `sleep`, `lay`, `kneel_pray`; These clips are mutually exclusive, so they only change through weight. Card distribution uses `sit_idle` overlay `cards` to the top of the body.
- Gait: `walk`, `run`, `injured_walk`, `carry_walk`.
- Variation is a single clip of downtime from a status list; overlay is work, conversation, or reception.

At the same time, no more than four clips are mixed: two locomotions and two overhead. Entry and exit times – properties of nodes `OneShot` (`fadein_time`, `fadeout_time` ), set at launch; mask "top" - filters of the node along the tracks (`filter_enabled`, `set_filter_path` ): torso, head and hands. Overlay has priority: Reception of the fight (3 above the conversation (2 above the work (1); The lower resumes after the higher.

### 3. Reference body tracks, the rest of the body recovers in rest-poses
The bake stores for each frame the world rotation of the bone relative to its own rest posture (in the Godot axes) and the displacement of the pelvis. Packer translates them into local turns of the posture for the body of the `male`:
`G(b) = D(b) · R0m(b)`, `L(b) = G(parent)⁻¹ · G(b)`, where `R0m` is the global rest-turn of the bone `male`. These tracks are the usual tracks `Animation`, shown by the editor Godot.

Local rotation depends on the rest posture of the body, and the bodies differ (Context), so on the other five assemblies, the mixer, after mixing, rules each bone:
`L'(b) = E(parent)⁻¹ · L(b) · E(b)` where `E(b) = R0m(b)⁻¹ · R0(b)`, `R0` - The global rest-turn of the bone of this body. As a result, every bone of any body gets a world turn. `D(b) · R0(b)` The same movement over your own rest. The correction is linear in mixing, so "mix, then correct" equals "correct, then mix." Bones from `E(b) = E(parent) = I` (difference less) 0,5 °, adjustable) are passed; for `male` the amendment is empty. The displacement of the pelvis is multiplied by the ratio of the leg length of this body to `male`.

Rejected: store the world deltas and count local turns in GDScript each frame - the cost of the solution 1; six libraries in the Assembly - 1,3 MB only for one; one library without correction - the heroine's feet are under 10°, brushes of a slender body under 22°.

### 4. Three kinds of amendments
All amendments apply to local rotation after mixing, with a weight of `w` from 0 to 1.
- **Rest-pose** (3 solution): automatically for each body, `w = 1`.
- **Shift**: `L' = L · Q^w`, axis in its own bone system. For the hands of the `Q` catalog, turning on `HAND_ROLL = 1,10` rad around the local UP axis, sign on the side, as in `MeshyHero.pose()` (`meshy_hero.gd:199–202`): the socket of the palm retains its current position relative to the forearm, so the equipment in the hands remains in its usual orientation.
- **Replacement**: `L' = R0(parent)⁻¹ · slerp(R0(parent) · L · R0(b)⁻¹, D, w) · R0(b)`, where `D` is the convention posture of the old `_rotate()` (rotating around the axes of the rebar in the parent system) so that the old carry poses are reproduced exactly on top of any clip.

| Replacement | Conditions | `D` upper_arm | `D` forearm |
|---|---|---|---|
| shield | `carrying_shield`, the character is not sitting | L: `(−0,324; 0; −0,23)` | L: `(−0,2595; 0; 0)` |
| bow | `holding_bow`, the character is not sitting | L: `(−0,4248; 0; −0,23)` | L: `(−0,3029; 0; 0)` |
| double-handed | `holding_two_handed_melee`, the character is not sitting | R: `(a·0,72; 0; 0,66)`, L: `((a−0,13)·0,72; 0; −0,66)`, `a = −0,97` at `torso = 2`, otherwise `−1,13` | R: `(−0,12 − max(0, −a)·0,31; 0; 0)`, L: Same with `a−0,13` |
| tray | `service_tray` visible | L: `(−0,90; 0; −0,23)` | L: `(−0,5075; 0; 0)` |

Troikas are Euler's corners `Vector3(x, y, z)` for `Quaternion.from_euler`. Weight `w = 1` struttingly; `0` While there is a reception that needs this hand.`shoot` for the bow, any shielding technique.; double-handed `0,6` during the appointment. Alignment of the shield and two-handed weapons each frame (`_align_shield`, `_align_two_handed_weapon`, `hero_avatar.gd:236`, `:249` ), gate chain and grips `GripL`/`GripR` (`_update_hand_visibility`, `:262` ) remain as is.

Rejected: make the carry-on individual clips - Mixamo has no clips "shield at the case" and "both hands on the shaft", and the constants are already checked in a live client.

### 5. The tool of the bake - `tools/bake_animation.py`
The single `references/retarget_probe.py` test becomes a tool; the `SOURCE`, `ALIGN`, `ORDER` tables and formulas are transferred unchanged.
```
blender -b --python-exit-code 2 --python tools/bake_animation.py -- \
    --body godot/hero_catalog/male.glb --clips .bench/mixamo-library/clips \
    --clip-set tools/animation_clips.tsv --out .bench/animation-bake [--ids a,b] [--frames 8]
```
- Entrance: body-reference, folder with FBX, clip set (TSV with columns from [clip-set.md](references/clip-set.md): `id`, `source`, `start`, `end`, `loop`, `moving`, `mask`, `contact_frame`, `ground`, `anchor_from`, `anchor_to` ), the exit is a folder.
- On the clip: import FBX, skeleton `mixamorig`, cropping `start`-`end`, alignment of A-pose → T-position for hands, scale length of the leg, resampling in 24 fps. TSV borders translated from 30 Hz to timeline FBX. Empty `end` takes the actual last frame.
- Two optional TSV speakers are used when baked. `bake_rate` reduces the speed of movement, for a combat clip only after the contact frame. `return_frames` adds a smooth return to the starting position to the cycle, the duration is specified in the frames 30 Hz. The tolerances of speed, supports on the floor and the junction are also applied to the prepared trajectory.
- Exit: `<id>.json` s `frames` (frames) 24 fps), by frame `hips_t` and 15 quaternion `[x, y, z, w]` in the Godot axes (6 signs plus `index.json` with metadata: `id`, `source`, `start`, `end`, `loop`, `distance`, `travel`, `yaw_removed`, `scale`, `contact` (seconds from start), `anchor` (medium) `hips_t` in anchor range.
- Contact sheet `sheets/<id>.png`: eight uniform frames, a view of three-quarters, as in the sample; for cycles next to the first frame and the frame next to the last.
- Failures - output code 2 and message with the name of the clip: no FBX; no skeleton; no desired bone `mixamorig`; range outside the clip; break cycle (angularity between the poses of the first and the next frame is more 8°, adjustable); body below the ground is larger than 2 cm in the frame, except for clips with `ground`; jump bone greater than 900° / s between adjacent frames; quaternion is not normalized.

### 6. "In place" and step in time
- The horizontal position of the pelvis at the beginning of the clipping and the linear shift per clip are subtracted. For clips with `moving`, the shift length is written in `distance` (model units per clip); for the rest, in the `travel` report.
- The pelvic rotation around the vertical is subtracted from all bones. When the pelvis is tilted from 25° to 35°, the correction smoothly goes to zero. When the tilt is higher and in recumbent positions, the rotation is maintained.
- The vertical course of the pelvis remains in the track: squat, swaying, landing height.
- The speed of the gait clip in the client: `rate = clamp(world_speed / (distance · scale · 24 / frame_count), 0.7, 1.6)`, both limits are customizable; `scale` is the scale of the character model; `24 / frame count` is the number of cycles per second. The foot does not slide as long as the speed of the world falls within the limits.

### 7. Packer, format and budget
`tools/pack_animation_library.gd` — headless Godot:
```
godot --headless --path godot --script ../tools/pack_animation_library.gd -- \
    --in ../.bench/animation-bake --out res://assets/animations/animation_library.res
```
- Reference: loads `res://hero_catalog/male.glb`, reads `get_bone_global_rest()` 15 bones and the path of the `Skeleton3D` node inside the scene; tracks are written with this method (`<skeleton node>:<bone>`).
- For the clip, `Animation`: `length = frame_count / 24`, `LOOP_LINEAR` for cycles and `LOOP_NONE` single-handed; 15 path `TYPE_ROTATION_3D` single `TYPE_POSITION_3D` (pelvis: rest-position plus) `hips_t`); neighbouring quaternions in the same hemisphere; later `optimize(0.01, 0.0087, 3)` (angular error) 0,5 (a) throws away the keys of the fixed bones, and `compress()`.
- Meta clip: `id`, `loop`, `distance`, `contact`, `anchor`, `source`, `start`, `end`. Names - id from the clip set.
- All clips are one `AnimationLibrary` recorded by `ResourceSaver` in `godot/assets/animations/animation_library.res`. This is the only library file in git; FBX and JSON are outside git.
- Budget: `LIBRARY_BUDGET = 1 048 576` byte. Packer stops with the 1 code and the Clip → Byte table while the file is larger; abbreviation in order of [clip-set.md](references/clip-set.md). `index.pck` growth after export is no larger than 1 048 576 byte.
- One `tools/build_animation_library.sh` command: Collects a directory if it's not there (the same step as `tools/export_web.sh:5–14`), bakes, packs, runs a check. Blender and Godot run one by one (load rule).
- `tools/check_animation_library.gd` (headless): every single clip 15 + 1 track, length and cycle coincide with the clip set, contact combat clips in the window; on `male` posture after mixer coincides with tracks; on `female`, `male-slim`, `male-fuller`, `female-slim`, `female-fuller` the world rotation of each bone after correction is different from the `D · R0` no more than 0,5°.

### 8. Reception contact - in time of the round
Damage shows up in `HERO_CONTACT = 0,28` (c) from the beginning of the round (`animate_round`, `actor_performance.gd:169`); the arrow appears through 0,18 c`_show_projectile`, `view.gd:1278`). Trimmings of combat clips in the clip set are selected so that the frame of the contact falls on the video 0,24 (c) (inlet reserve) 0,06 (c), for the purpose of firing, on 0,18 c. Packer doesn't miss the clip with `contact` outside ±0,03 c from these values. The length of the single reception is unlimited: the new round restarts the clip. There is no slowing down or stretching of time in the client.

### 9. The server owns `activity`
New `hero_remote/activities.py` module; fields are added to the image without changing the simulation and saves.

| Field of image | Whoa | Source |
|---|---|---|
| `activity` | hero | `hero_activity(campaign)`, call to `snapshot()` |
| `npcs[i].activity` | 20 NPC | `npc_activity()` in `_npc_snapshot()` (`campaign.py:591`) |
| `party[i].activity` | satellite | `party_activity()` in `_adventurer()` (`:608`) |
| `guild_adventurers[i].activity` | single-handedness | `hero_activity(solo)` is also available; for another player, `party_activity(leader, member)` is available. |
| `shared_actors[i].activity` | guest | `hero_activity(peer.campaign)` in `public_presence()` (`shared_world.py:525`) |
| `street_looks[k].activity` | street-dwellers | `errand` constant in `street_looks()` (`actor_appearance.py:98`) |

Closed list (34 values):
- general: `idle`, `walk`, `run`, `combat`, `hunt`, `chest`, `pray`, `sleep`, `recover`, `sit`, `drink`, `cards`, `talk`, `listen`, `social`, `cower`, `serve`, `errand`;
- workers' movements: `hammer`, `sweep`, `tend_bar`, `write`, `pull`, `point`, `scan`, `salute`, `wave`, `beckon`, `dig`, `chop`, `harvest`, `pet`, `inspect`, `drill`.

The hero's rule is the first thing that worked: `combat`; `recover`; `pray`; `sleep`; `chest`; `walk` and `travel.reason == "night_escape"` — `run`; `hunt` (action) `pastime` enter `HUNT_ACTIONS`, `target` equal to place, no fight); `drink` or `cards`; `talk` or `listen` (Table Talk: The Speaker Changes Every Time) 6 (c); `talk` if `_conversation()` phrase; otherwise `idle`. For an adventurer in a single-player antics, the rule is the same - he has the same fields.

The NPC rule is the first to work: `cower` (`attacked ≤ tick < flee`); `recover` (`flee ≤ tick < until`); `talk` (`_conversation()` calls it the NPC speaker.; `sleep` (Night and character not on duty - at home or living at work); labour movement`job == "work"`); `social` (`take_break` tavern; otherwise `idle`. Night shift (`EARLY_NIGHT_STAFF`, `LATE_NIGHT_STAFF`, `campaign.py:213–214` ) stays at work by himself: her `job` equal `work`.

Speaker at the feast: an even six-second bar is said by the person whose identifier is lexicographically smaller. The hero has a `_social_actor_id()` ID, the solo adventurer has his id, the guest has `traveler-…`; the rule is symmetrical, so both participants do not speak at the same time.

Rejected: leave the withdrawal of the lesson to the client from `travel`, `combat`, `pastime` (as does `apply_snapshot`, `view.gd:1137–1160`) - then the rule lives in two places and the 2D mode diverges from the scene; put under employment the state in preservation - there are no new facts, only derivative.

### 10. NPC working movements - server table, tick phase
`NPC_WORK` in `activities.py` lists the movements of each NPC at work; the current one selects the stroke of the common surface: `movements[(tick // 96 + crc32(id)) % len(movements)]`, `WORK_PHASE_TICKS = 96` (24 c), the shift on the id dilutes the switching. Two viewers see the same thing, after reloading the page, the phase does not go off.

| id | Name. | Phase movements |
|---|---|---|
| `blacksmith` | Semyon, blacksmith | `hammer` |
| `clerk` | Savva, archivist | `write` |
| `guild_registrar` | Frol, guild clerk | `write` |
| `guild_ranker` | Yermolaj, Petty Officer. | `write` |
| `quarry_master` | Gleb, quarry master | `write`, `hammer` |
| `harbor_master` | Martha, the port keeper. | `pull`, `point`, `write` |
| `innkeeper` | Agatha, innkeeper. | `tend_bar`, `sweep` |
| `tavern_server` | Mira, waitress. | `serve` |
| `guild_server` | Timon, the guild waiter | `serve` |
| `ferryman` | Glad, the crossing lady. | `pull`, `beckon` |
| `dockworker` | Stepan, the master of the dock. | `pull`, `hammer` |
| `guard` | Ulyana, the watchman. | `scan`, `salute` |
| `west_ranger` | Efim, the watchman. | `scan`, `salute` |
| `east_lookout` | Valya, signal-bearer | `wave`, `point` |
| `charcoal_burner` | Nela, coal-earth | `dig`, `chop` |
| `forest_keeper` | Ratmir, forester | `harvest`, `scan` |
| `caretaker` | Luke, the temple caretaker. | `pray` |
| `physician` | Domna, healer. | `write`, `inspect` |
| `guild_instructor` | Yarina, mentor | `point`, `drill` |
| `guild_pet_trainer` | Smell, trainer. | `pet` |

### 11. Customer Tables "activity → clip"
Live constants `godot/assets/animation_set.gd` (class `AnimationSet`); the values of seconds and limits are adjustable.

Table A. Hero. The first stand is everywhere `idle`, where the second one is not listed.

| `activity` | Second pillar | Walking. | Overlay and variations | Corrections, anchor |
|---|---|---|---|---|
| `idle` | — | — | Variations: `look_around`, `search_pockets`, `stretch`, `yawn` | carry-on |
| `walk` | — | `walk`; `injured_walk` if `hero.hp < hero.max_hp / 2` | — | carry-on |
| `run` | — | `run` | — | — |
| `combat` | `aim` with `avatar.ranged_weapon` | — | round receptions (table D) | shield-carrying |
| `hunt` | — | — | `scan_horizon` cycle | — |
| `chest` | — | `walk` in phase `return` | `inspect` in action `distract` | — |
| `pray` | `kneel_pray` | — | — | anchor: point of prayer |
| `sleep` | `sleep` | — | — | anchor: bed `tavern_upper` |
| `recover` | `lay`; `sit_idle` if the hospital does not have a bed | — | — | anchor: bed `hospital` |
| `drink` | `sit_idle` | — | `drink` mask "top", pause 4–7 with | anchor: seat; circle in right hand |
| `cards` | `sit_idle` | — | `cards` cycle, mask "up" | anchor |
| `talk` | `sit_idle` at the table | — | `talk_a` or `talk_b` by seed; once in 6–10 with gesture `laugh`, `agree`, `no`, `shrug` | anchor, if seated |
| `listen` | `sit_idle` at the table | — | 6–10 with `agree`, `no`, `shrug` | anchor, if seated |

Table B. Adventurers. Satellite`party`): `combat`, `walk`, `sit` and assistance in the round (table D) `performance.assistance`; into `sit` play `look_around` with a top mask, and `search_pockets`. Single trick and guest of the world - table A whole plus `pray` (prayer for piety). Background combat (`fighting` ): once-in 1,5 classwise `cast` ,healer `heal` knight `slash` Hunter and crook `shoot`.

Table C. NPC: motion → clip, props and station.

| `activity` | clip | species | Props |
|---|---|---|---|
| `hammer` | `hammer` cycle; every fourth cycle is replaced by `inspect` | overlay | jackhammer |
| `chop` | `hammer` at 0,7 speed | overlay | right-hander |
| `sweep` | `sweep` | overlay | rag-broom |
| `tend_bar` | `bartend` | overlay | right-handed |
| `write` | indoors - `write` or `type` rack; on the street - overlay `write` mask "up" at the office | pillar | pen in the right hand; a book on a desk or counter |
| `pull` | `pull` | overlay | rope |
| `point` | `point`, repeat each 4 with | overlay | — |
| `scan` | `scan_horizon` | overlay | — |
| `salute` | `salute`, repeat each 6 with | overlay | — |
| `wave` | `wave` | overlay | right-handed |
| `beckon` | `beckon`, repeat each 4 with | overlay | — |
| `dig` | `dig` | overlay | scapula |
| `harvest` | `harvest` | overlay | basket |
| `pet` | `pet` | overlay | — |
| `inspect` | `inspect`, repeat each 4 with | overlay | bandage |
| `drill` | `slash` times in 1,5 with `point` pause between series | overlay | right-handed |
| `serve` | in motion `carry_walk`; at stop `idle`; after a full circle of the route - `bartend` at the first point 6 with | gait, stand, overlay | tray (existing) |
| `social` | `idle` or `sit_idle` at the table; in the phase of the tick `drink` or `talk_a` | — | cup |
| `cower` | `startle` cycles to the `attacked → flee` window | overlay | — |
| `pray` | `kneel_pray` | support-post | anchor: point of prayer |

Stations (`STATIONS` in `animation_set.gd`): for each NPC offset from the `npc_position()` point, rotation and support of the rope; the default values are today (`rotation.y = 0.36` in `guard`, otherwise `−0,16`, `view.gd:634`), the exact ones are selected in a live client.

Table D. Battle Rounds (hero, satellites, background).

| Round action | Conditions | clip |
|---|---|---|
| `attack` | weapons in hand; `slash` and `slash_alt` alternate by seed | `slash` |
| `attack` | `main_hand` is empty. | `punch` |
| `strike` | — | `strike_down` |
| `magic` | — | `cast` |
| `shoot`, `assist_shoot`, `assist_hunt`, `attack` with long-range weapons | — | `shoot` |
| `defend`, `assist_guard` | — | `guard` by round length |
| `potion` | — | `drink` |
| `first_aid`, `assist_heal` | — | `heal` |
| `distract` | — | `inspect` |
| `flee` | — | `startle` |

Table E. Transition times, seconds.

| Transition | Time. |
|---|---|
| walk | 0,25 |
| support post: entrance/exit | 0,45 / 0,35 |
| `aim` arrow | 0,25 |
| overlay cycle: entry/exit | 0,20 / 0,30 |
| reception | 0,06 / 0,18 |
| variation: input/exit | 0,40 / 0,40 |

Weight changes linearly from 0 to 1 during the transition. Downtime Variations: Next through random 8–18 with seed character (`hash` his id), `yawn` at night twice as often; variations do not play in combat, in the support post except for `sit_idle` and while the overlay is occupied. Variations in different characters are not synchronized - this is the client's choice.

### 12. Pelvic anchors: landing, bed, prayer
The sitting and recumbent clips lower the pelvis to the height of the chair from the source, and in the game the chairs are their own. Packer writes in the meta clip `anchor` - the average displacement of the pelvis over the range of the anchor.
`offset = support − character_position − (anchor.x, 0, anchor.z) · scale + UP · (support_height − (rest_hips.y + anchor.y) · scale)`,
where `rest_hips` is the rest-height of the pelvis of this body, `scale` is the scale of the model, and the shift is fed through `HeroAvatar.present()`, as it is today (`sit_at_table`, `hero_avatar.gd:418`): the ring and the route remain on the ground.
- Seat: `SEAT_HIPS_HEIGHT = 0,635` is today's height (`male` 0,519 × 1,82 minus 0,31), one for the tavern stool and guild bench.
- Bed: `BEDS` table in `godot/town.gd` — mattress point and turn for `tavern_upper` (today's constant from `view.gd:1675`), `hospital` and `house_1…4`; coordinates performer shoots in a live client. Sleep on the back is guided by the rotation from the table plus `SLEEP_YAW_OFFSET` (tuned, start 0°).
- Prayer: vertical shift zero - the clip itself puts his knees on the floor; the character stays where he stands.
- The NPC without a bed in a room (`house_*`) on the `sleep` is hidden: he will not sleep standing up.

### 13. NPC prop
`godot/assets/npc_props.gd` (`NpcProps` ) attaches objects to the character in three ways: in the hand (`hold` , palm nest `meshy.hand_sockets` ), in place (`place` , point and turn at the station), "rope" (`link` , between the two palms and the support, each frame is recalculated according to the position of the hands. Model stubs are assembled from primitives and ready-made forms `equipment_visuals.gd` (`hammer`, `axe`, `basket`); identifiers are stable: `hammer`, `axe`, `shovel`, `chisel`, `flag`, `rope`, `mooring_pole`, `ledger`, `quill`, `lectern`, `mug`, `cloth`, `broom`, `bandage`, `training_weapon`, `tray`. Designer of things change `gear-constructor` (`openspec/changes/gear-constructor/` ) replaces the bodies of the plugs, without touching the id and the means of attachment; The plugs are in place until it's ready. The grip closes with blend forms `GripL`/`GripR` like today.

### 14. Flag and rollback
- The server gives `/api/view` a field `animation`: `legacy` or `mixamo`; the value is the environment variable `HERO_REMOTE_ANIMATION`, the default constant `ANIMATION_DEFAULT = "legacy"` (`hero_remote/session.py`, next to `CLIENT_VERSION`). The incorrect value is `legacy` and the log entry.
- `play.js` (`start()`) prior to the scene loading, puts the choice in `window.heroRemoteAnimation`: the `?animation=legacy|mixamo` address parameter is more important than the `/api/view` field (compared to one stand); the scene reads it in `_ready()` (not in the web — the `--animation=` argument). The static `HeroAvatar.ANIMATION` mode is visible to all scenes on `HeroAvatar`.
- Both paths live in the same assembly. Nothing changes in `legacy`; in `mixamo`, if there is no library or catalog body, the character stays on the old writer (spare path).
- Recoil: on the stand `HERO_REMOTE_ANIMATION=legacy` and restart the server - without reassembly; on the branch - `git revert` changes.
- After receiving `ANIMATION_DEFAULT` switches to `mixamo`, `CLIENT_VERSION` gets the next free number, and the old writer stays in the code until the `combat-presentation` changes.

### 15. Frame budget and measurement protocol
- Control Scene: The `?animation=bench` address parameter (or `bench-legacy` for counting) collects the map as usual, then puts the hero, four satellites and 20 NPC grid 5 × 5 in front of the camera square, all visible; half goes in place at the speed of 1,5 m / s, the rest play working overlays, two sit, one lies; the hero fight round repeats every `ROUND_TIME`. The camera is stationary, shadows as in the game square.
- Numbers: `Performance.get_monitor(Performance.TIME_PROCESS)` plus `RenderingServer.get_frame_setup_time_cpu()`, average per 600 frames after 120 frames of heating, in milliseconds with two characters; next to frame rate.
- Protocol: web-assembly stand, one browser with hardware acceleration, window 1280 × 800; alternation `legacy`, `mixamo`, `legacy`, `mixamo`, `legacy`, `mixamo`; Take the median of three runs of each mode; medianization `mixamo` above `legacy` nothing more 1,5 miss; the frequency of the frames is not lower than in `legacy`. The performer puts both numbers into the task.
- The `?animation=bench` game page opens the booth to the full size of the window. Mixamo and Legacy buttons reload the same area and 25 characters. To reproduce the original data, run `python3 tools/build_animation_bench_fixture.py` from the root of the repository.
- Native testing uses `godot --path godot --resolution 1280x800 -- --animation=bench --animation-bench-quit` same challenge with `bench-legacy`. Stand fixes buffer 1280 × 800 and it scales it up to the size of the window. In the line `ANIMATION_BENCH_RESULT` recorded buffer size, rendering method, process time, preparation time and frame rate. For comparison, take the series with `target_valid: true` and the same rendering method. Launch with `--headless` checks the composition of the scene and the counting.
- If the growth is greater than 1,5 ms: characters further than 14 m from the camera focus (configurable) are updated through a frame with doubled `delta`; remeasure. Budget does not rise.

### 16. Acceptance – checklist of fitting room in a live client
List of changes `equipment-fit` (stand, step, attack, strike, magic, shot, defense, conversation, potion, flight, sitting at the table, prayer) - checklist mixer. The dressing room scenes are not used or changed. For sustainable personnel, the address parameter `?pose=<action>` he holds one overlay or stand through the same mixer. Screenshots are attached to the task: twelve poses; natural states (gait, real battle, conversation, tavern, temple); each 20 NPCs in the workplace; body `female`, `male-slim`, `male-fuller`, `female-slim`, `female-fuller` stand up, walk and sit down; Clothing (mantles, plate sleeves) in new poses; grips (sword, two-handed axe, bow, staff, shield, roller); Tavern stool, guild bench, bed, altar; pair `legacy`/`mixamo` single-chamber; frame-card; library size and growth `index.pck`; A page without a 3D scene draws 2D as before.

### 17. Capture defects - diagnosis and correction (as noted by Sergey 2026-11-30)
Two defects in the implemented mixer: “characters hold a weapon with their fingers turned in the opposite direction” and “two-handed (for example, pitchforks) are worn in front of them, stretching both arms as if they were offering to take it.”

**Fingers.** `HAND_ROLL = 1.10` (`godot/assets/animation_set.gd:143` ) applies to the bones of the hands, each frame unconditionally: `apply_mix()` the turn of the hand is multiplied by the roll.`godot/assets/meshy_hero.gd:292-294`). Crane is designed for hands standing freely along the body in the A-pose (palms inward). When the hero holds the object, the brush is already unfolded with a pose or clip, and the repeated rolling of the palm past the object: the handle is on the back side of the hand, and the fingers, squeezing correctly, look “turned” from the weapon. The second reason is the inflection of form: for the axe `curl = 1.38` (`godot/assets/hero_avatar.gd:325` (a) shapes `GripR/GripL` squashed up to a closed fist with 1,0; Above one, the shape extrapolates the fingers through the palm of your hand. Correction:

- the roll of the hand is applied only to the free hand; when occupied (object, two-handed, tray, communication) the roll is not applied, but is compensated by the socket turning - the socket has its own correction `grip_roll`, selected in the fitting room once per profile and stored by the landing file;
- `curl` is limited to the range [0, 1; the tight grip of the axe is not a number greater than one, but a value of 1,0 with a slightly displaced socket.

**Two-handed carry.** Procedural posture `two_handed_pose()` (`godot/assets/animation_set.gd:160-168`) extends the arms: z = ±0,66(wide) and x ≈ −0,81 (19forward-down) - hands in front of the chest at shoulder width, arms almost straight. Then `_align_two_handed_weapon()` (“`godot/assets/hero_avatar.gd:295-304`”) directs the weapon along the line between the two nests: in this position, the line is horizontal and point-to-to-handed in front of your chest - “take”

- the source of the direction is the weapon itself, not the posture of the hands: the weapon stands in the right nest with its local +Y, as a one-handed one; the left hand is brought to the shaft by a grip point on 0,35–0, 45 m below the right along the pole (two-tier IK elbow, the same as the landings);
- Carrier - diagonal: heel of the pole at the thigh, head up and forward past the shoulder, elbows bent, hands one under the other; braid and pitchfork when walking - pointing back and up, forward - in battle;
- The procedural posture remains reserved for `legacy`; in the main mode of the hand leads the clip of a two-handed rack from the library (`2hand_idle` clip set), the amendment only twists the left hand to the grip point.

## Risks / Trade-offs
- The library may not fit into the 1,0 MB from the first time: the order of reduction is set, the final clips (conversations, work) are cut first.
- `Animation.compress()` in Godot 4.6.3 can give artifacts of mixing: then the compression is turned off, the budget is reached by trimming; `check_animation_library.gd` check compares the pose before and after the compression.
- The length of the lower leg and the angles of the feet of the body vary to 20 %: correction in rest-positions is accurate for turns, but the position of the hands relative to the body in different bodies is different - hand-to-face gestures are checked live on all six bodies (the conclusion of the 4 sample).
- The pelvis and head move for the first time: rigidly tied clothing (`_shape_body`, `catalog_hero.gd:135`) and the chain at the gate can touch; checked in acceptance.
- The NPC working phases on the server tick are tied to the 0,25 tact with: the phase change is seen as an instantaneous overlay change smoothed by the transition time.
- Downtime variations and gestures are not synchronized between viewers: two players see different swings of the same NPC.
- Performance on the web depends on the browser: the protocol fixes the browser and the window, the numbers are comparable only between themselves.
- While `gear-constructor` is not ready, NPCs work with primitives instead of props.
- The `?animation=bench` metering stand is the debugging code in the game scene; it is turned on only by the address parameter.

## Default-accepted (controversial)
- The mixing mechanism is `AnimationTree`; the backup is manually selected tracks.
- Tracks are stored by local body turns `male`; The rest of the body is recovering in rest-poses. Reason: Budget 1,0 MB and body difference.
- Key compression and thinning - `Animation.optimize()` and `Animation.compress()` with standard arguments; `optimize` with angle error 0,0087 is glad (0,5°).
- `activity` is a derivative field without state and without tests (not a critical path); the list is closed and has 34 values with selected names.
- The phase of working movements is 24 with, shift by `crc32(id)`; `harbor_master` has three movements, the others have one or two.
- The speaker at the table changes each 6 with a lexicographic order of identifiers.
- `hunt` is on: the hero looks out at the hunting place between fights.
- Flag: `HERO_REMOTE_ANIMATION`, default `legacy` before acceptance; `?animation=` address parameter is more important.
- `HAND_ROLL = 1,10` is glad, `SEAT_HIPS_HEIGHT = 0,635`, `SLEEP_YAW_OFFSET = 0°`: starting from today's values, confirmed by the eyes.
- Transition times, variation intervals (8–18 c), gestures (6–10 c), single movement repetitions, `WORK_PHASE_TICKS = 96`, background combat period 1,5 c, step speed limits 0,7–1, 6 are customizable values with these starts.
- NPC on `sleep` bedless in room hidden; `recover` bedless - `sit_idle`. `house_1…4` and `hospital` beds are filmed in live client.
- Street residents: `errand`, clips on speed unchanged in `street_life.gd`.
- Waiters: After the full route lap, 6 with `bartend` at the first point.
- Reactions to hit, fall, rise, dance are outside v1.
- Props to the designer of things - stubs; the body of stubs will replace `gear-constructor`.
- The debugging parameters of `?pose=` and `?animation=bench` remain in the scene after release.
- Tests are not written: the server part is a derivative field; verification is a headless script and in a live client.
- `CLIENT_VERSION` is increased by the next free number in the release phase.
