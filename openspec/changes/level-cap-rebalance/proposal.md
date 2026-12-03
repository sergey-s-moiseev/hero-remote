# Balance under the ceiling 60: curve, dung and errands

## Why
The level ceiling has become 60 ([gear-expansion](../gear-expansion/proposal.md) ) and the world is designed to be on the previous curve ×1,5 without a ceiling: 29→30 worth 3,4 millions of experience with the best repeatable assignment in 78 experience - the fortress is almost unattainable, the strip 25–30 hollow, higher 50 no content. Danzhi is scattered around the edges: cellar without a level, Archive 5–25 fortress 30–50. Sergey: you need to balance the current dunges and quests under the cap 60.

Status: Speck. Approved by Sergey as 2026-11-30 direction; no implementation started. All numbers are customizable and confirmed by long runs.

## What Changes
- A piecemeal experience curve instead of ×1,5 to infinity: growth slows down at 15-m, 30-m and 45-m levels; ceiling 60.
- Dange strips: hunting 1–4, cellar 3–8, 5–25 Archive, surface 25–30 (guild board), fortress 30–60 three floors-lanes (30–40, 40–50, 50–60).
- The rewards of the errands grow with a band multiplier to ensure the stripe feeds itself; the experience for the enemy is scaled by a band.
- The rules of obsolescence: lagging behind more than a strip dange does not give either loot or experience (as now the Archive) - extends to the cellar and fortress.
- The target pace is written in stripes and checked by multi-part runs; tests depending on the curve and rewards are re-measured.

## Impact
The new capability `progression-rebalance`; leaning [guild-contract-board](../guild-contract-board/proposal.md) (non-empty board and dashes) 25+/50 + and [gear-expansion](../gear-expansion/proposal.md) (kapper) 60 "Legendary" on 50+). Touching. `hero_remote/progression.py` (`LEVEL_XP`, `MAX_HERO_LEVEL`), `hero_remote/local_quests.py` (strips, awards), `hero_remote/campaign.py` (enemies, obsolescence, errand window) `hero_remote/world.py` (experience for the enemy). Tests. `tests/test_fortress.py` and Sequence-dependent tests are oversold; None of them go off.
