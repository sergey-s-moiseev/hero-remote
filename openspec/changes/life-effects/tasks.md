# Conditions of life - challenges

## 1. System system
- [x] 1.1 `hero_remote/status_effects.py`: `LIFE_EFFECTS` with `tone` fields and slots, `ActiveEffect.level` and `granted_tick`; 29 of life states and "Fury" from `possession-impulses` by design.md (solutions 1, 3).
- [x] 1.2 `hero_remote/world.py`: Slots of life states with replacement, six new characteristics (`learning`, `courage`, `social`, `find`, `price`, `wear`) and their reading; saving and reading states.
- [x] 1.3 `learning_student.py`, `learning.py`, `learning_teacher.py`: The importance of the samples and the weight of the lesson are multiplied by `1 + learning / 100` within 0,25–3 (7 solution).
- [ ] 1.4 Overlapping points in `campaign.py`, `solo_adventures.py`, `guild_cards.py`: mugs and lunch, sleep and awakening, treatment, fights and retreats, talk and promises, prayer and signs, errands and idleness, new thing; weather - after the change of `weather`.

## 2. Brain and speech
- [x] 2.1 Active states are in the facts of the brain’s decisions; drunken and frightened heroes decide otherwise (5 solution).
- [x] 2.2 Narrator: notable states as a fact of a scene; author's lines for intoxication, hangover, quarrels, inspiration, resentment after a sign.
- [ ] 2.3 Counteractions (design.md, solution) 8 ): eleven actions (`seek_shelter`, `take_road`, `sober_up`, `get_treated`, `rest`, `sleep`, `surface_break`, `make_peace`, `no_cards`, `take_quest` ) in the lists of brain variants, their execution in `campaign.py` and `solo_adventures.py` , weights of local assessment, displacement of choice by positive states; NPCs go under the roof in the rain (with the `npc-life`); Hero line and the record "Noticed → did".
- [x] 2.4 Memory and Conclusions (9 solution): Overlay and withdrawal events with cause and outcome; parsing after noticeable negative states (Jev - cause and rule, DeepSeek - text) through the mechanism of sign-impact change rules; state signs in the episode recorder; memories of states in conversations.

## 3. Interface.
- [x] 3.1 Atlas of `godot/assets/status-icons.png` state icons (code, numpy).
- [x] 3.2 `play.js`, `play.css`: a string of states with an icon, name, countdown and color of tone; stages of intoxication; no more than five lines, the rest by pressing; 2D mode - the same string.
- [x] 3.3 "Wet" on the hero - the shine of clothes; "Fury" - by changing possession-impulses.

## 4. Acceptance
- [ ] 4.1 Tests for critical path: stages of intoxication and hangover; "Rest" after sleep and "Broken dream" after waking up with a sign; learning multiplies the importance of samples within specified limits; states are preserved and restored; event states are removed only by their event; in the rain the hero chooses a roof, with a hangover - a hospital; the weight of the opposition falls twice when instructed with a close deadline.
- [ ] 4.2 Long run before and after design.md (10 solution): share of time under states, income and experience within ±10%, learning within ±25%.
- [ ] 4.3 On the stand: the hero drinks three mugs - three steps in a line and a replica; in the morning a hangover - goes to the hospital; sleep - "Rest"; the sign wakes up - "Broken Dream"; rain - "Wet" and the hero goes under the roof; three victories - "In excitement"; after losing the card does not play the day; a string of states in 3D and 2D.
- [ ] 4.4 `openspec validate life-effects --strict`, full unittest, lean-review by diff.

Exit Criterion: Strict check passes; unittest passes; 4.3 recording and 4.2 runs are attached.
