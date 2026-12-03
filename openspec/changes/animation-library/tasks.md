# Animation Library - Tasks

Blender and Godot run one at a time and not in parallel with other agents ([README](../README.md), 8 rule). All three-dimensional is accepted only in a live Godot client on the stand; offline renders are not considered proof. Screenshots and tables are put into the task.

## 1. Bake and library
- [ ] 1.1 Move the table [clip-set.md](references/clip-set.md) into `tools/animation_clips.tsv` : columns `id`, `source`, `start`, `end`, `loop`, `moving`, `mask`, `contact_frame`, `ground`, `anchor_from`, `anchor_to`, `alternates`, `purpose`.
- [ ] 1.2 `tools/bake_animation.py`: import FBX, tables `SOURCE`, `ALIGN`, `ORDER` and formulas from `references/retarget_probe.py`, trimming, alignment of A-pose → T-pose, scale on the leg; parameters `--body --clips --clip-set --out --ids --frames`.
- [ ] 1.3 "In place": linear pelvic shift, rotation around the vertical to 35°, recording `distance` and `travel`; vertical pelvic stroke remains.
- [ ] 1.4 Resampling in 24 fps: cycle without repeating the last frame, single clip with the final pose; JSON `<id>.json` and `index.json` with metadata (`contact`, `anchor`).
- [ ] 1.5 Contact List `sheets/<id>.png`: eight frames in three quarters, for cycles the first and next behind the last frame next to each other.
- [ ] 1.6 Failures with the code 2 and the name of the clip: no FBX, no skeleton, no bone, range outside the clip, the cycle gap is greater than 8°, the body below the ground is larger than 2 cm (except `ground`), the jump is greater than 900° / s, the quaternion is not normalized.
- [ ] 1.7 Burn all clips and alternate candidates, view each sheet, select a source for each id, put contact footage at combat clips, narrow the ranges; put status in `clip-set.md`.
- [ ] 1.8 `tools/pack_animation_library.gd`: reference `male.glb`, translation to local turns, one hemisphere, `optimize`, `compress`, meta clip, single `AnimationLibrary` in `godot/assets/animations/animation_library.res`.
- [ ] 1.9 Budget check in packer: 1 exit code and table "clip → bytes" at a size larger than 1 048 576; shorten in order from `clip-set.md`.
- [ ] 1.10 `tools/build_animation_library.sh`: catalog (if not) → baker → packer → check.
- [ ] 1.11 `tools/check_animation_library.gd`: 15 + 1 track, length and cycle over the clip set, contact window; identity on `male`; world rotation of each bone on the five remaining bodies after correction differs from `D · R0` no more than 0,5°; posture before and after `compress()` coincides within the angular error.
- [ ] 1.12 Measure the growth of `index.pck` after export with and without library; number in task.

## 2. Server: `activity` and flag
- [ ] 2.1 `hero_remote/activities.py`: `ACTIVITIES` (34 values), `NPC_WORK`, `WORK_PHASE_TICKS = 96`, `TALK_TURN_TICKS = 24`, `hero_activity()`, `party_activity()`, `npc_activity()`.
- [ ] 2.2 `hero_remote/campaign.py`: `activity` in `snapshot()`, `npcs[i].activity` in `_npc_snapshot()`, `party[i].activity` and `guild_adventurers[i].activity` in `_adventurer()`.
- [ ] 2.3 `hero_remote/shared_world.py`: `activity` in `public_presence()`; `hero_remote/actor_appearance.py`: `activity: errand` in `street_looks()`.
- [ ] 2.4 Photos: Read the saved world through `SessionStore.read()` and check that each `activity` is on the list, and priorities give the expected values (fight, prayer, rest, path, feast) - run, without a test.
- [ ] 2.5 Flag: `ANIMATION_DEFAULT` in `hero_remote/session.py`, `HERO_REMOTE_ANIMATION` variable, `animation` field in `/api/view` (`hero_remote/game_server.py`, `view`); incorrect value → `legacy` and log entry.

## 3. Client: Flag and mixer
- [ ] 3.1 Flag: `HeroAvatar.ANIMATION` static mode, reading `window.parent.heroRemoteAnimation` in `view.gd` `_ready()` and `--animation` argument off the web; `play.js`: `?animation=` is more important than the `/api/view` field, the value is placed before the scene loads.
- [ ] 3.2 `godot/assets/animation_set.gd`: Tables A–E from [design.md](design.md), constants of corrections, stations, anchors.
- [ ] 3.3 `godot/assets/pose_mixer.gd`: `AnimationTree` in manual mode, tree "second stand → gait → variation → overlays", mask filters "top", overlay priority, transition times.
- [ ] 3.4 Amendments: rest posture on the body (`E(b)`), displacement of the hands `HAND_ROLL`, replacement from constants (`shield`, `bow`, `two-handed`, `tray`) with weights.
- [ ] 3.5 `godot/assets/meshy_hero.gd`: Connecting the `mix` section to the `catalog.animation`, creating a mixer, `apply_mix()`, the common tail of the `pose()` (palm nest and the attachment of prototype body nodes) in a separate function.
- [ ] 3.6 `godot/assets/hero_avatar.gd` : `mixamo` into `animate()` (Same Semantics of Activity Launch by `elapsed`), `_process()`, `set_activity()`, `hold_prop()`, `place_prop()`, `link_prop()`, `clear_props()`, `set_anchor()`, `pose_for_preview()`; old-school `sit_at_table`, `card_game_pose`, `prayer_pose`, `carry_tray` called only in `legacy`.
- [ ] 3.7 Step to beat: `distance` from meta → `walk_rate` from the limits.
- [ ] 3.8 `godot/actor_performance.gd`: Speaker's accent and tilts are only in `legacy`; the punch and round damage remain in both modes.

## 4. Client: Status
- [ ] 4.1 Hero: `apply_snapshot()` transmits `activity` to the avatar; sleep, prayer, feast, cards, chest, recovery - Table A; debugging parameter `?pose=`.
- [ ] 4.2 Combat: `performance.hero_action` and `performance.assistance` (Table D), `aim` stand, background single adventurer fights, `cower` at NPC.
- [ ] 4.3 Conversation: Overlay on the speaker from `performance.talker`, gestures of the listener and the speaker by seed.
- [ ] 4.4 Adventurers: squad, waiting in the guild, single antics, guests of the world - Table B.
- [ ] 4.5 NPC: `position_npcs()` remembers `activity`; `render_tick` phase C table loops; `STATIONS` table; disable `rotation.z` swing in `mixamo`.
- [ ] 4.6 `godot/town.gd`: table `BEDS` (`tavern_upper`, `hospital`, `house_1…4`), coordinates to remove in a live client; `sleep` without a bed - hide, `recover` without a bed - `sit_idle`.
- [ ] 4.7 Prop: `godot/assets/npc_props.gd` (`hold`, `place`, `link`), plugs with id from the 13 solution, rope between the palms and the support.
- [ ] 4.8 Waiters: After the route lap of 6 with `bartend` at the first point (`_update_table_service()`).
- [ ] 4.9 Street residents: check that the `street_life.gd` is unchanged and goes to the `walk`/`idle` in speed.

## 5. Reception in a live client
- [ ] 5.1 Twelve postures checklist through `?pose=` : stand, step, attack, strike, magic, shot, defense, conversation, potion, flight, sitting at the table, prayer - in a screenshot.
- [ ] 5.2 Natural states: hero’s gait, real fight at least three rounds, conversation at the NPC, overnight stay in the tavern, prayer in the temple.
- [ ] 5.3 Each of the 20 NPCs in the workplace in two phases – 20 screenshots with captions; correct `STATIONS`.
- [ ] 5.4 Bodies `female`, `male-slim`, `male-fuller`, `female-slim`, `female-fuller`: stand, walk, sit; hand-to-face gestures (talking, writing, prayer) - if necessary, correct `HAND_ROLL`.
- [ ] 5.5 Clothing in new poses: the robe of a magician and a doctor (panel), plate sleeves when hit, a cloak when sitting.
- [ ] 5.6 Seizures: sword, two-handed axe, bow, staff, shield, roller-in-arm, gait and reception.
- [ ] 5.7 Planting: Tavern stool, guild bench, bed, altar - pelvis on the support, feet on the floor.
- [ ] 5.8 Single-camera `legacy`/`mixamo`: The same view.
- [ ] 5.9 Page without 3D scene: 2D mode draws as before.

## 6. Productivity
- [x] 6.1 Stand `?animation=bench` and `bench-legacy`: 5 × 5 grid of hero, four satellites and 20 NPC, round of battle on `ROUND_TIME`, signature with averages.
- [ ] 6.2 Measurement by protocol (six alternating runs, medians): table in the problem; growth is not greater than 1,5 ms.
- [ ] 6.3 If exceeded - update through the frame for characters further than 14 m and re-measure.

## 7. Release
- [x] 7.1 `ANIMATION_DEFAULT = "mixamo"`, next free `CLIENT_VERSION`, `./tools/export_web.sh`; v83, 61 clip on six bodies. Library occupies 668 KiB. Full `index.pck` occupies 147 MiB.
- [ ] 7.2 Root `README.md`: section about the animation library, reassembly `tools/build_animation_library.sh`, flag and measurement stand.
- [ ] 7.3 Complete unittest set without new tests, lean-review by diff, `openspec validate animation-library --strict`.
- [x] 7.4 Indicate delivered baked tracks and source manifest according to [Registry Replenishment Rule](../../../LICENCES.md#updating-the-register).

## 8. Clutch fix (as noted by Sergey 2026-11-30, design.md, solution 17)
- [ ] 8.1 Hand roll for free hands only: in `apply_mix()` (`godot/assets/meshy_hero.gd`) the `HAND_ROLL` roll is not applied to the occupied brush; in nests, the `grip_roll` correction appears, selected in the fitting room on the profile and stored by the landing file.
- [ ] 8.2 `curl` ranged [0, 1]; cleavage 1,0 with a displaced nest, remove `1.38` (`godot/assets/hero_avatar.gd:325`).
- [ ] 8.3 Two-handed: the direction of the weapon is its local axis from the right nest; the left hand is brought to the grip point at 0,35–0, 45 m below the right along the pole (two-tier IK); remove the orientation "in the line between the nests" in `_align_two_handed_weapon()` (`godot/assets/hero_avatar.gd:295-304`).
- [ ] 8.4 Perenoska diagonal: heel of the pole at the hip, head up and forward past the shoulder, elbows bent, hands one under the other; Spit and pitchfork when walking - pointing back and up, forward - in battle; in the main mode of the hand leads `2hand_idle`, `two_handed_pose()` remains only for `legacy`.
- [ ] 8.5 Live check: sword, dagger, axe, pitchfork, braid, axe, bow, staff, shield and roller on both profiles and three physiques -- fingers wrapped around the handle, palm not turned; two-handed in the stand, step and round of battle. Screenshots of the task.

Exit criterion: `godot/assets/animations/animation_library.res` nothing more 1 048 576 byte `tools/check_animation_library.gd` passing; in a live client on a stand with `?animation=mixamo` twelve postures of the checklist are visible, all 20 NPCs are busy with their loops with props, the hero sleeps, prays and anchors, all six bodies standing feet on the floor.; fingers wrap around the handle, the two-handed is transferred diagonally, rather than "offered"; The increase in frame time on the control scene is no more 1,5 miss; s `HERO_REMOTE_ANIMATION=legacy` the game looks like before it changes.; 2D mode works; `openspec validate animation-library --strict` and unittest pass.
