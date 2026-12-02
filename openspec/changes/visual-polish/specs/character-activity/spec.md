# Placement of adventurers at common stops

## ADDED Requirements

### Requirement: Places near the board and in parking lots
Expectant adventurers SHALL occupy different stable positions near the Guild board and other suitable general stops. The choice of position should preserve the route and destination of the simulation. The scenario positions of the fight and the seats at the table should take priority over the parking lot.

#### Scenario: The band in front of the board
- **WHEN** A few adventurers stop at the errand board
- **THEN** each has its own place, the passage to the board remains accessible, and the next picture of the world retains the arrangement.

#### Scenario: Adventurer walks away from board
- **WHEN** adventurer goes on
- **THEN** it is moving from the occupied place to the existing route.

### Requirement: Common tables in the tavern
The hero, his companions and independent adventurers SHALL occupy vacant stools at common tables during the feast. The client should save their seats until the end of the lesson and at a new feast choose another place with a suitable free stool. The hero and his companions should sit at the same table. New feasts should prefer the table of the chosen interlocutor, if there are enough seats, then the table with other adventurers.

#### Scenario: Hero joins sitting adventurer
- **WHEN** the hero begins the feast, and at the table of the adventurer there are enough free seats
- **THEN** the hero and his companions can sit at the same table, and the camera is centered on the selected table.

### Requirement: Distinguishable group markers
The map SHALL push the adventurer's intersecting markers within the nearest neighborhood of the common point. The hero's marker must remain tied to his on-screen position.

#### Scenario: Group on a review scale
- **WHEN** the player reduces the scale and several adventurers are at the same landmark
- **THEN** their markers are visible near this landmark.
