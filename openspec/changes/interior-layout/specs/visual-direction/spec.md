# Visual style and game screen: spacious interiors

## ADDED Requirements

### Requirement: Approach to the table
The hero, the companions and the NPC SHALL approach the foot, and the seating position is activated after the approach is completed.

#### Scenario: Guest enters tavern
- **WHEN** the server already reports a conversation or a drink in the tavern, and the model is still completing the transition or going to the stool.
- **THEN** and the model keeps standing, and at the stool, she turns to the table and sits down.

### Requirement: Dimensions and rooms
The buildings of the village SHALL be sized according to the design.md table, and their interiors should be rooms with partitions, doorways and various purposes. The tavern should have a hall at least 12 × 8 m with a kitchen and hallway at the bottom and a corridor with three rooms at the top; in each house - a common room and a bedroom; in the hospital - a room and a dressing room.

#### Scenario: Evening at the Tavern
- **WHEN** twenty characters come to the tavern
- **THEN** all are placed in places in the hall, and the passage between them remains at least 0,6 m.

#### Scenario: Upstairs taverns
- **WHEN** hero climbs the stairs
- **THEN** he sees a corridor, two bedrooms with five beds and a pantry, and the sleeping guests lie on the designated beds.

#### Scenario: The adventurer goes to bed
- **WHEN** the server has started the adventurer’s rest, and the client still shows him the way up the stairs or bedroom.
- **THEN** the client completes the walk and turns on the sleep position at the designated bed

#### Scenario: Recovery in the medicine room
- **WHEN** A hero or adventurer awaits recovery in a medical facility
- **THEN** he's in an empty bed, and he's in the rest of the recovery, and the rest of the patients are choosing from the rest of the beds.

#### Scenario: Home
- **WHEN** player enters the archivist's house
- **THEN** sees a common room and a separate bedroom behind a partition with an opening

### Requirement: Personal space
Characters SHALL occupy marked points in increments of at least 1,2 m; NPC should stay no closer to 1,5 m to the hero's place if they are not suitable for the case.

#### Scenario: The Hero in the Hall
- **WHEN** the hero sits at the table and the room is full.
- **THEN** there is a free space around his desk, and no one is standing close to him.

### Requirement: Walking and the camera inside
Characters SHALL walk inside through doorways and SHALL NOT pass through walls. In the first person, the camera must collide with walls and partitions.; The doorways must be passable.

#### Scenario: From Kitchen to Hall
- **WHEN** tavern walks from kitchen to hall
- **THEN** it goes through the doorway, not through the wall.

#### Scenario: The universe in the room
- **WHEN** the player moves into the room and goes to the wall.
- **THEN** the camera stops at the wall and passes through the doorway.

### Requirement: Budget
The frame time in the most filled tavern SHALL differ from the current one at no more than 0,5 ms.

#### Scenario: Measuring
- **WHEN** the artist compares the time frame in the tavern with twenty characters before and after
- **THEN** the difference is not greater than 0,5 ms

### Requirement: Planning of the guild and archival gatehouse
The guild SHALL have a common hall, separate rooms and wooden doors, and the door of the archive gatehouse should open when the character approaches.

#### Scenario: Entrances of the Guild and Archival Watchtower
- **WHEN** A hero, searcher, or passing NPC approaches a wooden door.
- **THEN** the doors are turned on hinges to the threshold, the door closes when the passage is cleared, the route through the building passes through the opening.

#### Scenario: Common Hall and Separate Guild Rooms
- **WHEN** the player looks at the guild from above or is inside
- **THEN** the reception room, training room and the petty officer's office are separated by door walls, the central hall keeps free passage between the board, tables and private rooms, and the upper chamber has low partitions that leave people and objects visible.

#### Scenario: Guild and Archive Materials
- **WHEN** the camera shows the floor and walls of the guild, archival lodge or underground archive
- **THEN** so, if you look at the surfaces of the stones, they're very close to the color, they read the layout, and the large plates and the muted textures keep the joints visible, and the camera has fewer ripples.
