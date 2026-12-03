# Village name - tasks

## 1. constant
- [ ] 1.1 Create `hero_remote/settlement.py` with fields from design.md (1 solution), without importing from the rest of the game.

## 2. Texts
- [ ] 2.1 Replace the lines in the table design.md (solution 2): `hero_remote/static/index.html`, `hero_remote/narrative.py`, `hero_remote/campaign_map.py`, `hero_remote/local_quests.py`. Collect the diary line from `settlement.ACCUSATIVE`.
- [ ] 2.2 Check by search that in `hero_remote/static/*.html`, `hero_remote/*.py` there is no “city”, “city-” where we are talking about the settlement; the allowed residues are the names of institutions from design.md (3 solution) and service identifiers (4 solution).

## 3. The Narrator
- [ ] 3.1 Transmit the name and type of settlement to the context of the narrator where he gets the scene; the origin of the name in the context do not add.

## 4. Tests and documentation
- [ ] 4.1 Find in `tests/` comparisons with old lines and update expectations; The full unittest set is going through.
- [ ] 4.2 Update the references to the start settlement in the `README.md` repository (re-read the file before editing: it is edited in a parallel session).

## 5. Live check.
- [ ] 5.1 On the stand: the hero creation page shows "Enter Orakulovo"; after the hero returns in the diary "The hero returned to Orakulovo"; on the map you can see "Fork beyond Orakulov"; in the magazine - updated errands. attach footage.

Exit Criterion: `openspec validate village-name --strict` passes; texts for the player do not call the settlement a city, except for the names of institutions; unittest passes; stand footage is attached.
