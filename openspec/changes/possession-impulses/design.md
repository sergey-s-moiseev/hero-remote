# Impulse of indwelling - design

## Context
`HeroInfluence` into `hero_remote/possession.py`: `IMPULSES = ("caution", "hurry", "look", "rest")`; `suggest()` write off `randint(5, 15)` trust before applicability testing; “Caution” and “Hurry up” wait for the choice of the route no longer 12 seconds; 'Look Out' Finds Gold at Six Points `HIDDEN_CACHES` once-in-the-world with a chance 40 %; “Breathe” works only when the hero himself considers the rest. The cost of prana for indwelling: 2 in a second in place, 3 on the way, 5 in combat. The player does not control the camera from the first person - you can not take a look.

The requirements of this change replace the three `hero-remote-mvp` requirements of influence on hero selection, consideration and price of impulse and hidden treasures; entry and exit, prana expenditure and hero gaze remain in force.

## Goals / Non-Goals
Goals:
- God walks through the world through the eyes of the hero and hears his voice.
- Each impulse immediately gives a picture, a hero string, or both.
- No fee for trying and no resentment for asking.

Non-Goals:
- Direct control of movement and combat; impulses do not control the hero, but ask.
- combat racks, rest and waiting on command - removed by decision of Sergey;
- the impulse “Go” to the point of view – removed: without controlling the camera, there is nothing to aim at;
- new sources of prana and changes in its replenishment;
- pulses to satellites.

## Decisions

### 1. Four impulses: three about the world and the hero, one about rage

| Impulse. | What's he doing? | prana | When unavailable (cause) |
|---|---|---|---|
| "Look around." | The hero stops and looks around; what is seen is highlighted on 8 seconds, the thought of the hero sounds; with a chance - a find | 5 | In battle, in a dream ("Not before") |
| "Look in." | He looks at the nearest remarkable object three meters in front of him and tells what he knows and thinks; before a person, a short conversation. | 4 | In battle; there is no remarkable nearby ("There is nothing to see here") |
| "Swift." | a little pleasure in the place: at the water lets a pancake, at the well throws a coin and asks, in the tavern takes a mug and listens, pets it near the beast, dances on the square, admires a beautiful point | 6 | In a battle, in a dangerous place, in a room without work for this place ("You do not walk here") |
| "Hunting" | He throws everything and breaks away to the nearest hostile mob; in battle, the hero falls on the “Fury”; God is thrown out of the body. | 8 | There is no achievable enemy ("There is no loot near"), the hero comes to his senses, sleeps, prays, in the arena |

The non-applicable petal is shown off, the button keeps the name available, the press doesn't write anything off.

### 2. "Look around" - everywhere, find with chance
- Always: the highlighting of seconds seen around on 8 (people, chests, tracks, signs, stashes) and the thought of the hero about the place - the author's line or the narrator's answer.
- Find-thing with a chance: 35 % + curiosity / 10 (not higher than 70 %), minus 15 % in rain and fog; no more than one thing per point on a game day. The draw is determined by the seed world, day and point - the reboot does not overplay.

| Where | What can I find? |
|---|---|
| Meadow, forest, stream, quarry, coast | herbs (potion), coins 3–8, trinket on 5 gold, tracks (open the den of the beast on the map), a good place (the next rest here is twice as strong) |
| six old stashes | 8–15 gold – 15 chance % of the day |
| dungeon | cache in the room, nature of the chest (facile or not), reception of the elite from the enemy of the room |
| village, guild | Who is the one who is in the world and who is in the world today? |

The chance does not give to farm: twenty inspections a day at different points give about seven things, and only one inspection per point.

### 3. "Look" - the voice of the hero about the world
The object is the closest notable three meters in front of the hero in the direction of his gaze in the simulation.; If there are several of them, it is the closest. For each type of object - its own facts: a sign (who and what is here), a building (who is inside, a clock), a statue or a relic (author's story), a person (who he is, how he relates to the hero), a thing in the hand (what the hero thinks about it - attachment from gear-attachment). Text: Author's line, the narrator can answer in detail; In front of a person – a short conversation according to the rules of conversation-context.2–4 remarks, a theme of facts. The hero of a curious warehouse tells in more detail.

### 4. "Get away" - a pleasure in place
Table "place → action": water - pancake (3–5 jumps, sound); well - coin (−1 gold) and desire (note: +1 to the luck of the day, recorded as a superstition); tavern - mug (price of a mug) and song; beast near (cat, dog, chicken, pet) - strokes; square or any beautiful dot - a pair of pa or "remembers the view": a postcard with a first-person view in the diary. People around: a tavern - wave, each of the hero, who reacts from the action.

### "Hunting" - the rage and outburst of God (Sergei 2026-11-30)
The hero throws everything and breaks down to the first hostile mob; the hero is hung "Fury"; God throws out of the body.

- **Disruption.** Current class is interrupted (transition, conversation, inspection); The errand is not thrown - the hero will return to him after the fight. The target is the nearest enemy on the way: in the dungeon - the enemy in the current room, otherwise in the nearest room with the enemies.; On the surface - the nearest hunting ground or ambush. The hero runs at a speed ×1,5 stoplessly; chance of ambush on the way ×1,5.
- **"Fury."** Starts with the first round of the fight and continues. 5 seconds20 tics: hero damage +10 Hero damage. +5; The hero attacks every round - he does not defend himself, does not run, does not drink potion.; Decisions in rounds of brain rage are not asked. After the rage, the fight goes on as usual.
- **God's throw.** The settlement ends at the moment of pressing with the cause of the “hunt”; The camera returns to observation, and the player watches the rage from above. Retained Prana for indwelling does not return; Only the price of momentum is written off.
- **It's always there.** The hero does not refuse - it is his rage, not a request. The hero's line at breakdown is a short battle cry.
- **Exodus and trust.** Victory in a battle that began with rage: +3; loss 40 Percentage of health for rage: −3; otherwise 0. In the diary is an episode of "Fury" with the number of rounds and the damage received.
- **Show.** Light red glow around the hero (soft additive halo at the feet and red backlight of materials), pulse 1,2 seconds; attacks are played more often and more sweeping; the icon of the state "Rage" with a countdown. With "Less Motion" - even glow without a pulse. Sound - low hum.

The alternative is to leave the hero in the body and let God control the fight: direct control contradicts the rule that the player speaks only with signs and impulses.

### 4b Balance of "Fury" (Sergei 2026-11-30's decision: "We need to adjust the balance of "Fury")
Sergey's numbers -- +10 to damage, +5 to damage on 5 seconds -- on the first level, almost double the hero's punch and increase the incoming damage by a third, and by the thirtieth level, +10 gives only a third of the blow. The flat numbers on all levels are unbalanced, so:

- **Strength Scale.** Damage Bonus = `max(10, round(0.6 × hero damage))`; Incoming Damage Additive = `max(5, round(0.6 × average enemy damage))`. The first level is exactly 10 and 5, and then both increase with the force of the battle. 5 seconds, action is only an attack.
- **Target choice.** Disruption goes to the nearest enemy in the hero's level band ±3; The hero takes the elite and the boss only when he is healthy. 70 %.
- **Memory.** The outcome of rage (victory, damage for rage, defeat) is written in the memory of the hero and in the recorder of episodes. After a difficult outcome, the hero at the next breakdown to the same kind of enemy gets fear and already goes there slower (x)1,25 instead1,5).
- **Strips (configurable)**, measured by long runs - at least 8 seeds per band of levels 1–5, 6–15, 16–30, at least 6 hours of play:
  1. More victories in battles that started with rage than in conventional battles with the same enemy, at least by 10 percentage points.
  2. Lost in battle with no more rage than 1,25 from a normal battle with the same enemy.
  3. defeats in battles with rage no more than 1,2 from the usual;
  4. Hunting every three hours changes the income and experience of the world by no more than ±5%.
  Outside the band, the 0,6 coefficients are the first to rule, then the duration.

### 5. Payment, trust, brain response
- Pressing only debits prana and only for the applicable impulse.
- The hero’s brain responds: appeal to the provider with facts (momentum, place, time, what is busy, trust, traits) → accept or refuse with a reason from a closed list (`busy`, `tired`, `no_mood`, `principle`); without the provider, a local formula of trust and devils. The refusal sounds like the voice of the hero and costs nothing; three refusals in ten minutes for one impulse – the fourth time “Busted”.
- Trust is the outcome: he listened, and the hero liked (+2: dissipated, found, stroked the beast); obeyed, and came out awkward (−2: a coin flew past the well); refused – 0.
- Prana consumption: 1 per second on the spot, 2 on the way, 3 in combat (now 2, 3, 5). Full supply - about a minute of induction and eight to ten impulses. Total supply and replenishment with prayer do not change.
- Every impulse is a solution to the situation `impulse` in the episode recorder; the outcome is by consequences. "Hunting" is an exception: it is always taken and the recorder is not written as a decision, its outcome is written as an episode of rage.

### 6. Showing and re-delivery
The petal has three states: ready, busy, unavailable with the cause; after pressing, the result label (“Looked: Traces”, “Looked: Forge of Two Anvils”, “Dissipated: pancake, five jumps”, “Rejected: once”). The hero’s line is in the scene tape, the `possession_impulse` event is with the result and the cause; the repeat delivery of the same `request_id` returns the first result. In 2D mode, the same states with text.

## Risks / Trade-offs
- “Distribute” is worth appeals to the provider: the limit is a full supply of prana, about twenty.
- Findings can become a farm: one per point per day and the chance is lower in bad weather.
- Without a point of view, “Look” sometimes chooses the wrong object: the choice is always visible by the backlight before the replica.
- The Hunt throws the hero into a fight he would not have chosen himself, and interrupts the case: the rage lasts 5 seconds, after which the hero can retreat; the errand is not lost.

## Default-accepted (controversial)
- Pranoi fee: 5, 4, 6; 1, 2, 3.
- Chance of finding 35 % adjusted for curiosity and weather; old 15 caches % per day.
- "Look" - three meters in front of the hero.
- Trust: +2 for pleasant, −2 for awkward, rejection - zero.
- A six-line table of “place → pleasure”; a coin at the well costs 1 gold.
- Hunting: 8 Prana; Run ×1,5; Rage 5 seconds with `max(10, 0.6 × hero damage)` bonus and `max(5, 0.6 × enemy damage)` addition; +3 victory, defeat or heavy damage −3; God throws without returning Prana.
