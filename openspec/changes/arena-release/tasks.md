# The arena in this release - the tasks

## 1. server
- [x] 1.1 `hero_remote/arena.py`: match state (participants, round, elections, health, outcome), call right check, atomic launch with reserve of the opponent, interruption of classes when called (design.md, solutions 2–3, 6).
- [x] 1.2 Fight 1 on 1 with the usual round resolution with classes and skills of both; decisions of the hero's brain and the adventurer's brain; limit 12 rounds; stop at 1 health.
- [x] 1.3 Outcome: gold, prize thing with chances 0,15 and 0,02, trace `arena_mark` (add to the content of the designer), trust, release of the opponent, return of the hero to the guild; record in preservation and recovery after restarting on the baseline.
- [x] 1.4 Card Point `arena` near `(66, 0)`: `Place` in the safe zone, communication with nodes `(59, 3.3)` and `(71, 4.6)`, router (design.md, solution 4).
- [x] 1.5 Routes: check the right to call, call (identified by `request_id` ), match condition in picture; events `arena_called`, `arena_round`, `arena_finished`.
- [x] 1.6 Spectators: Up to twelve free NPCs and residents with `arena` occupation for the duration of the match; referee at the table without a match (5 decision) - after the `npc-life` change.
- [x] 1.7 Memory and Diary: an episode of the arena, an important memory in the hero and opponent (solution 8).
- [x] 1.8 Teleportation: match in search state, `arena_transfer_tick` via 16 ticks; each match in its own instance of the arena (the border of visibility, as in dungeons), without occupying the common ground (design.md, decisions 4a, 4b).
- [x] 1.9 Mating: someone else's challenge of the hero during the search at levels within ±3 - rivals to each other, the reserve of the adventurer is released; setting up `arena_pair_heroes`; combat of both participants by the usual solution, without contacting the provider.
- [x] 1.10 Tests on the critical path: the right to call and reasons for refusal, atomicity of write-off and repetition of the request, the choice of an opponent, the prize thing by seed (both chances), draw and round limit, match recovery, re-call at the restored prana, the map point in the router, fifty simultaneous calls without failures, pairing and disconnecting it, the invisibility of someone else's instance, zero additional calls to the provider.

## 2. Models.
- [x] 2.1 Circle models, fences, benches, table, gate and four flags are assembled in Blender and uploaded to Godot. Reception in a live client is included in 4.1.
- [x] 2.2 `godot/terrain_view.gd`, `godot/view.gd`: site assembly at `arena` point – circle, fence, four flag posts, two benches, referee table, gate; separate camera with an open view of fighters.
- [ ] 2.3 is an arena sample in a client (a separate stage, like dungeons, with the same geometry); audience-copies on the benches for the `arena` lesson; applause and laughter when hit; on the common map - an empty area with flags, the judge at the table without a match and residents in the evening.
- [x] 2.4 Teleportation effect: search ring and sparks around the hero, flash, transfer, reverse effect in the arena, sound `portal.wav`, account for "Less movement", lines in 2D (design.md, solution 4a).
- [x] 2.5 Showing battle through the submission of the battle; the inscription of the outcome; return of the camera to the guild; blocking the installation and signs during the match.

## 3. Interface.
- [x] 3.1 `index.html`, `play.css`: button `#arena` after "Occupy" in the intervention block; block width and frame do not change (solution 7).
- [x] 3.2 `play.js`: Disabling the button when the stock is less than 75 Prana, cause of inaccessibility and direct call; Rounds and outcome in the tape (2D).
- [x] 3.3 Line in `LICENCES.md` for new arena models (own, Blender).

## 4. Acceptance
- [ ] 4.1 On the stand at 1280×720 and 1920×1080: the width of the scene frame before and after the button coincides; the button is available with a stock of 75 Prana; when calling the current occupation is interrupted; the effect of teleportation at the hero and appearance in the arena; the match before winning with the prize thing (to pick up), before the defeat and to a draw; two simultaneous calls (Yi and Oy) - pairing in one copy; fifty simultaneous calls without failures; viewers come and react in the episode 3D; When the hero returns in the map; see and the 3D episode on the map.
- [ ] 4.2 Scene Measurement with twelve spectators and fight: no higher than the budget of the submission of the fight.
- [ ] 4.3 Counters: challenges, outcomes, prize-thing in rarity, average number of rounds.
- [ ] 4.4 `openspec validate arena-release --strict`, full unittest, lean-review by diff.

Exit criterion: strict check passes; unittest passes; frame width has not changed (measurement is attached); frames of all outcomes and sites are attached.
