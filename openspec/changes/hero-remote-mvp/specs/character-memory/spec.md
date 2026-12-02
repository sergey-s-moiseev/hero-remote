# Memory.

## Purpose
Limited memory of facts, personal conclusions, and important relationships without sending a full diary to AI.

## ADDED Requirements

### Requirement: Memory separation
Memory SHALL separate current plan, recent episodes, important experiences, beliefs and habits. Factual events are immutable; belief refers to background events and can be mistaken.

#### Scenario: A Misguided Superstition
- **WHEN** hero Links Found Gold to Prayer
- **THEN** personal belief is stored, but server fact does not declare prayer as the cause of the find.

### Requirement: Personal relationships and shared experiences
The relationship SHALL be kept separate for each directional pair of characters on the 0–100 scale with the initial value of 50. Confirmed conversations and shared fights renew each participant's own memory. The outcome of the fight and the type of conversation determine the change in attitude. Repeating the application of one episode to the same character retains the already recorded result.

#### Scenario: A general foray
- **WHEN** the hero wins with the mercenary and then offers him a campaign again.
- **THEN** both remember the fight, and the mercenary has access to his personal relationship with the hero.

#### Scenario: Tough win
- **WHEN** the group wins with a seriously wounded hero, and one of the companions covered him up.
- **THEN** the mercenary who appreciates training celebrates the hard win and raises the attitude less than usual. With the cover he himself has provided, the mercenary with the priority of mutual assistance can increase his attitude towards the hero.

#### Scenario: Getting to know the NPC
- **WHEN** the city's NPC communicated with the hero and the mercenary separately.
- **THEN** the NPC remembers who each meeting was with and keeps separate treatment of both.

### Requirement: Selecting Context
Before requesting, the system SHALL select personal memories by tag, importance, and prescription. Up to five episodes are available for resolution, up to three scene-related episodes for replica. The context is limited to events recorded in that character's memory. The full game magazine and art diary are excluded from both requests.

#### Scenario: Familiar opponent
- **WHEN** heroes meet skeletons again
- **THEN** the context contains appropriate past experiences, but not boss secrets in a locked room.

#### Scenario: Changing equipment
- **WHEN** the hero puts on a thing of another rarity or releases the slot when the breakage occurs.
- **THEN** the key to the fighting habit reflects the new kit and its quality.

### Requirement: Limitations and Preservation
Memory SHALL have customizable limits, retain important milestones, and fold or displace less significant episodes without removing facts from a separate audit log.

#### Scenario: Overflow
- **WHEN** reaching the limit of recent episodes
- **THEN** lesser entries are being pushed out, and class selection and key defeat remain available

### Requirement: Updating the Experience of Events
Python SHALL process (actor_id, event_id) once: record an observed fact, evaluate a predetermined expected_outcome action, update mood/preference, then habit. Trading success is a complete acceptable trade, treatments are a healthy increase, research is new knowledge, combat is the chosen goal of victory/escape. Fallback outcomes do not establish habits.

#### Scenario: Delivery replay
- **WHEN** one victory event delivered twice
- **THEN** experience, memory and habit are updated once

### Requirement: Beliefs and traits
The belief SHALL store the subject_tag, the interpretation_id, the supporting and contradictory event_id; the sign interpretation chooses DecisionProvider, the remaining observed relationships are formed by code. The relationship becomes stable after three confirmations; two contradictions return it to doubt. The stable five traits in MVP are constant; preferences, attitudes and habits develop. The 0–100 scales are limited to code.

#### Scenario: The experience
- **WHEN** hero
- **THEN** fear grows, personal experiences change, but basic courage is not rewritten.

### Requirement: The Hero's Relation to the Deity
The character's trust SHALL be stored on the 0–100 scale. When interpreting a sign, the system takes into account the character and state of the hero, the appropriateness of the effect and the frequency of interventions. There is a reproducible spread in interpretation and change of trust. Each type of sign can increase trust, decrease it or leave it the same. The diary shows the hero's personal conclusion and change of trust.

#### Scenario: Help and Testing
- **WHEN** hero receives a sign in battle or in low health
- **THEN** timely treatment and a battle amulet increase the expected increase, courage and fear affect the hero's response to the test, the third sign for the 60 active seconds and subsequent signs in the same window reduce the increase.

#### Scenario: Watching Success
- **WHEN** the player watched the world in total 30 active seconds from the last standings and the hero wins or gives an assignment.
- **THEN** trust grows on 1, hidden tabs, pauses and post-departure time do not accumulate surveillance, and without the outcome of the adventure, presence itself retains the same trust.

#### Scenario: Long-term absence
- **WHEN** from the last observation or accepted sign, a full day of real time has passed
- **THEN** for every full day, trust is reduced to a minimum of 0 on 5. The decline is paused and persists after the server restarts. When the server is down, the previously accumulated observation time is reset, and the diary shows the change in trust.

#### Scenario: Low supply of prana
- **WHEN** hero prana stock is kept below 25 for five active minutes
- **THEN** trust in deity is reduced by 1 to a minimum of 0 for every full five minutes. The diary shows the cause of each decline. The pause stops the countdown, conservation stores its progress, and restoring the stock to 25 or higher starts counting again at the next decline.

#### Scenario: Return with Zero Trust
- **WHEN** after the recession, the player again watches the hero in total 30 active seconds and the hero wins or passes an errand.
- **THEN** the trust is restored to 1, and the hero's observation and success is enough to restore it.

#### Scenario: Exodus after the sign
- **WHEN** during the 60 active seconds after the interpreted sign, the hero wins, gives an order or is defeated.
- **THEN** the hero associates the outcome of the fight with the last suitable sign of the same fight. The sign outside the fight associates with the outcome in the same place. The result depends on the interpretation and gets a reproducible spread. The sign read out does not repeatedly affect the next outcome, including after downloading the result.

### Requirement: Memory relevance and limits
Context SHALL use up to five memories selected by goal or participant match, importance, and recency. Keep up to 12 recent memories, 20 important ones, and 10 habits. Evict less important entries on overflow. Store milestones as flags. Keep up to 4096 processed event IDs in monotonic order and 256 recent sign requests for deduplication. Evict old entries. Links point to the journal with limited retention. Important facts also have their own snapshots.

#### Scenario: Cleaning up the magazine
- **WHEN** old magazine removed by shelf life
- **THEN** the meaning of an important milestone and belief remains in the memory snapshot without necessarily reading the remote event.

### Requirement: Memory of combat techniques
Heroes and mercenaries SHALL retain the observed techniques in the appearance of the enemy, the combat memory of the mercenary is used both in the squad and in the independent sortie after the restoration of conservation.

#### Scenario: The enemy holds the defense
- **WHEN** he saw the enemy's defense and could distract him.
- **THEN** if you're healthy enough, you can use distraction, and the next attack can break through the defense.
