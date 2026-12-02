# Measurement of the living world: training and assignments - initial numbers

Taken by 2026-11-30 from the booth (PostgreSQL, `worlds`, single world: Y, 3,1 h simulation, 121 hike, median interval of the hike 52 c). Dump: `.bench/balance-research/worlds.jsonl`. This is one world - landmark, not statistics; ±25 band % is checked by runs using the design protocol, solution 6.

## Hero

| What? | Meaning |
|---|---|
| level/experience | 10/465 in L10 |
| experience | 2 759 |
| source of the hero's experience | 176 wins / 2 482 XP (90 %); guild assignments 10 / 253; training 3 / 24 |
| level-mark | L5 - 0,43 h; L8 - 1,53 h; L9 - 2,07 h; L10 - 2,4 h |
| world-hour experience | 759 / 1 082 / 774 / 144 (last hour - tavern pause) |
| enemy levels in victories | 5–9 is dominant (at hero level), the pay for victory is exactly 10 XP regardless of the level. |
| defeat | 0 for 3,1 h |
| gold | 444 earned, 0 on hand - goes to auction (59 sales) and blacksmith (91 deal) |

## Instructions

| What? | Meaning |
|---|---|
| delivered | 10 guild + 27 local for 3,1 h ≈ 12 / h; local leaders 2,7 : 1 |
| XP local assignments | 689 recorded the events of `local_quest_reward`, but the hero pool did not get: the amount of experience of the hero 2 759 = wins 2 482 + guild 253 + training 24, without local. It looks like enrollment under a foreign `actor_id` - check |
| share of orders in the hero's experience | 9 % (guild); combat - 90 % |

## Adventurers

Five on the 3,1 h: 7–8 (10 hero) levels, 36–41 trek at each; their solo awards are 2 152 XP themselves. The backlog from the hero at 2–3 level is healthy.

## Learning and AI

- Records of the hero's training: 384 for 3,1 h ≈ 124 / h; decisions in the journal 1 702 (all actors) ≈ 550 / h.
- Two-day AI booth costs: 9 028 call solutions / $0,51, 3 338 narrative / $0,37 – budgets do not limit the balance.
- The rules of origin were triggered by 204 times (`item_rule_helped`).

## Wall forecast on the current curve (×1,5, measured ~900 XP/h hero)

| Transition | The clock |
|---|---|
| 10→11 | 1,7 |
| 15→16 | 13 |
| 20→21 | 98 |
| 25→26 | 748 |
| 29→30 | 3 788 |
| 30→31 | 5 682 |

Without the piecewise curve and band multipliers, the strength and 50+ are unattainable – confirmed by numbers.

## Conclusions for balance

1. **Experience for the enemy is the main lever.** The fee is flat (10 ), so XP/h does not increase with the level itself.; Strip multipliers on enemy experience (solution) 3 ) is the main source of growth, the curve is the second.
2. **Early pace measured: 1→10 ≈ 2,4 h** is faster than my first goals; target bands recalculated from measured (solution 5).
3. **OOrders are poorly fed with experience (9 %)** - the band multipliers on the orders raise their share; at the same time check the score of local assignments to the hero (3.4 task).
4. **Adventurers catch up with the hero themselves** Their solo economy does not interfere with the balance of stripes.
5. **0** - there is no risk after balance; it is the subject of individual changes (threat, condition), not a curve.
6. **Gold leaks into the shells completely.** The gold band multipliers can be kept moderate (x)2–3,5 ), no inflation observed.
