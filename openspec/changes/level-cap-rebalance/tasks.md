# Balance under the ceiling 60 - tasks

## 1. Curve
- [x] 1.1 `hero_remote/progression.py`: `LEVEL_XP` piece with 20/30/45 fractures (×1,5 / ×1,12 / ×1,06 / ×1,03) at an annual pace (design.md, solution 1); `MAX_HERO_LEVEL = 60` (gagear-expansion problem); recalculate the threshold constants of tests.
- [x] 1.2 Test: the sum of active hours to 60-th along the curve with the band multipliers is included in ≈ 5 150 ± 25 % (model, before runs); the threshold monotonically increases; the threshold monotonically increases, on 60-m `next_level_xp` - `None`; the existing world of 60+ is limited at boot.

## 2. Stripes and enemies
- [x] 2.1 `hero_remote/local_quests.py`: `CELLAR_MIN_LEVEL = 3`, `CELLAR_MAX_LEVEL = 8`; `FORTRESS_MAX_LEVEL = 60`.
- [x] 2.2 `hero_remote/campaign.py`: The floors of the fortress as the 30–40/40–50/50–60 band. The transition requires defeating the previous guard and reaching the lower boundary of the next lane. On the third floor, there are additional elite enemies in groups. The cellar is available at the 3–8 levels. The counter affects the choice of route.
- [x] 2.3 Obsolescence: Exceeding the upper lane boundary at more than 5 levels extinguishes experience, loot and errands. The lower floors of the fortress remain passable. The third floor is accessible at 60-m.

## 3. Awards
- [x] 3.1 `hero_remote/local_quests.py`, `campaign.py`: experience and order gold band multipliers. High-level repeatable orders use the basic level formula without a premium.
- [x] 3.2 `hero_remote/world.py`: Experience for enemy and boss x band multiplier.
- [x] 3.4 The local commission award is written for the hero who gains experience and gold, the Questor is passed separately, the test checks the record and the actual raise.
- [x] 3.3 Tests check rewards, limit obsolescence, dangue stripes and the immutable ±3 offer window.

## 4. Measurement and acceptance
- [x] 4.1 Re-expose Sequence-dependent tests for new measurements; `tests/test_fortress.py` - first; no test is disabled.
- [ ] 4.2 Runs by the protocol of the solution 6: 8 seeds × strip; table of hours per level, gold and experience per hour; comparison with the goals of ±25 % and multiplier adjustment.
- [ ] 4.3 On the stand: the hero passes 1→8 without downtime; 25→30 for surface contracts without the press of the Archive; the fortress opens floors in stripes; on the 60-m experience freezes.
- [ ] 4.4 `openspec validate level-cap-rebalance --strict`, full unittest, lean-review by diff.

Exit criteria: Strict check passes; unittest passes; ±25 % band table is attached; 4.3 record is attached.

The fortress control scenario with seed 42 went through three floors and two save recovery. The key was collected by 9 636 seconds of peace, of which 7 236 seconds of daytime. In the scenario, the hero receives levels 40 and 50 after cleaning the previous floor to check access and transitions. The annual pace and win share are measured separately at 4.2.
