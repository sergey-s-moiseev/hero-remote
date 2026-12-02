# The life of NPCs is a challenge

## 1. Simple brain.
- [x] 1.1 `hero_remote/npc_brain.py`: `decide()` by design.md (1–3 solutions): schedule table, needs, role, weather, visitor, deterministic evening selection.
- [x] 1.2 `campaign.py`: `_npc_routines()` is replaced by a simple brain call; `npc_jobs` is replaced by `activity`; needs are maintained.
- [x] 1.3 Walk crossings (4 solution): `walk` with `from`, `to` and progress; `_npc_at_office()` is false en route.

## 2. Residents
- [x] 2.1 `VILLAGERS` (5 solution): ten inhabitants, appearance via `street_looks`, same brain with the role of `villager`.
- [x] 2.2 Photo: `activity` for NPC and `extras` for residents.

## 3. Client
- [x] 3.1 `godot/view.gd`, `godot/town.gd`: NPC by `activity` – work, break, lunch, tavern (landing at free tables), house, sleep on the bed, patrol; walking along the crossing route.
- [x] 3.2 `godot/street_life.gd`: Residents are led by server positions; animals are led by the facts of the image (solution 6).
- [x] 3.3 Residents' Replicas: sixteen author's lines, showing when passing the hero near the limit.

## 4. Tests and acceptances
- [x] 4.1 Critical Track Tests: Timetable for each role, evening selection determinism, weather response, false `_npc_at_office()` en route, image size.
- [ ] 4.2 Counters: the distribution of classes by the hour; calls to the provider on a routine - zero.
- [ ] 4.3 On the stand: day - the blacksmith knits, the clerk writes; evening - sociable in the tavern, service at the counter; night - the village sleeps, the watchman patrols; rain - breaks at home; residents walk and talk; the cat sleeps on the porch. Apply footage.
- [ ] 4.4 `openspec validate npc-life --strict`, full unittest, lean-review by diff.

Exit Criterion: Strict check passes; unittest passes; routine calls are zero; 4.3 frames are attached.
