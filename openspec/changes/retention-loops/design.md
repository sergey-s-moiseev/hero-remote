# Holding loops - design

## Context
Game day. 600 seconds`DAY_CYCLE_TICKS`, `hero_remote/world.py:20` ): real day ≈ 5 game months, season-- 15,2 real hours, month-- 5 hours. `last_activity_at` it is already stored in storage.`session.py:78`). The season race relies on already simulated adventurers (measuring: five) 7–8 level 10 the hero. Holidays fall on NPC classes (`npc-life` ), auction (`landmarks-rework` ) and conditions (`life-effects`). The pilot of the story “Extinguished Lighthouse” is described in the baseline speck (`world-content/spec.md:198+` ) and not implemented.

## Goals / Non-Goals
Goals:
- Each visit gives a visible meaning: digest, holiday, race or stage of history;
- The content rotates within the monthly band, although the band does not change;
- The stories end and change the city.

Non-Goals:
- calendar of events in the player interface and reminders outside;
- paid events and bonuses;
- New buildings for the sake of holidays - decorations of primitives and existing models.

## Decisions

### 1. Digest of absence
- The threshold is counted from `last_seen_at` and is six hours, and the first visible tab signal marks the release as read.
- News Orakulovo uses a newspaper header with a date, an introductory paragraph about a hero and up to three headings. Repetitive actions count, and for each type of news, one significant example remains: a rare thing takes precedence over the ordinary, a plot change over the ordinary city assignment.
- When you prune the log, the server stores the counters and selected facts in the session, and when you show them, it combines them with the remaining events for the period.
- DeepSeek gets the issue paragraphs with tags instead of numbers, titles and links. The server accepts short editing if all tags are saved in the original paragraphs and order. Release waits for editing to 4,5 seconds and uses text from templates when editing is unavailable.
- The drawings in the columns use three small prints, and on a cramped screen, some of the drawings are hidden to give space to the release.
- The links inside the text show portraits, thumbnails and briefs when hovering, focusing or touching. The tip saves the reading space. The output is the same in 2D and 3D modes.


### 2. Seasonal holidays
The calendar is tied to the tics of the world: `season = floor(tick / SEASON_TICKS) mod 4`, `SEASON_TICKS ≈ 15 real-world hours` (customizable). The holiday lasts a game month (≈ 5 real hours) at the beginning of the season.

| Season | Celebration | What's changing? |
|---|---|---|
| 1 | Harvest Festival | garlands of ears in the square; the greengrocery store is richer, Kudel sells double potions; instructions to “gather the harvest by the deadline”; “Satiety” from the pie in the square for free once a day |
| 2 | Strangers' Fair | tents on the square; rare lots of merchants at auction (things outside the set of 3–4 ranks); foreign guest with a speech; price fine +10% - "city fee" |
| 3 | The arrival of the ship | port buzzes: porters-residents, two lifeboats, Martha takes inventory; battle with smugglers as an event of an assignment; after sailing - a trail in the city (box at the warehouse) |
| 4 | Night card tournament | weekly (2 real hours) series of games in the guild; prize - a thing or gold; drunken NPCs are more talkative, "Jolly" is given out easier |

Rules: holiday - field `festival` in the picture; NPC classes on holidays change the simple brain (npc-life gets the schedule of the holiday); scenery - primitives (garlands, tents, flags) on plan-no-assets slots; replicas - author's pool on 8–12 lines for the holiday + facts in DeepSeek. The missed holiday is visible in the digest and leaves a trace (the result in the journal).

### 3. Guild's honor board
- Place: Petty Officer's Office (`guild_office`); board with 6–8 lines.
- Points per season (all characters of the world: hero and adventurers): the commission 3, the victory over the elite / boss 2, the usual victory 1, the find "Rare" + 2, victory in the arena 5. Adventurers are gaining in their solo worlds (shared_world already knows their events).
- The results of the season: a diary entry (“Taya beat the hero on two errands”), the attitude of the sergeant to the leader, the replica of the losing neighbor; the prize to the leader is modest (`5 × level` gold), so that the race does not become a pharmacy.
- Interface: tab "Honor" next to the magazine - table of the season and last season; in 3D - the same board in text.

### 4. Story quarters
- One story per real quarter (~ 3 month; the first is shorter - 6 weeks). 4–6 stages; stage = 2–4 orders or events, step stages - once in 1–2 week real time.
- The story lives in the world: the `story` fields (id, stage, facts) are preserved; the stages are advanced by the actions of the hero, not only by time - time gives a "hint" (NPC reminds).
- The end changes the city forever: a memorial plaque, a new dot, the NPC left/returned, a new name by the alley - from a set of "traces" (each - primitive / prop + line in the city inventory).
- Pilot: "Extinguished lighthouse" (base speck, world-content: 198+): 4 stage - oil to the lighthouse, surveyor camp, finding the cause, returning fire; track - burning lighthouse on the map of the pass and the board at the patrol.
- Texts: stage structure author; lines - DeepSeek on the facts of the scene according to the current rules; Jev is not involved (this is not the hero's decision).
- Scheduler: scripts are placed in `stories/` as content files (stages, conditions, tracks); after the pilot - one story per quarter, set four ahead.

### 5. "The hero asks for a sign" - in sign-impact
See [sign-impact](../sign-impact/design.md), solution 9. 60–90 window with at a real fork, no more often than 1–2 on the game day; without a sign, the hero decides himself and remembers it.

### 6. Brains and loops: everything affects NPCs and adventurers (Sergei 2026-11-30 solution)
No loop remains cosmetic – each one gets into the facts of decisions and the memory of all the characters.

- **The holidays.** The simple brain of the NPC receives the schedule of the holiday by fact and changes classes: in the harvest, merchants stand longer and boast about the goods, the blacksmith repairs by the deadline.; At the fair, more and more curious, on the ship - loaders and onlookers, at the tournament - fans at tables. The brain of the adventurer gets a holiday by the fact of the decision: more willingly go to the tavern and guild (the holiday increases the weight of the feast), to the fair - for rare lots, to the tournament - to play.; Loser of the tournament remembers the loss `card_loss` from life-effects. DeepSeek replicas get a holiday by the fact of the scene.
- **Honor Board.** Race position is a fact of decision: the adventurer who lags behind the hero less than a 3 score takes more errands (the weight of "catch up" in the decision of the contract); the leader allows himself to rest; the losing season remembers this and mentions it at the meeting (the topic of conversation-context). NPCs are warmer to the leader of the season (+2 for relations for the season).
- **Story quarters.** Stage of history — a fact of memory of NPCs and adventurers: participants remember their role, quest-makers remind about the stage, adventurers can perform the stage themselves — then the hero learns from the digest, and the story moves the world even without the player. The trace of the city at the end is a common memory: replicas refer to the lighthouse, the board, the NPC departed.
- **Digest** AI does not call — it is a showcase; its lines are taken from events already recorded in the memory of the characters.
- Counters: the proportion of decisions that have a holiday, a race, or a stage in their facts; the lines on those occasions. The goal is that each loop is visible in decisions at least once on the game day of their season.

## Risks / Trade-offs
- Holidays every ~15 hours with round-the-clock VPS: the player who enters once a day sees the holiday in every second entrance - does not get bored due to four different and a trace in the digest.
- The race can be frustrating if the adventurers are clearly stronger: points are rationed for activity (the solo-winners have 1, without the elite bonuses they don’t have).
- Stories are the most expensive item (content); pilots are required before scheduling a series.
- Digest from the magazine: the magazine is cut (`store.py`) - the digest is built from events beyond the window of absence, not from deep history.

## Default-accepted (controversial)
- Digest threshold 6 h; 3–7 strings; hidden when the material is less than 3 strings.
- `SEASON_TICKS` ≈ 15 h; holiday - game month (5 h) at the beginning of the season.
- Points and prize race from the table; prize gold `5 × level`.
- Quarter of History = 3 real months, pilot 6 weeks, stage times in 1–2 week.
- Traces of stories are from primitives and existing assets.
