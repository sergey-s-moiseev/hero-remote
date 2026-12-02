# World and Content: Village Plan and Capacity

## ADDED Requirements

### Requirement: Village plan
The village's buildings SHALL be no closer than four meters apart; the square should remain the center; the streets, roads, points of entry, props and watch stations should be attached to the new plan; the location and edge identifiers of the route should remain connected.

#### Scenario: Top of the line
- **WHEN** player opens up a map of the village
- **THEN** between any two buildings you can see at least four meters, and from the square you can walk to each building.

#### Scenario: Routes
- **WHEN** the performer checks the router after re-attachment
- **THEN** each seat is achievable from the square and the location identifiers have not changed

### Requirement: Capacity
Each room SHALL have a design.md capacity. The server must report the occupancy of the room; NPCs that do not fit in the tavern must be sent to the guild, to the arena benches or home.

#### Scenario: A crowded tavern
- **WHEN** tavern full-time
- **THEN** next NPC goes to the guild or home, rather than standing in the hall close to the others
