# Player and session

## Purpose
Creating a single hero, observing and preserving the session world without direct control of the characters.

## ADDED Requirements

### Requirement: Creating a Hero
The system SHALL allow the player to specify only the name and gender of one character in the personal world. Character and abilities are independent of name or gender; the name is not transmitted as an AI instruction. The rest of the parameters are assigned by the system.

#### Scenario: The game's start
- **WHEN** player confirms name and gender
- **THEN** create a hero without a class, individual inclinations and a personal world; no choice of characteristics, class and starting tactics

### Requirement: Monitoring instead of Control
The client SHALL provide surveillance, camera control and two normal "Do Good" and "Do Bad" signs. Next to the signs are the [call to the arena](../arena-duel/spec.md), available in the guild under security conditions, and the [universe in the hero](../hero-possession/spec.md). Direct commands of movement, combat, purchases, equipment and text voice are absent.

#### Scenario: Watching the fight
- **WHEN** hero enters
- **THEN** the player may observe and intervene, but not choose the target or order to withdraw.

#### Scenario: Watching the match
- **WHEN** hero
- **THEN** player watching autonomous combat, signs and re-call unavailable

### Requirement: Session persistence
The server SHALL store state, plans, memory, habits, random state and events, along with the time recorded. The individual world continues to simulate on the running server after the browser is closed. When you restart, the world loads from a recorded tick. The server downtime does not turn into game tics and rewards.

#### Scenario: The Return
- **WHEN** the player returns to his world
- **THEN** it gets the current state of the simulation. The server takes into account the real-time drop in trust from the last visible activity or sign received. In a compatible save without an activity mark, the countdown begins on the first reading.

#### Scenario: Second tab
- **WHEN** the same player opens the second tab
- **THEN** the server does not create a second simulation or double events or costs.

#### Scenario: Resuming the trek
- **WHEN** player returns after closing tab during hike
- **THEN** the client receives current items, errands, target, open paths, group composition and chest condition.

#### Scenario: Loading Conservation During Resurrection
- **WHEN** a compatible save contains an unfinished resurrection with an old position in the temple.
- **THEN** heroes continue to wait in hospital with the rest of the old timer

#### Scenario: Downloading before life priorities emerge
- **WHEN** a compatible save is open without new fields of personality and relationships
- **THEN** the server recreates the traits, experiences, beliefs, the missing profile gets reproducible values, the relationship starts with a neutral value, the name mercenary gets the same priority on the solo hike and in the group.

### Requirement: Isolation of Conservations
Backend SHALL link the world to the owner's server-verified session and exclude access to someone else's save. The Minimum MVP uses a guest session without having to register.

#### Scenario: The Alien World
- **WHEN** the client requests another owner’s world
- **THEN** server rejects request

#### Scenario: Deal in the Guild
- **WHEN** heroes buy, sell or exchange an item from an adventurer.
- **THEN** both parties and their reserves belong to the same sessional world.

### Requirement: Aggregation of activity
The server SHALL run one simulation for each compatible save while it's running. The new world starts ticking after it's created. The visible tab extends the surveillance lease to 5 seconds. Heartbeat is received by tab_id and increasing number. When you hide the tab, its lease is terminated. Battle, prana, cooldown, and respawn times use server tics.

#### Scenario: Two tabs
- **WHEN** one is hidden, the other is ready and active.
- **THEN** the world continues the same simulation, and after the last tab is closed, the hero and the mercenaries continue to act, and the player returns to see their current progress.

#### Scenario: Watching the Hero
- **WHEN** one or more finished tabs are visible
- **THEN** accounting for surveillance for trust counts tick with valid visible lease once

### Requirement: Limiting tabs
The server SHALL store no more than 8 tabs on the world. A new tab over the limit displaces the oldest by lease date. Rotten leases are deleted when the next heartbeat.

#### Scenario: Including beyond the limit
- **WHEN** the client opens the ninth tab.
- **THEN** the oldest tab is replaced, and the new one continues the observation without error.

### Requirement: The Depth of the Events Journal
The world event log SHALL keep no more than 20 000's latest entries. The facts needed for further simulation after pruning (learned skills, boss attempts, waiting sign) are kept separate from the journal.

#### Scenario: A Diary Beyond History
- **WHEN** the client requests a page older than the log depth saved.
- **THEN** the server returns a blank page without error, and the records already shown remain with the client.

### Requirement: Launch and Recovery
The client SHALL pass checking → loading → ready or recoverable_error. The name contains 2–24 visible characters after trim, without control characters and markup. The displayed name is shielded. The start explains the autonomy of the hero and two usual characters. Browser, download and communication errors are shown with repetition without resetting save.

#### Scenario: The download error
- **WHEN** asset failed to load
- **THEN** the player can reboot the same world, and the server continues the simulation.

### Requirement: Guest access
The MVP SHALL use the owner's guest cookie and explain that its loss terminates access to the world from the browser. In the absence of a cookie, the creation of a hero is suggested, and the player can start again after confirmation.

#### Scenario: Loss of cookies
- **WHEN** users return without an ID
- **THEN** it gets a clear message about a new guest access, not someone else's save.

#### Scenario: A new hero instead of the current one
- **WHEN** the player confirms the action of the "New Hero"
- **THEN** the current tab goes back to the form with the name and the gender, and the server saves the old world, and the new world is created after the form is confirmed.

### Requirement: Preserving Exit and Training
The save SHALL contain the plan number, known geometry and passages, the state of the chests, the strength and remnant of the combat effects, the stages of the campaign to the fortress, the ranks of pets, ammunition and the state of independent satellite campaigns.

#### Scenario: Restart at a closed chest
- **WHEN** the server loads the save recorded during the approach
- **THEN** the hero continues the same approach, and the outcome of the discovery and the rewards are counted once.

#### Scenario: Restart after completing the goal in Archives
- **WHEN** the server loads a group raid with the completed target and the remaining opponents.
- **THEN** the current team, the orders completed and accepted and the results of the sweep are retained.
