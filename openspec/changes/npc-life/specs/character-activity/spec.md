# Character Employment: NPC Schedule

## ADDED Requirements

### Requirement: Simple brain NPC
Each NPC SHALL be defined by deterministic rules on the server without reference to the model: game hour, role, sociability, weather, visitor presence and needs. The provider on a routine SHALL NOT be called.

#### Scenario: Spending on routine
- **WHEN** the performer reads the counter of appeals to the provider for the game day
- **THEN** related to the “routine” situation zero

#### Scenario: The same day in the same world
- **WHEN** the same seed lives on the same day.
- **THEN** every NPC chooses the same evening classes

### Requirement: Schedule
During the day, from 8 to 18, the NPC SHALL work with one break. On three designated evenings out of seven, the registered NPC with a shift schedule must choose between the tavern and the house due to sociability, company needs, mood and fatigue. At night, one of the three watchmen must patrol in turn. At night, from 23 to 7, the remaining NPCs sleep at home unless their role requires on duty or constant work.

#### Scenario: Evening at the Tavern
- **WHEN** 19 hours, the clerk had a tavern evening and the need for company outweighs fatigue.
- **THEN** his occupation is a tavern, and he walks there.

#### Scenario: Midnight
- **WHEN** 23 is coming in an hour
- **THEN** NPCs do not sleep at home, and the village is empty, except for the night watchman.

### Requirement: Permanent work in the tavern and guild
The innkeeper, the tavern waitress and the guild waiter SHALL stay around the clock at their workplaces, hours, weather and fatigue do not change their occupation.

#### Scenario: Tavern and Guild at Night
- **WHEN** hero arrives at night or loads save with old schedule
- **THEN** the innkeeper and the waitress work in the tavern, the guild waiter works in the hall at the errand board

### Requirement: Reactions to circumstances
In rain, fog and thunderstorms, the break SHALL take place at home. If fatigued, the 90 NPC with shift schedules should go to bed off schedule. NPC on the way SHALL NOT be counted in the workplace.

#### Scenario: Rain at half-time
- **WHEN** the blacksmith takes a break and it rains.
- **THEN** the break is at home, not on the street.

#### Scenario: The scribe goes home
- **WHEN** clerk comes home from work
- **THEN** you can't give him an order until he gets there and takes his place.

#### Scenario: Off schedule
- **WHEN** NPCs have not slept for more than a day
- **THEN** he falls asleep at 90 fatigue at any time.

### Requirement: Entering the house before bedtime
Residents SHALL take an accessible route to their home, including a shared home for multiple residents, and the client must show walking to the doorstep, hide the NPC inside while they sleep, and show it when they go outside.

#### Scenario: Resident finishes work on the street
- **WHEN** resident switches to sleep away from home
- **THEN** he goes to the house, he goes through the door, he hides inside.

#### Scenario: Resident wakes up
- **WHEN** resident
- **THEN** he appears outside, crossing the threshold on foot.
