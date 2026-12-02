# Retention loops - tasks

## 1. Digest of absence
- [x] 1.1 `hero_remote/session.py`: `last_seen_at` per owner; `hero_remote/digest.py`: Digest assembly of events beyond the absence window, author signatures and order of importance.
- [x] 1.2 `play.js`, `play.css`, `index.html`: The Orakulovo News illustrated panel with the main news, gear thumbnails and event card if available. Transitions to the find cards and related journal entries. Same 2D panel.
- [x] 1.2a Drawn atlas from 16 cells is connected to the summary lines. Source and prompt recorded in [imagegen-retention.md](references/imagegen-retention.md).
- [ ] 1.2b DeepSeek input: one digest call on an optional prompt from design.md, author input as a backup path; non-repeat rule.
- [ ] 1.2c The Antislop Validator of signatures (exclamations, "unexpectedly", "terrifically", a repeat of the title) - in `tools/validate_gear_texts.py` or a separate check.
- [x] 1.3 Test summary: threshold 6 h, at least three lines, priority and elimination of duplicates, display after restart. DeepSeek checks cover 1.2b and 1.2c.

## 2. Seasonal holidays
- [ ] 2.0 Tasks for ImageGen - [imagegen-retention.md](references/imagegen-retention.md): 7 species and 8 model sheets (garlands, tents, cargo ship, tournament and honor boards, medallion, memory board, lighthouse fire); the sets are already covered in [imagegen-gear-v2.md](../../gear-expansion/references/imagegen-gear-v2.md).
- [x] 2.1 `hero_remote/seasons.py`: general tics of the season, four holidays, field `festival` in the world picture.
- [ ] 2.2 Holiday schedule for the simple brain NPC (from npc-life): classes, guests, waiters; tents and garlands - primitive slots; port at the ship.
- [ ] 2.3 Shops and auction of the holiday: special lots of the fair, double potions of the harvest, the city fee +10 %.
- [ ] 2.4 Instructions of the holiday (“harvest by the deadline”, “inventory of the ship”, a series of card tournaments) – in the board pool for the holiday.
- [ ] 2.5 Conditions and cues: free "Satiety" of the pie, easy "Jolly" at the tournament; author's pool of replicas on 8–12 lines for the holiday + facts in DeepSeek.
- [ ] 2.6 Tests: calendar by ticks; board changes, lots and prices only in the holiday window; holiday trail in the magazine.

The stand features four sets of sets, residents' schedules, a guild tournament, seasonal errands, pie and rare fairground lots with a collection. Automatic checks cover the boundaries of the calendar, repeat orders, cake, lot and record of the results. Remained an expanded range of Kudeli, a guest of the fair, extended pools of replicas, smugglers and cargo after departure.

## 3. Guild's honor board
- [x] 3.1 `hero_remote/seasons.py`, `hero_remote/shared_world.py`: seasonal glasses of heroes and adventurers, reset, archive and transfer of the board when changing the master of the common world.
- [ ] 3.2 `hero_remote/campaign.py`: the results of the season in the diary, the attitude of the petty officer, the neighbor's replica, the prize of the gold leader.
- [x] 3.3 The Honor tab in the browser shows current and past seasons, and the whiteboard in the petty officer's office shows current results in 3D.
- [x] 3.4 Tests check points, adventurer rationing, reset and single-time prize after a host change and restart.

## 4. Story quarters
- [ ] 4.1 Content Format `stories/`: stages, promotion conditions, time hints, city traces; `story` field in save.
- [x] 4.2 Lighthouse Pilot: four stages, a burning pass beacon and a board at the watch. Autonomous reboot passage verified. Live reception is included in the 6.1.
- [x] 4.3 Orders change stage, the summary shows up to two stages and gives priority to the denouement.
- [ ] 4.3a Link the stages to the honor board and take DeepSeek cues on the stand.
- [x] 4.4 Tests: stage shifts after confirmation of evidence and surrender, the hero continues the chain after download, both players see the result, the beacon is saved after the change of the owner of the general condition.

The pilot uses four related local assignments and a common `beacon_stage` in preservation. Valya discusses the evidence found on the Eastern Watch. The story involves the existing Stone Pass and Forest Mound. The completion is seen in the diary, on the 2D map and in 3D. The digest names the participant and shows up to two stages, prioritizing completion. Acceptance of the full chain in the browser and the honor board remain in operation.

## 5. Brains and Memory (design.md, 6 solution)
- [ ] 5.1 Feast in the simple brain of the NPC (fest schedule) and in the decisions of adventurers (weight of the feast, fair, tournament); a bunch of `card_loss` tournament with life-effects.
- [ ] 5.2 Race of decisions: “catch up” when lagging ≤ 3 points, rest of the leader; NPC’s relationship to the season leader +2; lost season is an important memory and topic of conversation.
- [ ] 5.3 Stages of stories in the memory of NPCs and adventurers; the execution of stages by adventurers autonomously with display in the digest; the trace of history is a shared memory for replicas.
- [ ] 5.4 Visibility counters of loops in solutions (at least once in the game day of the season).

## 6. Acceptance
- [ ] 6.1 On the stand: entry after 6 h absence - digest; holiday of each season (accelerated by `?season=`) - square, board, lots, replicas; board results at the end of the season; pilot of the story from the first stage to the track in the city. Record in the task.
- [ ] 6.2 Counters: digest shows, participation in holidays, viewing the board, completed stages.
- [ ] 6.3 `openspec validate retention-loops --strict`, full unittest, lean-review by diff.

Exit Criterion: Strict check passes; unittest passes; 6.1 entry is attached.
