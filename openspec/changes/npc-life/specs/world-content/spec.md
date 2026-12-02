# World and Content: Residents and Animals

## ADDED Requirements

### Requirement: The Merchant's Workplace
The purchase and sale of potions in the tavern and the services of the forge SHALL be performed when the corresponding NPC is working in its place. The innkeeper must work in the tavern around the clock. The forgeman comes on schedule.

#### Scenario: Employee resigns from post
- **WHEN** smith on break or still going to the workplace
- **THEN** the relevant transaction or repair is not available until the return of the employee.

#### Scenario: A hero needs a favor, but no employee
- **WHEN** the hero chooses where to buy or sell potion, sell equipment, repair or replace equipment
- **THEN** he SHALL choose visit after service only when the trader is working on the spot.
- **AND** if the merchant has left on the road, the hero SHALL check his presence upon arrival and postpone the deal until his return.
- **AND** for the sale of spare equipment, the hero SHALL consider the open market if there is no blacksmith.

#### Scenario: Overnight in a tavern
- **WHEN** at night, paid sleep conditions are met
- **THEN** hero negotiates with the innkeeper downstairs and can go up to the room

### Requirement: Residents without errands
The server SHALL have ten residents without errands and names, controlled by the same simple brain: day of business in the village, evening half in the tavern, night sleep, the picture should contain their appearance, occupation, place and transition to the `extras` field. The client should show residents by the positions of the server.

#### Scenario: Residents by day
- **WHEN** player looks at the village during the day
- **THEN** residents walk between the well, market, pier and courtyards, rather than standing still

#### Scenario: Settlement near the inhabitant
- **WHEN** player moves in near the resident
- **THEN** the resident occupies the same place and occupation as was visible from the surveillance camera

### Requirement: Replicas of residents
Villager lines SHALL be authored and appear when the hero passes within two meters, at most once per villager per in-game hour. Villagers SHALL NOT trigger hero decisions.

#### Scenario: Hero walks by
- **WHEN** the hero passes two meters from the resident at the well
- **THEN** the author's line of the resident sounds, and nothing is added to the journal

### Requirement: Animals without brains
The cat, the dog and the chicken SHALL remain the client's functional logic: sleep at fixed points at night, hide in rain and thunderstorms, walk during the day, and they SHALL NOT have any intelligence or recordings in the picture.

#### Scenario: Night and Rain
- **WHEN** nightfall or thunderstorms begin
- **THEN** A cat sleeps on a porch, a dog in a booth, a chicken in a henhouse, and in a thunderstorm all three hide.
