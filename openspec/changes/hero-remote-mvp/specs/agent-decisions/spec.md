# DecisionProvider and Habits

## Purpose
Event autonomous decision-making by all characters with the continuation of plans and repetition of personal experience.

## ADDED Requirements

### Requirement: Distribution of decisions
All acting characters SHALL use DecisionProvider for new meaningful choices, personal habits for valid repetitions, and code for execution. The system does not ask for AI for each step or frame.

#### Scenario: Movement
- **WHEN** the character has already chosen to go to the tavern and the conditions have not changed.
- **THEN** the route is executed without new requests for each step.

#### Scenario: Solutions at the local stand
- **WHEN** server is running without an external budget
- **THEN** Python selects hero, NPC, satellite, and adversary actions according to local rules. Background bystanders and animals use Godot's visual routes.

#### Scenario: Peaceful Choice through Jev
- **WHEN** peace budget included and multiple actions available to the character
- **THEN** Jev can choose an errand, a prayer, a deal, a group size, a satellite participation, a class between sorties, a change in an urban NPC, or a direction at a fork. The query contains traits and relevant observations of a particular character.

#### Scenario: SPC selects an assignment to the recipient
- **WHEN** guild, innkeeper or scribe choose from several permissible assignments for the hero or independent adventurer.
- **THEN** the query on behalf of the queryer contains the recipient, his level, class, rank, recent assignments and available options.

#### Scenario: Reserve when selecting an assignment
- **WHEN** Jev is unavailable or its limit is exhausted and DeepSeek’s time and budget remain
- **THEN** deepSeek can choose from one of the same options, and the query is included in the DeepSeek limit, which is shared with the narrative, and if there is no timely, suitable response, the local version is used.

#### Scenario: One action or a familiar route
- **WHEN** A single action or route is already covered by the applicable habit
- **THEN** the server continues to follow local rules without a new external request.

### Requirement: Limited selection
DecisionProvider SHALL obtain observable status, traits, life priority, temperament, personal memory, scene-related relationships, and clearly permissible actions. The server checks the outcome and calculates the consequences. Local policy uses appropriate parameters under the same constraints of the world.

#### Scenario: An outdated answer
- **WHEN** while the answer was expected, the target disappeared.
- **THEN** the server discards or revises the result without performing an unacceptable action.

#### Scenario: Preparing for a Rare Task
- **WHEN** he has an epic or legendary errand and he assembles a band.
- **THEN** the server offers a set of satellites and selects the available candidates based on the role of the hero, prioritizes the missing tank, the healer and the fighter, in combat, the available actions of the satellite depend on its role.

#### Scenario: Rehiring
- **WHEN** several free satellites of the same role
- **THEN** he's a hero who looks at a satellite that he's more likely to be, and the answer to the invitation uses the character, the condition, and the experience of the mercenary himself.

#### Scenario: The decision to change
- **WHEN** mobile City NPC Chooses Work or Break
- **THEN** the choice may take into account fear and attitude towards a familiar visitor in the workplace, the result of the prior request applies if the terms of the shift and the relationship in the context remain relevant.

### Requirement: Interrupted plan
A plan SHALL have a purpose, an action, a condition of completion and interruption, and a new threat, an unavailability of the target, an important intervention, or a significant change in resources will initiate a review.

#### Scenario: Threat on the way
- **WHEN** during peaceful displacement, there is a danger
- **THEN** the route is no longer blindly executed; the character chooses the reaction.

### Requirement: Selecting the purpose of the sortie
After resting, passing an errand, or a meaningful lead, the hero SHALL compare the achievable goals from known contracts, local affairs, intelligence, and city occupations. The simulation tests conditions, routes, resources, and threats. The evaluation takes into account distance, risk, reward, character, and experience. Recent visits reduce the attractiveness of the place. Unfinished business, open services, and familiar NPCs give reason to return.

#### Scenario: Significant options
- **WHEN** the hero has two or three substantially different and feasible options.
- **THEN** the simulation may request Jev once for this target selection within the current limits.

#### Scenario: Choices when Jev is off
- **WHEN** he is rested, knows about several things that can be done and Jev is unavailable.
- **THEN** local policy selects the target based on the nature, health, state of affairs and visits, and the same policy applies when the provider refuses or the request expires.

### Requirement: Continuing the purpose of the raid
The target selected SHALL be maintained between the intermediate nodes and when loaded. The transitions between nodes follow the plan. The hero revisits the target when there is a significant change in circumstances, including a wound, a path closure or a new find.

#### Scenario: On the way to the lake
- **WHEN** the hero chose a meeting with a boatwoman and reached a fork near the road in the dungeon
- **THEN** the hero continues to the lake while the target and route remain available.

#### Scenario: The Next Target in a Group Fork
- **WHEN** the group meets the next enemy in the Archives.
- **THEN** the hero can use the potion at 60% health or below if treatment is available. Before entering the battle, the simulation checks the suitability of the equipment and the ability to maintain a margin of health for retreat after the expected damage.

#### Scenario: Day fight remains feasible
- **WHEN** in group combat in the Archives there is a combat-ready satellite, suitable equipment and enough health for the remaining battle and a reserve for withdrawal.
- **THEN** as the threat grows or night falls, escape is available again.

### Requirement: Personal habit
The habit SHALL store the applicability conditions, the action from the authorized directory, the origin of the DecisionProvider solution, the observed results and the revision conditions, and the system checks its conditions with each application.

#### Scenario: Habitual Selling
- **WHEN** hero returns with normal rubbish without new circumstances
- **THEN** can repeat the sale without DecisionProvider

#### Scenario: A Valuable Item
- **WHEN** in the backpack appeared unknown potentially useful object
- **THEN** the habit of selling junk doesn’t automatically sell it.

### Requirement: Rethinking habits
The system SHALL weaken or reverse the applicability of a habit in the event of an unexpected outcome, change in abilities, an important memory, or a related intervention. Curiosity can cause a rare re-examination of a familiar safe situation once per episode.

#### Scenario: An unexpected outcome
- **WHEN** the usual tactics fail to achieve the expected result twice.
- **THEN** the system initiates revision and does not repeat it indefinitely.

### Requirement: Important Elections
The first class choice, the first boss encounter, and meaningful divine intervention SHALL pass through the new DecisionProvider solution, not just the cache of habits.

#### Scenario: Class selection
- **WHEN** conditions of specialization
- **THEN** decisionProvider is called; saving on habits does not replace this choice

### Requirement: Refusals and budgets
Backend SHALL limit repetitions, detect cycles, have timeouts and budgets. When DecisionProvider is unavailable, an acceptable old plan or safe temporary action is executed; an irreversible milestone is postponed.

#### Scenario: Service not available
- **WHEN** decisionProvider returns the error
- **THEN** no endless repetitions, teleportations, or accidental class changes; the cause of degradation is fixed

### Requirement: Model-independent contract
The DecisionProvider combat SHALL use Jev as the primary adapter and DeepSeek Flash as a backup for technical failure. Both choose from the same end catalog. Jev is used for peaceful solutions with a local backup option. Jev chooses option_id, uniquely associated with action_id, reason_code and, if necessary, interpretation_id. DeepSeek in combat mode returns the normalized structure to JSON with the disabled. The narrator receives a separate context and budget.

#### Scenario: Reserve in case of Jev abandonment
- **WHEN** Jev is not available and the total deadline and budget reserve remain
- **THEN** no more than one DeepSeek backup call is executed; only one valid current decision_id response is applied

### Requirement: Watching the fight
The simulation SHALL execute local combat decisions. Jev can suggest action for the player in the background. The comparison event contains the initial round, revision and both actions. The completion of the round is independent of the response.

#### Scenario: Familiar tactics
- **WHEN** one tactic yielded results in comparable rounds of three different fights.
- **THEN** and so, in comparable rounds, you don't need to ask anymore, and changing the appearance of the opponent, the health, the equipment, the known techniques, opens up a new context.

### Requirement: Time and Budget for Peaceful Solutions
The server SHALL wait for a peaceful solution up to 2,5 seconds in total, including a backup call when selecting an order.
Confirmed costs and unclosed reserves SHALL be summed up by provider. New requests stop at 95% from $5 for Jev and $10 for DeepSeek. Local policy is used in different episodes for a comparable peaceful solution after three local choice matches with the provider's response.

#### Scenario: A Reservation Peaceful Solution
- **WHEN** the deadline expires, the answer is unsuitable or the limit is exhausted
- **THEN** the character continues on local politics

### Requirement: Changing policy decisions
When a decision-policy change is made, the system SHALL recheck active plans and disable habits of the old policy until further confirmation. Personality and memory are retained. The responses of the loser of one decision_id do not apply again.

#### Scenario: The Late Main Response
- **WHEN** the reserve has already completed the selection, and the main answer came later.
- **THEN** late response does not apply or change memory; costs of both requests are taken into account


### Requirement: Validation of response
The query SHALL contain decision_id, actor_id, observation, motive codes, and a finite set of options. The normalized adapter response contains only action_id and reason_code; for the sign, another interpretation_id of compatible variants. Unknown fields of normalized structure, incorrect types, empty/cut JSON and inaccessible action are rejected. The number of the result is determined by the code. Textual self-assesstion confidence is not used as probability.

#### Scenario: Infidel JSON
- **WHEN** the model returned an unknown action or an empty response.
- **THEN** the answer does not change the world; a limited waiver regime applies.

### Requirement: Time and relevance of choice
For a single character, there SHALL be no more than one incomplete logical choice. Preconditions include goal, character state, observed threats, version of rules and plan. Changing an unrelated NPC does not invalidate the response. Repeat is permissible once for a transport failure/failure response within the general term; automatic SDK replays are limited to the same budget.

#### Scenario: An Unrelated Event
- **WHEN** the innkeeper changed his occupation while the hero chose action in the forest
- **THEN** A valid response is accepted if the preconditions have not changed.

### Requirement: Forming a habit
The habit SHALL be established after three completed successful applications of the same action, confirmed by DecisionProvider in different episodes with one key. Key: situation family, type of target, threat level, range of health, availability of exit/potion, goal, versions of equipment and rules. Precise preconditions are tested additionally. Two unexpected outcomes in a row turn off the habit until a new choice; the new sign disables the associated habit immediately.

#### Scenario: A new threat
- **WHEN** the key is similar, but there is an additional enemy.
- **THEN** accurate testing prohibits the habit and initiates new choices.

### Requirement: Protection from inaction
Three repetitions of the goal/action pair without progress in the 60 active seconds SHALL terminate the plan, block this pair on the 30 active seconds and create one new choice with available alternatives. If the provider fails completely, the hero waits in safety or defends according to the rules of combat; this outcome is marked by a fallback and does not teach the habit.

#### Scenario: Loop
- **WHEN** he repeated the attempt to pass through the closed door.
- **THEN** the plan stops and the API repeats don’t grow indefinitely.

#### Scenario: Weakened opponent
- **WHEN** attack can finish off the enemy and the hero will withstand the strongest retaliatory blow
- **THEN** hero chooses from the available final attacks. In a mortal threat, retreat remains permissible.
