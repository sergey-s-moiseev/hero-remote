# Combat: sets of movements, spells and effects - tasks

## 1. server
- [ ] 1.1 `hero_remote/world.py`: `ENEMY_MOVESETS` table by design.md (2 solution); `round_resolved.details` field `movesets`, `spell`, `care` (1 solution).The throw subject is selected by the combat `rng` of the world from the `projectile` list of content.
- [ ] 1.2 `hero_remote/campaign.py`: a set of hero and satellite movements from the visual dictionary of the wearable (without weapons `blunt`), facts for `assist_spell`, `assist_heal`.
- [ ] 1.3 Narrator: `spell.object` and `movesets` are transmitted by the facts of the round scene.
- [ ] 1.4 Critical path tests: a set of movements for each item in the catalog and each type of enemy, a reproducible subject of a throw on the seed, the composition of the event payload.

## 2. Clips.
- [ ] 2.1 To replenish the animation library with clips: six clips of reactions and falls (design.md, solution) 5 ), five winning (`Victory_Idle`, `Victory_Idle_3`, `Cheering_2`, `Wiping_Sweat`, `Inspecting` ) and “Seeing out” (`Standing_Taunt_Chest_Thump` through `tools/bake_animation.py`; Contacts marked on contact lists; add these clips in lines in `openspec/changes/animation-library/references/clip-set.md`.

## 3. Effects.
- [ ] 3.0 `tools/build_fx_atlas.py`: 512×512 atlas of nine bands, ≤ 0,5 MB (eighth band - splash drops and blots, ninth - flash star).
- [ ] 3.0a `godot/combat_fx.gd`: flash model on hit (pulse glow 80 ms) and the star at the point of impact; spray and blots on enemy groups; switch "Blood" (design.md, solution 12).
- [ ] 3.0b `hero_remote/campaign.py`: A `victory_act` event with the name of a gesture is a fact for the narrator and memory (solution 10).
- [ ] 3.2 `godot/combat_fx.gd`: an effect table from design.md (4 solution) - arcs, rings, clouds, flashes, plume, bandage tape, state icons; without GPU particles.
- [ ] 3.3 `godot/actor_performance.gd`: contact points on sets, sequence of spell and bandaging, damage display at the time of hit (solution 3).
- [ ] 3.4 `godot/view.gd`: flying household item from the designer's models (to the ready - stub), plume, camera shake, taking into account the switch.
- [ ] 3.5 `godot/encounter_model.gd`: sets of enemies set contact and effect; enemies on the skeleton of the character play `hit_*`, `death_*`, `get_up`; display table `ENEMY_EXITS` - defeat, flight of the hero, the break of the battle - by design.md (solution 11); the opponent model remains until the end of the last blow (solution 9).
- [ ] 3.6 Victory gesture: selection by features, delay display to 2,2 with a server position catch and a cliff (solution 10).
- [ ] 3.7 Telegraphs of the guard, boar and facial expressions by `hero-remote-mvp` (`visual-direction`, `world-content`, `simulation-runtime`) on the general library of effects.

## 4. Sound.
- [ ] 4.1 `tools/build_audio_assets.py`: eight new design.md effects (6 solution), files in `hero_remote/static/effects/`.
- [ ] 4.2 Volume Rule of NPC working loops: radius 6 m, −18 dB, no more than two, only in the daytime.

## 5. Interface.
- [ ] 5.1 Less Motion Switch next to the sound sliders in the game settings (`hero_remote/static/index.html`, `play.js`, `play.css`), save in the browser (7 solution).
- [ ] 5.2 mode: a round string with the facts "thrown ...", "banding", "barrier" (solution 8).

## 6. Admission and budget
- [ ] 6.1 Measurement before and after on the web-assembly: control scene - squad, 20 NPC, battle in the Archive; frame time increases no more than 1,5 MS, drawing calls in combat no more than 12, atlas ≤ 0,5 MB.
- [ ] 6.2 On the stand: the magician throws three different objects in a row; the healer bandages; each of the eight sets strikes; a barrier; flight; a potion; a reaction to hit; the fall of the hero and enemy; icons of burning, recovery, curse and blessing; switch in both positions; 2D mode. Attach footage.
- [ ] 6.2a Last Strike: The enemy stays until contact and fall; the hero shows a victory gesture (check the vain, greedy and ordinary); the hero leaves, runs away, the fight is cut off - displays on a table for each group of enemies; flashes and splashes upon hit, "Blood" in both positions. 60 recording seconds of battle with three different enemies; telegraphs of the guard, boar and facial expressions. Attach recording and footage.
- [ ] 6.3 `openspec validate combat-presentation --strict`, full unittest, lean-review by diff.

Exit criteria: Strict check passes; unittest passes; budgets from 6.1 are met; frames of all 6.2 items are attached.
