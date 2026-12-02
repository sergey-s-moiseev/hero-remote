# Conditions of Life - Design

## Context
The effect. `Effect(name, description, icon, stat, modifier, seconds=300)` into `hero_remote/status_effects.py`; The active effect. `ActiveEffect(effect_id, source, expires_tick)` slot `world.status_effects[slot]` one per slot (`world.apply_status()`); number `world.effect_modifier(stat)` (Damage, magic, physics, defense, incoming damage, escape, squad damage, transition time, skill recharge, gold for monster, experience, regeneration, smoldering, treatment, potion). Seconds are real: the game day lasts. 600 seconds. Training: `learning_student.train()` weigh the samples by their importance.`sample.confidence`). Interactions that give rise to: `tavern_drink`, `tavern_sleep`, `tavern_chat`, `guild_chat` (`campaign.py`, `_run_pastime` ), card game (`guild_cards.py` Prayer, hospital treatment, battles and defeats, weather (change) `weather`). The line of states in the interface -- `#active-effects`.

## Goals / Non-Goals
Goals:
- It changes the character’s numbers and behavior, and it’s obvious.
- All states are one system with one rule.
- Learnability as a full-fledged characteristic: sleep, hangover and inspiration change what a character learns.

Non-Goals:
- permanent features and diseases, treatment by a doctor as a mini-game;
- Food as a separate resource and hunger.
- states for NPCs: their way of life is led by a simple brain without numbers;
- effects on satellites in combat from hero states.

## Decisions

### 1. Same system, new slots.
Conditions of life - a dictionary `LIFE_EFFECTS` into `hero_remote/status_effects.py` equally `Effect`; It's a field. `tone` (`buff`, `debuff`, `neutral` and `level` -Rules. Slots by source group, one effect per slot, new replaces the former: `drink`, `food`, `sleep`, `weather`, `social`, `fight`, `journey`, `faith`, `mood`, `rage`. `ActiveEffect` receiver `level` and `granted_tick`. Act on the hero and on every adventurer in his solo world.

### 2. Six new characteristics

| Characteristics | What's he doing? | Where to read |
|---|---|---|
| `learning` | ±% to the importance of the learning samples collected while the state is active, and to the weight of the lesson Jev | `learning_student.train()`, teacher's lesson |
| `courage` | shifts local judgments to attack and risk and reduces fear | Local assessment of the battle and route selection |
| `social` | ±% to change attitudes from conversations | `_interaction()`, `shared_world` |
| `find` | ± p. p. to the chance of finding and to rumors | "Look around," mining chests |
| `price` | ±% of store prices | `shop_price()` |
| `wear` | ±% to loss of strength per battle | `_set_durability()` |

### 3. Catalog (29 states)

Duration in real seconds; in brackets - game hours.

**ZED and Drink**

| id | Name of name | Tone. | When | Long. | Action. |
|---|---|---|---|---|---|
| `tipsy` | Cheerful. | baffe | 1 - The tavern mug | 180 (7 h) | social +20, courage +10 |
| `drunk` | Intoxication | booze | 2 - The second mug in a row | 240 (10 h) | courage +20, physical damage −1, escape −10, learning −20, prices +20 |
| `legless` | Insolent. | booze | 3 - The second mug in a row | 360 (14 h) | physical and magical damage −2, escape −20, learning −40, transition time +20; can fall asleep on the spot |
| `hangover` | Hangover | booze | After "Oppening" and "Insole" | 300 (12 h) | treatment −20, learning −20, courage −10; removed treatment in hospital |
| `full` | Saturation | baffe | Lunch at the tavern (new `tavern_meal`, 3 gold) | 300 (12 h) | +2 regeneration, learning +10 |

**Sleep and rest**

| id | Name of name | Tone. | When | Long. | Action. |
|---|---|---|---|---|---|
| `rested` | Rest. | baffe | Sleeping in a tavern room for at least a minute | 150 (6 h) | learning +25, courage +10 |
| `broken_sleep` | Broken dream | booze | Sleep interrupted by a sign of God or anxiety | 120 (5 h) | learning −15, courage −10 |
| `sleepless` | Insomnia | booze | two nights without sleep | sleepily | −30 learning, physical and magical damage −1 |
| `treated` | Under supervision | baffe | hospitalization | 180 (7 h) | +3 regeneration, incoming damage to −1 |

**Weather** (weather from the change in `weather`)

| id | Name of name | Tone. | When | Long. | Action. |
|---|---|---|---|---|---|
| `soaked` | Wet. | booze | thunderstorm | 120 after the roof | Transition time +10, treatment −10, courage −10 |
| `storm_fear` | Thunderstorm | booze | thunderstorm | while in the storm | courage −15 |
| `fog_blind` | In the fog | booze | open-air | while in the fog | find −20, escape of −10 |
| `sunny` | Clear day | baffe | open-air | clear | courage +5, social +5 |

**Communication**

| id | Name of name | Tone. | When | Long. | Action. |
|---|---|---|---|---|---|
| `good_company` | Good company. | baffe | conversation | 180 (7 h) | social +20, courage +10 |
| `quarrel` | I had a fight. | booze | Refusal to speak, broken promise | 180 (7 h) | social −20, courage −10 |
| `inspired` | Inspired. | baffe | Card winning, spectacle in the arena | 120 (5 h) | find +10, learning +10 |
| `card_loss` | I lost. | booze | card-loss | 240 (10 h) | courage −15, social −10 |
| `pleased` | Disappeared. | baffe | Spread the momentum | 120 (5 h) | social +15, learning +10 |

**Fighting and Hiking**

| id | Name of name | Tone. | When | Long. | Action. |
|---|---|---|---|---|---|
| `adrenaline` | adrenaline | baffe | Health victory below 30 % | 60 (2 h) | damage to +1, escape of +10 |
| `wounded` | Rained. | booze | Loss or withdrawal from battle in health below 25% | 300 (12 h) or to the hospital | physical and magical damage to −1, transition time of +15 |
| `on_a_roll` | In the wild. | baffe | three wins | 90 (4 h) | +1, courage +15; Flying off on first retreat |
| `battle_fatigue` | Tired of fighting. | booze | six fights without rest | rest | +1 recharging, physical damage to −1, wear and tear of +25 |
| `dungeon_chill` | Dungeon dampness | booze | two minutes underground | to 60 after release | −10 treatment, courage −5 |
| `rage` | Fury. | Neutr. | "Hunting" momentum | 5 | damage to +10, incoming +5, attack only (change possession-impulses) |

**Guild, Faith, Mood**

| id | Name of name | Tone. | When | Long. | Action. |
|---|---|---|---|---|---|
| `prayer_calm` | After prayer | baffe | hero's own prayer | 180 (7 h) | courage +15, learning +10 |
| `sign_relief` | Relief | baffe | sign | 120 (5 h) | courage +20 |
| `sign_sting` | Resentment. | booze | A bad sign that the hero thought was unfair. | 120 (5 h) | social −15, courage −10 |
| `purpose` | In fact. | baffe | new guild or tavern assignment, 5 break minutes | 60 seconds | courage +5 |
| `idle` | No business. | Neutr. | ten minutes without an assignment | before the new assignment | learning −10, courage −5 |
| `gear_pride` | With a new thing. | baffe | Wearing a “rare” quality and higher | 180 (7 h) | Courage +10, physical and magical damage +1 |

### 4. Rules for overlay and replacement
- One effect on the slot; the new one in the busy slot replaces the old one; the same id updates the time; for mugs, it raises the step.
- The circles are considered in a row, while any stage of intoxication is valid; after "In the ass" to the next mug you need to sober up.
- “Insomnia”, “Tired of the battle”, “Nothing” and “Wounded” do not expire in time, but are filmed by an event: sleep, rest, errand, treatment.
- The blessings and curses of the signs live in their slots and are summed up with the states of life.
- Ceilings are applied to the positive result of temporal states. Experience gets no more than +10% , learning ability. +25% , courage and sociability - by +25 , damage-- +4 The treatment. +30%. Positive experience bonuses and marginal treatment are rounded down to the whole. Regeneration takes place with a common impulse no more than once a minute with the ceiling. 5% maximum health. Temporary states are removed from the incoming impact no more 3 damage units. Equipment, skills, and "fury" retain separate rules.
- The group experience is distributed before personal modifiers are applied, and each participant applies their bonus once to their share.
- All fortunes are preserved in peace.
- Weather: The path slowing from the `weather` change is immediate, and the wet is added after a minute; together they slow down no more than to ×0,7.

### 5. Brain and speech
Active states are transmitted to the brain by the facts of the decision: the drunken hero and decides drunk. The narrator receives noticeable states as fact of the scene - intoxication, hangover, quarrel, inspiration, resentment after a sign; small ones ("Satiety", "Clear Day") only by signature. The rule of non-repeat is general.

### 6. Showdown
The state string shows the icon, the name and the countdown; the ingress steps are one line with a Roman numeral. The icons are the flat silhouettes of `#3b2a1c` in the `godot/assets/status-icons.png` 8×4 atlas by 64 px, coded like the designer's stamps. The tone sets the color of the signature: buff is green, debuff is red, neutral is gray. In 2D, the same line. The hero shows only "Rage" (red candle) and "Glaze" (red candle).

### 7. Learning -- exactly.
`learning` multiplies the importance of the samples recorded in the recorder while the state is active, and the weight of the Jev lesson in the same time. The hero with "Rest" (+25 %) learns more in the same lessons; with "Hangover" (−20 %) - less. The range of importance is limited to 0,25–3 so that the states do not turn off and explode the learning.

### 8. Notice, understand and act (Sergei 2026-11-30 decision)
The state is not just numbers: the character notices it and acts on the situation. The brain receives the active states by facts (`id`, tone, time-result, cause) and, if the state has an opposition, the corresponding action in the list of options. The brain decides; local assessment without a provider adds weight to the resistance on the table.

| Status. | Counteraction (new action) | What's he doing? | Weight of local assessment |
|---|---|---|---|
| "Wet," "Thunderstorm" on the street | `seek_shelter` | It goes under the nearest roof (tavern, guild, porch, temple) and waits until the rain subsides. | 80 while wet |
| "In the Fog" | `take_road` | He keeps the roads and delays hunting. | 40 |
| "Opnock," "Blow the ass." | `sober_up` | stops drinking; "Insole" - sleeps until sobering | 60 and 90 |
| "Hangover," "Wounded." | `get_treated` | Goes to the hospital (hangover removed by treatment) | 50 and 70 |
| "Tired of fighting." | `rest` | lounge | 60 |
| "Insomnia" | `sleep` | sleeps first | 90 |
| "Dungeon dungeon dampness" | `surface_break` | rise to the surface for a time | 40 |
| "Fraud." | `make_peace` | Looking for a person and smoothing conversation (conversation-context) | 50 |
| "Lost." | `no_cards` | play-day | 70 |
| "Nothing." | `take_quest` | errand-driven | 60 |
| "Broken Dream" | `rest` | It is still sleeping if the night is not over. | 40 |

Positive states do not add action, but shift the choice: under "Rest" and "Satiety" the hero is more willing to train and learn, "In excitement" and "Adrenaline" - more willingly goes to the next battle, "In good company" and "Fun" - talks longer, "Inspired" and "In the field" - often looks around and searches.

The simple brain NPC (`npc-life`) reads weather conditions in the same way: in the rain, free NPCs go under the roof. The reaction is visible: a hero string (“Wet. I’ll go under the roof”) and a diary entry “Noticed → did”.

### 9. Memory of states and conclusions
- Each overlay and withdrawal of the state is an event in the memory of the character with the cause (“in the rain”, “after the third circle”, “after the defeat”) and the result (“wet – went under the roof”, “drink – in the morning hangover”).
- After a noticeable negative state with a clear cause ("Hangover", "Wet", "Wounded", "Lost", "Fraud"), immediately there is a brain analysis - the same way that the analysis of the sign: Jev calls the cause and the rule, DeepSeek writes the phrase and the conclusion. The rule lives a day and pushes decisions: "no more than two mugs", "in the rain - under the roof", "do not put the thing in the cards".
- In the episode recorder, decision patterns carry active states as traits; outcome is accounted for, and the character learns from his own states: when to wait for the rain and when to walk.
- At the next meetings and conversations, the hero can remember the state of the saved fact (“Last time I got wet, now I’m waiting under the roof”).

### 10. Balance of states
All the numbers in the catalog are starting numbers. After the implementation, long multi-degree runs (at least) are run. 8 seed, ≥ 6 level-playing 1–5, 6–15, 16–30 ): the proportion of time under each state is not higher 40 per cent for buffs and 35 per cent; Average income and experience change no more than ±10 % against a world without states; Playing hours of learning change no more than ±25 %. Outside the band, durations predate numbers.

## Risks / Trade-offs
- Thirty states in the interface: no more than five are shown at a time, the rest are shown by pressing.
- Cross bonuses can be accelerated (rest + satiety + in practice = +40% learning): the importance is limited to the top three.
- “Nothing” punishes the player for a pause in the game: it acts only during active hours of the world, and after the 25 level of the order gives the guild board.
- States change the pace of the economy: long runs before and after are mandatory.
- Counteractions can distract the hero from the assignment: “under the roof” waits, not cancels the case; an order with a close deadline reduces the weight of the opposition by half.
- Debriefings of states are worth appeals to models: no more than one analysis of the state in the game hour.

## Default-accepted (controversial)
- All numbers and durations from the catalog.
- Three stages of intoxication; lunch in the tavern for 3 gold is a new occupation.
- Six slot groups and the rule of "new replaces the old".
- Six new characteristics.
- The state icons are coded, without ImageGen.
- Eleven countermeasures and their weights; analysis after five noticeable negative states; balance bands.
