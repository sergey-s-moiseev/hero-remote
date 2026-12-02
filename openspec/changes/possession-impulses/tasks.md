# Inflammation impulses - tasks

## 1. server
- [x] 1.1 `hero_remote/possession.py`: three pulses, prana fee only for applicable, the trust from pressing does not change, the delivery repeat returns the first result (design.md, solutions 1, 5, 6).
- [x] 1.2 "Look": table by type of places, thing with a chance 35% with corrections, one thing per point on the game day, deterministic draw by seed, day and point; highlighting the seen and the thought of the hero (solution 2).
- [x] 1.3 "Look": the choice of the nearest remarkable object in three meters, facts by object types, hero lines, a short conversation in front of a person (solution 3).
- [x] 1.4 "Distribute": table "place → action", coin, postcard in the diary, reactions of others (solution 4).
- [x] 1.4a Hunting: interruption of occupation, selection of nearest enemy in lane ±3 level (the elite and the boss - in health from the 70 %), run ×1,5 with an increased chance of ambush, the end of the settlement with the cause of the "hunt", the state of "Fury" in `world.py` (damage bonus) `max(10, 0.6 × hero damage)` supplement `max(5, 0.6 × enemy damage)` ..only attack, 20 tics), a memory of the outcome of the rage, an episode of "Fury" in the diary (decisions 4a, 4b).
- [ ] 1.4b Balance of "Fury": long runs on three bands of levels on four indicators design.md (solution 4b); editing coefficients and duration according to the result.
- [x] 1.5 Hero solution through the provider with cause codes and local formula; trust in the outcome; prana consumption 1, 2, 3; recording in the episode recorder (solution 5).
- [x] 1.6 Image: Status of petals with causes, result label; `possession_impulse` events.
- [x] 1.7 Critical Path Tests: Unapplicable Impulse Free; The finding is determined by day and point and does not repeat on the same day.; no higher chance of amendment 70 %; “Look” selects the nearest object and refuses when there is a void nearby; Trust changes only in outcome.; re-delivery; rejection doesn't write anything off; "Hunting" is always accepted, rage gives exactly +10 and +5 lasts 20 tics and does not allow not to attack, the settlement ends in a pressing tick, the order is saved.

## 2. Client
- [x] 2.1 `index.html`, `play.css`, `play.js`: four petals ("Hunting" is the last) and the output; three petal states with the cause; the result label; hero lines in the scene tape; the "Rage" icon with the countdown; 2D mode - the same states in the text.
- [x] 2.2 `godot/view.gd`: inspection with backlit on 8 seconds; illumination of the object "Look"; pleasure in place (pancake, coin, mug, stroke the beast, a couple of pas, admiration) and reactions of others; first-person card in the diary.
- [x] 2.3 Client rage: red halo at the feet and red lighting of the hero’s materials with a pulse of 1,2 seconds, frequent sweeping attacks, camera return to observation when ejected, low hum sound, accounting for “Less movement”.

## 3. Acceptance
- [ ] 3.1 On the stand: walk in the village - "Look" at the sign and at the person, "Distribute" at the well, at the water and at the cat; twenty "Look" at different points - finds with a chance, a thought every time; the hero's refusal in meaning; nothing is written off for an inaccessible petal. "Hunting" - in the field and in the dungeon: breakdown, ejection from the body, glow, fight under "Fury", an episode in the diary, return to the assignment.
- [ ] 3.2 Counters: pulses by type and results, findings on a point per day, calls to the provider for an impulse.
- [ ] 3.3 `openspec validate possession-impulses --strict`, full unittest, lean-review by diff.

Exit Criterion: Strict check passes; unittest passes; 3.1 entry is attached.
