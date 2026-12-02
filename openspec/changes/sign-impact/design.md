# The sign of God - design

## Context
Catalogue of Sign Effects: Eight Good and Seven Bad`hero_remote/world.py`, `intervene()` ): treatment, potion, repairing equipment, gift of things, experience, amulet, opening the enemy; Lightning, wear of equipment, loss of potion, fragility, enemy barrier, headwind. The colors of the effects. `COLORS` into `godot/sign_visuals.gd`. Interpretation: `_select("hero", kind, "survive", …)` variant `persist`, `reconsider`, `pray`; trust `SIGN_TRUST` as interpreted as amended. Character training[character-learning](../character-learning/proposal.md) ): Jev tags teacher, DeepSeek writes texts; Decision requests and text are isolated.

## Goals / Non-Goals
Goals:
- The sign is visible and beautiful, the hero reacts to it with his body and voice.
- The sign does not pass without a trace for the mind: the hero understands why, and makes a conclusion that changes his behavior;
- God can always reach out to a man who is asleep.

Non-Goals:
- new effects of signs, changes in the price of prana, break and rules of trust;
- The hero’s conversation with God: the phrase of the hero is a replica to the world, not a chat;
- Discussion of the sign for adventurers: the signs are addressed to the hero.

## Decisions

### 1. External sign language
Two families by type of sign and layer of effect:

- A good sign: a column of warm light descends from the sky on the hero - a cone of creamy-gold light, moths rise, a ring spreads across the ground; 1,2 seconds.
- A bad sign: a small painted cloud appears above the hero, from it - a cartoon fork of lightning in three frames, a short shadow; 1,0 second.
- The layer of effect with its color over: sparks of treatment, sending a gift, amulet-ring, drops of fragility - from the atlas of the effects of combat.
- The hero bodily reacts: the good one straightens up, looks up, opens his palms; the bad one shudders, bends his head, shakes off. Clips from the animation library.
- Less Motion: Without Lightning, Without Shadow, Light is Softer

The alternative is to leave primitives and change only colors, which is what Sergey calls ugly.

### 2. The hero speaks
After the interpretation, the hero says the phrase: effect × situation × character. The source is the author's pool (by effect and mood of interpretation, about 30 lines) or the narrator's response to the same facts. Examples of tone: treatment for low health - "Thank you. I already said goodbye to the diary. "; the gift of the thing - "Gift over. According to the description will pass?"; lightning - "Okay. Did wrong. "; wear of equipment - "For what?. Okay, I'll go to Semen. " The phrase is shown in the tape of the scene and stored in the sign.

### 3. Any sign wakes up
Each intervention interrupts the rest and sleep of the hero, whatever the effect: the rest ends in a tick sign, the underutilized part of the paid rest returns (the current mechanism of `rest_interrupted` extends from one “lightning” to all effects), the hero stands up, says the awakening line (“Are you?.. in a dream?”) and receives an interpretation as reality.

### 4. Brain-based sign-taking
Immediately after the interpretation, the server makes two isolated requests:

- **Jev, analysis.** Facts: the type and effect of the sign, interpretation, health up to the sign, what the hero was doing (action, purpose, place), active assignment and deadline, recent events, traits, trust before and after. Answer to JSON: `cause` - the reason for the intervention from the closed list (`ignored_threat` i didn't take care of my health. `wasted_supply` wasted it, `wrong_route` i went wrong. `overstayed` i'm stuck, `missed_quest` forgot an errand, `reckless` too risky, `lazy` loafing, `unkind` was rude, `praise` well done for the job. `no_fault` blamelessly; `fair` Whether the character thinks the sign is fair or not; `rule` - optional rule `{situation, lean, hours}`.
- **DeepSeek - text.** Gets the result of Jev as facts. Replica of the hero takes up to 100 characters, personal conclusion in the diary to 80. Without Jev and DeepSeek, author's replica and output on the table "effect → cause" are used.

The division of responsibilities is maintained: Jev decides and analyzes, DeepSeek writes the text on the facts, models are not compared.

### 5. Conclusion changes behavior
The rule of parsing is a temporary personal habit: a day of game time it pushes local assessment of decisions in its own direction. Examples: after `ignored_threat` - to rest earlier and leave with higher health; after `missed_quest` - to pass an errand first; after `wasted_supply` - not to buy extra; after `praise` - confidence above. Simultaneously up to three rules; a new rule for the same reason replaces the old. The rule enters memory as an important event `sign_lesson`, in the diary and in the facts of subsequent decisions ("after the sign about ... decided ... "); when meeting the hero can remember the teacher's sign with the conversation of the booklet.

### 6. Diary.
The sign record shows what happened (effect in words), what the hero did, the hero's phrase and his conclusion. There are no service terms: the interpretation and the reason are written in the words of the world.

### 7. "The hero asks for a sign" (Sergei 2026-11-30 decision, return of the early sentence)
At a real fork - a decision that changes the day itself (to take an unfamiliar errand or leave, to engage in a fight with the elite or bypass, spend savings on a thing or hold), the hero freezes and waits for a sign. 60–90 seconds (configurable). The window can be seen: the hero stopped, a light waiting icon above him, the HUD buttons are illuminated. A good sign is a “bold” version of the fork, a bad one is “cautious”, according to the interpretation of the hero himself (what is brave for him, his brain knows). Without a sign, the hero decides for himself and remembers: “decided without you” – an event in memory, a replica in the diary, an easy plus of independence (confidence). +2). Limit: no more often 1–2 play-day; During the battle, infestation and fluctuations at the prey (item-journal), a window does not appear. Discussion of the sign from the decision 4 happens normally; The window “asks for a sign” and “wobbles at the prey” do not occur in one day more than twice in total. There are no AI costs: the fork and options are determined by the server from the context of the solution.

### 8. Cost
Two calls to the sign: analysis and text. Signs are rare -- two hours per 5,5 metering -- so the cost is low. When models are not available, the author's path works without references.

## Risks / Trade-offs
- The analysis can name the wrong reason: the reason is only a label for the text and rules, it does not change numbers; the hero disputes the unfair analysis with the phrase (`fair = false`).
- Rules can take the hero aside: the rule lives for a day, at a time no more than three, and the sign from above can replace it.
- Awakening by any sign makes the sign an alarm clock: it is conceived.

## Default-accepted (controversial)
- Duration: Good sign 1,2 with, bad 1,0 with.
- A closed list of ten reasons; the rule lives 24 game hours, up to three rules.
- Awakening by any effect with the return of underused rest.
- Pool of about thirty author phrases; DeepSeek writes only text.
- The window asks for a sign: 75 with default, 1–2 on game day; the threshold of a "real fork" is the difference in the consequences of the "hero day" level, not the choice of tea.
