# Simulation order

## Purpose
Authoritative game time and order of events ensure predictable combat, pause and application of asynchronous solutions regardless of the speed of the AI response.

## ADDED Requirements

### Requirement: Tick and order of events
The server SHALL use the 250 tick ms. Commands and interventions are processed before the game phases of the same tick. Then the AI results are applied with dependency verification, movements and trades are completed, a ready-made combat round is allowed, consequences are applied, the picture is published. The server saves the RNG and, when restarted, continues from the saved tick.

#### Scenario: Simultaneous sign and kick
- **WHEN** treatment and finished kick hit in one tic
- **THEN** treatment is applied before the round; the outcome is recorded once in server order

### Requirement: Portioned Dogon of Simulation
The server SHALL catch up with missed tics in portions no more than 400 in one synchronization call and continue to catch up with the following calls.

#### Scenario: Resume after downtime
- **WHEN** the world has accumulated more 400 missed tics
- **THEN** one request promotes it to no more than 400 ticks, and subsequent requests continue to catch up without blocking other worlds.

#### Scenario: Intervention during the Dogon
- **WHEN** the player sends a sign before the world catches up with the current time.
- **THEN** the server first brings the world to the actual tick and only then applies intervention.

### Requirement: The moment of recording the event
The server SHALL keep the actual time of the event separate from the active tick, and the order of events and the calculation of game timers are determined by game time.

#### Scenario: Break between sessions
- **WHEN** the following event is recorded after the game is resumed
- **THEN** its actual time reflects the break, and the game tick takes into account only active time

### Requirement: Day and night
The game day SHALL last 10 active minutes. The day from 05:00 to 23:00 takes 7 minutes of 30 seconds. The night from 23:00 to 05:00 takes 2 minutes of 30 seconds. The server determines the phase by the active tick and transmits it and the boundaries of the day in the image. The new world begins during the day. Self-driving mercenaries use the phase of the same world.

#### Scenario: Gone before dawn
- **WHEN** the player leaves at night and returns later.
- **THEN** the world shows the phase reached on the running server during the absence of the player.

#### Scenario: The evening catches the hero on the hike
- **WHEN** night-time
- **THEN** the hero and the mercenaries return to safety without a new fight, including from an unfinished group raid at the Archives, in the city and guild, they communicate, rest and be healed until dawn.

#### Scenario: Nighttime leisure
- **WHEN** the hero or mercenary has finished the conversation or had a drink of ale, and there is still time before dawn.
- **THEN** he chooses his next class, and the conversation at the table is free, and the hero can rent a room in the tavern and go to bed if he has enough money and time before dawn, and the mercenaries between trips visit the tavern or communicate in the guild.

#### Scenario: Combat Modifiers at Night
- **WHEN** fighting round is allowed at night
- **THEN** the monsters' attacks on 25% are stronger. This amplification does not apply to the training opponent. "Fatiguration" reduces the damage of the hero's attacks on the 25% and increases the combat damage they receive on the 50%. At dawn, the modifiers cease to operate.

#### Scenario: Resting in shelter at night
- **WHEN** A hero or mercenary spends part of the night resting indoors
- **THEN** and the health is slowly recovering, to the 15% maximum in a full night, and the open terrain, the road and the fight are not giving that recovery.

### Requirement: Authoritative Relocation
The server SHALL determine the path it's going to take, the hero's position, the moment it arrives, and the image provides the client with data to show the current path, and the loss of path availability causes the target to be recalculated or revised.

#### Scenario: Continuing on the way
- **WHEN** the hero moves through the field and the last tab closes.
- **THEN** the hero continues on the way, and the next picture shows the current section of the route.

#### Scenario: Loading in the middle of a continuous section
- **WHEN** the world of a hero or self-seeker loads in the middle of the path to the goal
- **THEN** the server recovers the trajectory, the tics of the beginning and arrival, the final target and the remaining stops. The transit nodes do not generate the arrival events, and the start of the foray is marked once.

#### Scenario: Changing path after sign
- **WHEN** the hero takes a sign in motion and the revision changes the goal.
- **THEN** the server starts a new path from the current position of the hero.

### Requirement: Fighting the Decision Barrier
The fight SHALL be discrete in rounds with continuous visualization. Active participants locally select actions on the state of the round. The opponent's decision is not available to them. The server allows the round after the minimum duration in 6 active tics when the election is ready, or at a total time in 3 seconds. Then, potions and protection, escape attempts, total damage and simultaneous defeats are stably applied.

#### Scenario: Slow response from the observer
- **WHEN** Jev is still preparing a proposal for the round
- **THEN** the simulation allows a round by local action, and the late response is recorded for comparison with the initial round and the audit.

#### Scenario: Simultaneous death
- **WHEN** after total damage, the hero and enemy have a 0 HP.
- **THEN** the reward of the enemy is calculated once, then the hero goes to the hospital with the usual fine.

#### Scenario: Round with satellites
- **WHEN** the hero has companions and a round is allowed.
- **THEN** the server uses support for them at the same time as the outcome of the round. After a successful escape, support is skipped.

#### Scenario: Pause after win
- **WHEN** the world is put on pause after victory.
- **THEN** the remaining body display time is measured by active tics and persists after resumption

### Requirement: Warning of dangerous reception
If a dangerous technique gives participants a chance to react, the server SHALL publish the observed preparation before selecting the action it affects. The condition indicates the threat and the associated permissible observations. The result is determined in the normal order of the round. Preservation holds the preparation, its duration and the fact of application.

#### Scenario: Continuation after restart
- **WHEN** peace is saved during the preparation of the boar's jerk and then loaded
- **THEN** the preparation is restored with the same remaining time. It gives the same reaction possibilities and resolves once. A late picture with a known outcome does not create a new warning.

#### Scenario: Movement without separate effect
- **WHEN** the opponent corrects the helmet or his lid bounces after a confirmed blow
- **THEN** the client is reproducing movement according to the event. It does not change the actions, the time of the battle or the damage.

### Requirement: The order of recording personal experience
The confirmed outcome SHALL update the personal memory and the simulation-side relationship, the replica context snapshot is generated by the server for the specific event, and the finished replica refers to the event and does not change the consequences.

#### Scenario: A late remark on defeat
- **WHEN** the battle ended in defeat, and the background response has not yet come.
- **THEN** the battle state, personal experience and relationships are already matching the outcome.

### Requirement: Changes in waiting time
The intervention SHALL disable the associated decisions of the not yet authorized round and initiate a review without extending the original deadline. The outdated response is rejected; when time is short, protection is used. AI wait uses monotonic real-time, game cooldown uses active time. Pause cancels the wait and marks the answers with outdated, and renewal creates a new deadline.

#### Scenario: Sign while waiting
- **WHEN** hero gets lightning before answering
- **THEN** the old decision is not executed, the second wait does not extend the round indefinitely.

### Requirement: Approach to the chest
The server SHALL approach the chest by active tics, opening after reaching the end of the approach and with the room open, the ordinary chest remains open until the end of the call, and the fight with facial expressions is tied to the chest.

#### Scenario: A picture during the approach
- **WHEN** the client receives the approach, return or combat phase with facial expressions
- **THEN** it shows the corresponding position of the hero in the room and the actual state of the chest.

### Requirement: Night shifts of citizens
Most NPCs SHALL rest at night, assigned duty officers have one half of the night, one NPC can go on duty for one half of the night, his personality and duty changes at night, the innkeeper can serve guests all night.

#### Scenario: On duty finished shift
- **WHEN** night-shift
- **THEN** the NPC leaves the workplace, the hero and the self-employed mercenaries check his presence when the service is rendered or the report is received, the pause and the download of the save save save time for the shift.
