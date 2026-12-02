# Challenge to the arena

## Purpose
A standalone duel with personal consequences for the hero, which the player can cause when stocked with 75 Prana.

## ADDED Requirements

### Requirement: Challenge and interruption of the class
The client SHALL show the reason for the call button not being available. With 75 prana stock and the recharging completed, the server must take the call from any location. The call must immediately interrupt the activity, path, recovery and participation in the group. The hero stays in place until the end of the four-second search, then transferred to the arena. Things and the progress of the orders are saved. Current trust does not limit the call.

#### Scenario: Prana smaller than 75
- **WHEN** the player tries to summon the hero to the arena with a margin less than 75 Prana.
- **THEN** challenge declines. Current occupation and resources are retained

#### Scenario: Interrupting the battle
- **WHEN** the player calls up a hero with 75 Prana during a routine fight.
- **THEN** the normal fight stops, the hero stays in place for four seconds with the search effect, then appears in the arena.

### Requirement: Recharging the arena call
After a victory, defeat, or draw, the server SHALL ban each contestant from calling again for three hours in real time from the end of the fight. The button must use the same circular indicator as the sign buttons, showing its remaining share of recharging.

#### Scenario: A new challenge after the battle
- **WHEN** the hero again has 75 Prana, but less than three hours have passed since the end of the fight.
- **THEN** the button is disabled, the server rejects the new call without debiting, and after three hours, the button is again available with sufficient prana.

#### Scenario: Pause, tab closure or restart
- **WHEN** the player returns to the hero after a pause, closing the tab or restarting the server
- **THEN** reloading is counted from the initial time of completion of the battle

#### Scenario: Technical cancellation
- **WHEN** the match is cancelled before the result is fixed.
- **THEN** cancellation does not trigger recharging

### Requirement: Selection and Launch
The server SHALL create a match, write off 75 Prana and reduce trust to no more than 15 points and no less than zero. In the search, another hero or a free suitable adventurer may become the opponent. In the absence of candidates, the server must provide a separate sparring partner.

#### Scenario: Re-calling
- **WHEN** the request with the same identifier comes again, including after updating the page.
- **THEN** the server returns the same receipt.

### Requirement: Autonomous match
The simulation SHALL be a 1 1 battle with the equipment and combat skills of the participants. Satellites, pets and divine signs are not involved. For the pilot, equipment is maintained, personal expenses and property do not pass between participants. Defeat stops the fight to death. The match has a limit of duration.

#### Scenario: A sign during the fight
- **WHEN** player tries to interfere in an active fight
- **THEN** the server rejects the sign without writing off, and both sides continue to fight under the general rules of round resolution.

#### Scenario: No one won
- **WHEN** both participants reached a stoppage condition in one round or the time limit expired without a winner.
- **THEN** the server records a draw, gives a result without a prize and releases both participants.

### Requirement: Arena outcome and return
The server SHALL record the duel outcome, rewards, trust change, and participant return once. A win grants a reward comparable to a regular quest and partially offsets the trust penalty. Defeat and draws retain the penalty. The arena skips regular loot, quest progress, and ordinary combat trust calculations. On return, the hero resumes their activity or recovers.

#### Scenario: Won
- **WHEN** hero wins the fight
- **THEN** he gets a prize once from the arena and a piece of lost trust, and the prize is not written off from the opponent, and when you write off the trust, the final value stays below the level before the call.

#### Scenario: Defeat mid-campaign
- **WHEN** the hero loses with an active assignment
- **THEN** he returns to the guild alive, with his belongings saved and the progress of the errand. With zero health, the hero stays with 1 HP. If he needs treatment, the hero recovers according to normal politics.

### Requirement: Match and Prana Recovery
The server SHALL save the participants, the course and the outcome of the fight. The state is restored from the saved round without repayment or reward. In case of an irreversible technical failure without a confirmed outcome, the cancellation returns the actually written off prana within the usual maximum and frees the participants. After the match, the replenishment of prana is subject to the usual rules of prayer.

#### Scenario: Leaving the game or restarting
- **WHEN** the player closes the tab or the server restarts after writing off
- **THEN** when the tab is closed, the game continues or shows the saved result, the technical cancellation does not create a win or a reward.

#### Scenario: Repeat technical cancellation
- **WHEN** the match cannot be restored and the server reprocesses the cancellation.
- **THEN** prana and the trust that was actually written off return once, participants return to their original locations, interrupted classes are completed.

#### Scenario: Restoring Prana between fights
- **WHEN** after the arena, the hero chooses a prayer for a personal motive.
- **THEN** prana is awarded according to the usual rules, including if the reserve is already above half, the outcome of the match and the missing Prana do not assign the hero a visit to the temple.

### Requirement: A duel in the diary
The diary SHALL link the call, the contestants, the key moment of the fight, the outcome, the reward and the change of trust in one episode. The hero and the local opponent can later remember the real outcome. DeepSeek can draw up a replica, and the facts and consequences are determined by the server.

#### Scenario: Meeting after the fight
- **WHEN** the hero re-meets the adventurer with whom he recently fought in the arena
- **THEN** the line may refer to the confirmed move or the outcome of the match. Without the narrator, the episode card remains readable.
