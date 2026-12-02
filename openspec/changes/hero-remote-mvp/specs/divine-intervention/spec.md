# divine prana

## Purpose
The player influences the autonomous hero with two usual characters. The context defines the sign effect and the hero’s response. Individuals [pitch-in](../arena-duel/spec.md) and [habitation](../hero-possession/spec.md) they use up the same amount of prana.

## ADDED Requirements

### Requirement: Two impacts
The player SHALL choose a positive or negative sign, the server selects the applicable effect from the catalog of the selected type, and the player does not specify the specific effect or the next action of the hero.

#### Scenario: Full health
- **WHEN** player uses positive sign in full health
- **THEN** the server selects another useful effect from the directory

### Requirement: Sign effect catalog
The catalog SHALL list eight positive effects (healing, gold, repair, potion, item, experience, ward, enemy weakening) and seven negative effects (lightning, loss of gold, item wear, loss of potion, delay, vulnerability, enemy ward). The server considers the situation and avoids immediately repeating a sign when an alternative applies. Lightning leaves at least 1 HP. Spend prana only if an effect applies.

#### Scenario: The Battle talisman
- **WHEN** A positive sign creates a hero's amulet
- **THEN** it weakens the next two incoming hits.

#### Scenario: Repeat after reboot
- **WHEN** the player loads the session with the effect remaining on one hit
- **THEN** the effect is triggered once more, and the request with the old ID does not update it.

### Requirement: Availability of sign and prana
In a ready-made active session, the player SHALL be able to send a sign during any normal hero's activity. Transition, field battle, waiting for a decision, rest and recovery do not limit availability by themselves. Arena and indwelling block new signs. While the hero is conceptualizing the previous sign, the next one is not accepted. The price of the sign is 25 Prana, the general break is 15 Active Minutes. Start and maximum Prana is 100.

#### Scenario: A sign on the road
- **WHEN** the hero moves, the pranas grab and the general break is over.
- **THEN** the sign is applied to the current position of the hero, and the route can be revised before arrival.

#### Scenario: A sign during recovery
- **WHEN** the hero recovers from defeat, prana is enough and the general break is over
- **THEN** the server applies the recovery effect, and the effects of the damage and the recovery limitation remain in effect.

#### Scenario: Lack of Prana or General Break
- **WHEN** prana is smaller than 25 or the general break is still valid
- **THEN** the server rejects the effect without writing off and tells the reason

#### Scenario: Weakening signs
- **WHEN** hero takes a positive or negative sign when trusting below 100
- **THEN** the numerical effect is multiplied by the trust share and rounded up to the whole unit. Potion effects are available from 25 trust, gift equipment from 50. At zero trust, the server rejects both types of characters without writing off prana.

If the pranas are not enough for a long time, the hero loses [godliness](../character-memory/spec.md#scenario-low-supply-of-prana).

### Requirement: Prana from Temple Prayer
The server SHALL restore prana to the prayer action in the temple. Prayer restores to 10% maximum health per action and is available without gold. Presence in the temple itself keeps the health and prana intact. Resurrection in the hospital leaves the supply of prana unchanged.

#### Scenario: Prayer in full health
- **WHEN** hero with incomplete prana and full health prays in the temple
- **THEN** prayer brings you up to 32 Prana, proportionally to trust with rounding up and taking into account the maximum margin. With zero trust, prayer does not give you Prana. Health stays at maximum.

#### Scenario: Interrupted Prayer
- **WHEN** heroes stop praying or the world pauses.
- **THEN** the accrual is terminated for a time when prayer is not performed.

#### Scenario: Treatment without prayer
- **WHEN** the hero rests in a tavern, uses a potion or receives the help of a doctor
- **THEN** treatment changes health, but the supply of prana remains the same.

### Requirement: Conscious Prayer
The hero SHALL choose prayer as his own activity, the decision takes into account character, attitude towards the deity, personal experience and current affairs. Suitable motives include gratitude, vow, solace or seeking help. The prana stock affects the result of the prayer, and its decline does not in itself trigger the decision. The server records the chosen motive.

#### Scenario: Prayer without reminder
- **WHEN** the hero puts off prayer for another cause, and the player does not interfere.
- **THEN** the hero can finish the work and return to prayer at the next opportunity.

#### Scenario: Gratitude with full stock
- **WHEN** hero is healthy and has 100 Prana, but after a significant event, he wants to thank the deity.
- **THEN** he can choose to pray consciously, and the prana stock is full, and the diary shows the motive.

#### Scenario: Positive or negative reminder
- **WHEN** the hero receives a sign that changes his attitude to the deity or gives him an excuse to turn to him.
- **THEN** heroes may pray, postpone a visit, or continue the work. The interpretation of the sign and the circumstances of the moment determine the choice of the person.

#### Scenario: Prana is exhausted
- **WHEN** prana is exhausted, and the circumstances and the chosen intention of the hero do not give him reason to pray.
- **THEN** if he decides to pray later, the prana will recover according to the usual rules without the player acting.

### Requirement: Atomic and Repeated Delivery
The server SHALL atomically store the effect, write-off of prana and the beginning of the general break. The event contains the identifiers of the request and effect, the actual result and the previous intention of the hero.

#### Scenario: Delivery replay
- **WHEN** the server receives the same request identifier after accepting the mark.
- **THEN** the server returns the previously applied result. The effect, debit and total break are counted once.

### Requirement: Reaction to a specific effect
After a sign, the server SHALL reevaluate the hero’s action using the effect, prior intent, allowed actions, traits, and memory. The hero changes goal, approach, or tactics if another option becomes preferable. They may also continue the prior action. The journal records the actual effect and reaction. Recurring signs influence beliefs and the hero’s relationship with their deity.

#### Scenario: Lightning in front of chest
- **WHEN** lightning catches the hero before opening the chest
- **THEN** the hero can move away or continue, considering the sign a test.

#### Scenario: Attitude to God After the Sign
- **WHEN** the hero interprets the sign and his trust in the deity changes.
- **THEN** the change is recorded separately from the relationship with the people, and the character's personality profile remains stable.

#### Scenario: Different effects of the same type
- **WHEN** the treatment in combat returns the hero enough health for the attack, and another positive effect opens a safe escape route.
- **THEN** the review takes into account the different actions available for each outcome.

### Requirement: Reaction to the Inaccessibility of AI
The server SHALL accept the sign regardless of AI availability and budget. If DecisionProvider is available within budget and deadline, it chooses interpretation and action from acceptable options. Otherwise, local policy uses the same sign context and chooses the acceptable response. A late response related to an outdated state or an earlier sign does not replace the decision already made.

#### Scenario: AI budget is exhausted
- **WHEN** the player sends the applicable sign after the budget of the DecisionProvider is exhausted
- **THEN** the effect and write-off are saved, and the hero revises the action locally.
