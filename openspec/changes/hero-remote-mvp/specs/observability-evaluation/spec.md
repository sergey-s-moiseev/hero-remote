# Budgets and verification

## Purpose
Measure autonomy, behavior quality, and costs before scaling content and player numbers.

## ADDED Requirements

### Requirement: AI accounting
The system SHALL take into account separately by decision/narrative roles and by actual provider requests, input and output tokens, cash hits if available, delays, errors, repetitions and cost per hour of active world.

#### Scenario: Tariff change
- **WHEN** updated pricing provider
- **THEN** new calculations use the new tariff, and historical costs retain the original basis.

### Requirement: Daily report on AI spending
The admin SHALL show the last 30 of UTC calendar days. For each day, you can see the confirmed value, the remaining reserve, input and output tokens, and the number of requests without token data.

#### Scenario: Request without token usage
- **WHEN** the supplier confirmed the cost of the request without the number of tokens
- **THEN** the cost is included in the amount of the day, and the request is marked as a record without data about tokens.

#### Scenario: Cost in player settings
- **WHEN** the player opens the section "AI expenditure" in the settings
- **THEN** the price and reserve of each service are shown in US dollars with two decimal places.

### Requirement: Reasons for decisions
For meaningful choices, the version of the state and model, the permissible options, the selected action, the source of the DecisionProvider or habit, the reason for the revision and the result SHALL be retained.

#### Scenario: Undoing the loop
- **WHEN** hero repeats the wrong path
- **THEN** the journal allows you to identify the plan, habit, or response of the AI that caused the replay.

#### Scenario: Comparison of Combat Solutions
- **WHEN** Jev has finished overseeing the selection of the game hero
- **THEN** the `combat_observation` event contains the fight, round, audit, health of participants, valid options, local action, model proposal for a valid response and information about the request.

### Requirement: Comparison of modes
The audit SHALL compare DecisionProvider in a significant election, DecisionProvider with a continuation of plans and DecisionProvider with plans and habits on the same starting scenarios.

#### Scenario: Comparison
- **WHEN** number of requests
- **THEN** in parallel, individuality, reaction to signs, lack of loops and class distribution are checked.

### Requirement: Acceptance of MVP
Acceptance SHALL confirm a full autonomous cycle, distinguishable characters, memory retention, both responses to intervention, specialization, dungeon with boss or recovery from defeat, session preservation, and measured cost.

#### Scenario: End-to-end launch
- **WHEN** control play session performed
- **THEN** a log of events, a record or observation of behavior, and a cost report; unfinished steps are not marked by completed

#### Scenario: Regression of treks and equipment
- **WHEN** change the rules of quality, strength, tasks or combat
- **THEN** local check covers level-dependence, item-wearing bonus, removal of broken item, preservation of group and chest, and inaccessibility of rare target alone

### Requirement: The environment budget
Before external access, the system SHALL have a total daily environment and sublimite limit of both providers, an active world limit and a limit for creating guest worlds. The reserve for the maximum cost of the request is held atomically until the response is answered and checked against use; the unknown total cost is maintained conservatively. Decisions take precedence over the narrator. Limits and initial values are defined in mvp-rules.md.

#### Scenario: Approaching the cumulative limit
- **WHEN** proven costs and open reserves, together with the following request, will exceed $4,75 for Jev or $9,50 for DeepSeek
- **THEN** the journal rejects the new reserve of this provider. The stand uses a local solution or an author's replica.

#### Scenario: Lots of guests
- **WHEN** the number of active worlds has reached the limit
- **THEN** A new world awaits without AI; the one-world limit does not allow the total limit to be exceeded

### Requirement: Measurable assessment of habits
The stand SHALL be used 12 fixed situations × 5 character profiles × 10 seed in each of the three modes, the same rules/model/prompt versions. Compare the cost of an hour and a completed cycle, the proportion of completions, dead ends, delays, reactions to signs and behavior differences. The hypothesis. 3 × is checked only when the completions are reduced no more than 5 percentage points, the growth of the median duration is no more 20% and the absence of invariant errors.

#### Scenario: False economy
- **WHEN** the cost has decreased, but the heroes are more often standing still.
- **THEN** optimization does not pass acceptance on progress even with savings 3×

### Requirement: Identity and Memory Check
In three pre-labeled risk/prey/research situations, the expected direction of profile differences at least per 20 percentage points SHALL be observed. For associated memories, additional memory ablation is performed; re-warning changes the revision share to at least 15 points. These are the start-up criteria for the stand, subject to explicit adjustment based on the results, not a hidden reduction of the threshold.

#### Scenario: Memory doesn't affect
- **WHEN** with the memory on, the results coincide with its disconnection
- **THEN** the mechanism is not considered verified even with a variety of diary texts.

#### Scenario: Re-hiring under the same conditions
- **WHEN** the test substitutes the same contract, composition and condition for one mercenary, changing only the previous experience of joint campaigns.
- **THEN** in a border situation, the local solution may change. Re-delivery of the same episode does not increase the ratio a second time.

#### Scenario: The Personal Context of the Remark
- **WHEN** checking replaces DeepSeek transport and requests hero replica or NPC
- **THEN** it confirms the transfer of the profile and associated memories of the speaker, the accepted replica appears separately from the server fact, the quality of the paid generation and its cost are checked separately.

### Requirement: Acceptance of surface research
The reception SHALL use the same seed and active time window for the initial and extended campaigns. Without models, the hero learns about local affairs, visits several precincts and passes at least one errand outside the guild for a run. The series covers four precincts. The stand measures unique locations, route repeats, directions of received orders and local changes.

#### Scenario: The scenery doesn't change the route
- **WHEN** new places appeared on the map, and the hero continues to take and hand over errands only in the guild.
- **THEN** examination is not carried out
