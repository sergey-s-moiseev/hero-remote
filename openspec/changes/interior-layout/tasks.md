# Spacious interiors - challenges

## 1. Plan for the village
- [x] 1.1 `hero_remote/terrain.py`: new `TOWN_BUILDINGS` and `TOWN_VISITS` by design.md (solutions 1, 5); `STREET_LOOPS`, `ROADS`, props and watch posts are overlaid; between buildings at least 4 m.
- [x] 1.2 `hero_remote/campaign_map.py`: coordinates of places and edges according to the new plan; router works; ids of places do not change.

## 2. Interiors
- [ ] 2.1 `godot/town.gd`: partitions with doorways, stairs, railings, furniture and marked points according to the design.md tables; capacity in `rooms`.
- [ ] 2.2 Walking graph of each interior and movement of models through the door assemblies (`godot/view.gd`, `godot/street_life.gd`).
- [ ] 2.3 Personal space: taking up points by seed, distance to the hero 1,5 m, passage 0,6 m; landing of the hero and satellites at a separate table.
- [x] 2.4 First person: Camera collision with walls and partitions, passable openings; ceiling is hidden only from the surveillance camera.

## 3. Capacity and public
- [x] 3.1 The capacity fact for the simple brain NPC: who does not fit in the tavern – goes to the guild, on the benches of the arena or home (with a change of `npc-life`).

## 4. Acceptance
- [x] 4.1 Tests depending on the plan and routes are re-exposed after measurements; new tests for the critical path: between buildings ≥ 4 m, the router is connected, the capacity corresponds to the table.
- [ ] 4.2 On the stand: an evening in a tavern with twenty characters - everyone is sitting or standing at points, no one is encircling the hero; upstairs three rooms; a house with a common room and bedroom; hospital with a ward; the settlement - solid walls, doors are passable; the village plan on top. The measurement of the frame in a filled tavern (+0,5 ms to the former). Attach recording and footage.
- [ ] 4.3 Three ImageGen tasks added to `surfaces-and-biomes/references/imagegen-textures.md`
- [ ] 4.4 `openspec validate interior-layout --strict`, full unittest, lean-review by diff.

Exit Criterion: Strict check passes; unittest passes; 4.2 record and measurement is attached.
