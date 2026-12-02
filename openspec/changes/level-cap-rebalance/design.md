# Balance under the ceiling 60 - design

## Context
Threshold `40 × 1,5^(L−1)` (`hero_remote/progression.py:26`); ceiling 60 (gear-expansion). Stripes: cellar - mini-dunge without a level`SURFACE_HUNTS_BEFORE_CELLAR = 3` opens, Archives 5–25 (`local_quests.py:72-73` ), fortress 30–50 (`:384-385` ) with a key for five assignments; higher 25 guild emptying, higher 50 no content. Awards: `22 + level` experience `8 + level // 2` gold on errands (`:303` window ±3 (`QUEST_LEVEL_WINDOW`); experience 10/50 it doesn't depend on the lane. Obsolescence: the dangue above the strip does not give rewards.`_outleveled` ) is only available for the Archives and the Fortress. Memory Memory: Long, multi-degree runs, not single ones.

## Goals / Non-Goals
Goals:
- Each 1–60 level is attainable in a reasonable active time, without walls.
- Stripes lie in a row: hunting → cellar → Archive → surface → fortress to 60;
- The rewards of the stripe feed their stripe; the obsolete is not farmed.

Non-Goals:
- new danges and new types of enemies – only bands and numbers of existing ones.
- Changes in the rules of victory, health and damage in battle
- manual editing of each order - formula and multipliers.

## Decisions

### 1. The Piece Curve of Experience: A Cap for a Year of the World
The target comes from Sergey’s 2026-11-30 decision that reaching the cap should take about a year. The measured 64.5 hours is too short for a zero-player RPG where the hero is often unwatched. The world runs on the server even without an open tab. The hero spends about 70% of that time adventuring (121 expeditions in 3.1 hours, with night taking a quarter of each day). A continuously running year is about 8,760 world hours, or roughly 6,100 active hero hours. The threshold from level L to L + 1 is `ceil(40 × k(L))`.

| Segment | Threshold rise | Active hours | Share of the year |
|---|---|---|---|
| 1–9 | ×1,5 | ≈ 2,5 | First days (measured) |
| 10–19 | ×1,5 | ≈ 55 | first-week |
| 20–29 | ×1,12 | ≈ 580 | ~2 of the month |
| 30–44 | ×1,06 | ≈ 1 800 | ~4,5 of the month |
| 45–59 | ×1,03 | ≈ 2 700 | ~5,5 months |
| **Itogo**| |** ≈ 5 150 active h ≈ 7 400 h world**|**≈ 10–11 months** |

Early acceleration is not touched (onboarding from measured-baseline); The teenage wall remains soft.15→16 ≈ 13 active hours - a fair week of the living world; The long tail gives flat multipliers after 20 -go. XP/h on solution multipliers 3: ~900 in the village, ~2 200 in the Archives, ~2 700 on the surface, ~3 600 in the fortress, ~4 500 repeatable 50+. Multipliers are the first guess from measurement; specified by the protocol of the decision 6. Nana 60 - Mmm. `next_level_xp` — `None`; older worlds 60 Limits when loading (task) 4.9 gear-expansion).

### 2. Dange strips

| The stripe | Place. | Enemies. | Commentary |
|---|---|---|---|
| 1–4 | squat | heroic | now |
| 3–8 | Old cellar | 3–8, at the entrance of the hero | `CELLAR_MIN/MAX` is the explicit gate instead of after three hunts. |
| 5–25 | Archives | 5–25 | changeless |
| 25–30 | surface: board contracts | heroically | 25+ from guild-contract-board, Archive Cake disabled |
| 30–40 | fortress, floor of 1 | 30–40 | key with 30 |
| 40–50 | fortress, floor of 2 | 40–50 | entrance from the 1 floor |
| 50–60 | fortress, floor of 3 | 50–60 | The elite is thicker; floor bosses are the source of the "Legendary" 50+ |

`FORTRESS_MAX_LEVEL` 50 → 60; floor = strip (`FORTRESS_ROOMS` is already numbering floors) Floors open from below, state is maintained.

### 3. Awards strip: mobs, errands and characters themselves
Measurement: experience for the enemy is flat (10 for winning any level), so the XP/h of the hero does not grow itself - the band multipliers for the experience of the enemy and the instructions of the main lever, not just the curve. For the annual pace, the experience of mobs and the experience of assignments are divorced: mobs - the base flow, errands - growing, so that the autonomous hero without a player the main source of experience remains a business, not a grind (measure: now the share of instructions 9%).

| The stripe | mob-experience | missionary experience | gold |
|---|---|---|---|
| village/surface to 25 | ×1 | ×1 | ×1 |
| cellar | ×1,2 | ×1,5 | ×1,2 |
| Archives | ×2 | ×3 | ×2 |
| surface of the 25–30 | ×2,5 | ×4 | ×2,5 |
| 30–50 | ×3 | ×5 | ×3 |
| repeatable 50+ | ×3,5 | ×6 | ×3,5 |

Quest XP is `(22 + level) × quest band multiplier`. Enemy XP is `10 × enemy band multiplier`, or 50 times the multiplier for bosses. Gold is `(8 + level // 2) × gold band multiplier`. The quest share of XP rises from 9% to about a third by the fortress. Enemy health and damage grow with the floor band and enemy level. Hero power grows through stats and equipment. Level-matched encounters target an 85–95% win rate across the in-game year. The band multiplier replaces the repeatable quest `boost` above the band. Keep the ±3 quest level window and keep the guild board populated.

### 4. Obsolescence
Dange gives no experience, no loot, no errand count when the hero is above the band at more than 5 levels (now any excess for the Archive): cellar and fortress - according to the same rules. The fortress above 60-go does not become obsolete - it ends with the cap.

### 5. Target pace: year to cap (±25 bands %)
Countdown from the measured acceleration segment (1→10 ≈ 2,4 h) and the share of the year from the solution 1. The clock is the active hero clock; the calendar - with the server always on, with a few hours a day turned on, the year stretches proportionally, and this is expected.

| Levels. | Active hours | The calendar of the living world | What's ahead |
|---|---|---|---|
| 1→10 | 2,5 | days | class, guild ranks, first dange |
| 10→20 | 55 | ~1,5 of the week | Archive, keys to the fortress |
| 20→30 | 580 | ~2 of the month | Archive bosses, surface contracts |
| 30→45 | 1 800 | ~4,5 of the month | 1–2 Fortress floors, the first "Epic" |
| 45→60 | 2 700 | ~5,5 months | 3 floor, hunting for Legendary and Set |
| **Itogo**|**≈ 5 150**|**≈ 10–11 months** | kapi |

Mid-points for holding: 20 level at the end of the second month, 30 and fortress at the fourth, the first Legendary in the middle of the year, protocol check from the 6 solution.

### 6. Measurement protocol
At least 8 seeds per strip, ≥ 6 hours of the world per seed, media values: hours per level, gold per hour, experience per hour, lesions per band. Comparison with targets ±25 %; out of band runs a band multiplier, then a curve. One run unchanged is not proof (memory: balance-audit-corrections).

## Risks / Trade-offs
- The piece curve changes all Sequence-dependent tests: re-sized by measurement, `tests/test_fortress.py` with a stock of 0,7% will go first.
- Fast 25–30 can devalue surface contracts: the multiplier ×3 keeps them profitable than the Cake Archive.
- Fortress to 60 one building: floors differ in the density of the elite and bosses, there are no new biomes - consciously, new danges do not start.

## Default-accepted (controversial)
- Curve fractures on 15/30/45 and 1,32/1,22/1,15 multipliers.
- 3–8 cellar; gate cage instead of counter hunting.
- Repeated allowance (`boost`) is removed.
- Obsolescence when the band is exceeded on 5.
- Tempo table and ±25 %.
