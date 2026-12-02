# Spacious interiors - design

## Context
The sizes and points of visit are set in `TOWN_BUILDINGS` and `TOWN_VISITS` in `hero_remote/terrain.py`. Interiors, NPC posts and coordinates of the six tables of the tavern are set in `godot/town.gd`. The review scene allocates seats according to the current occupations of the characters.

## Goals / Non-Goals
Goals:
- There is enough room for everyone who comes there legally.
- rooms are read as rooms: walls, doors, different purposes;
- The hero doesn't end up in an NPC ring.

Non-Goals:
- The building is above two and the basement (except for the existing cellar).
- new furniture as separate models of Meshy – furniture is assembled from existing accessories and procedural forms;
- Changes in the number and roles of NPCs, new route points on the server: rooms are the client’s business, server spaces remain (`tavern`, `tavern_upper`, at home);
- individual placement in each house.

## Decisions

### 1. Dimensions and rooms

| Building | Now, m. | Will, m. | Rooms |
|---|---|---|---|
| tavern | 7,3 × 5,2 | 12 × 8 | below: hall 8 × 6 kitchen 3 × 3 senii 2 × 2 stairs; upstairs: corridor, hero room 3 × 3 common room 4 × 3 three beds, pantry 2 × 2 |
| town hall | 5,0 × 3,75 | 9 × 7 | 6 × 5 room with board and two tables, 4 × 3 room |
| temple | 4,28 × 3,63 | 8 × 7 | 5 × 5, back room 3 × 3 |
| smithy | 4,75 × 3,68 | 9 × 7 | 5 × 5, 3 storeroom × 3 |
| hospital | 4,5 × 3,8 | 9 × 7 | six-bed 5 × 5, 3 × 3 dressing room |
| 1–4 | near 3,8 × 3,4 | 7 × 6 | common room 4 × 4, bedroom 3 × 3 |
| ferryhouse, quarry office | 3,45 × 2,9; 3,65 × 3,0 | 5 × 4; 6 × 5 | room-room |
| guild | Reception, board, training room, study | board room ≥ 10 × 8, training room ≥ 8 × 6, office 5 × 4, reception 5 × 4 |

Partitions are surface-style boxes (`surfaces-and-biomes`): wood plaster, 1,1 m doorway with no doors (arch doors), height as the outer walls. Tavern staircase - two marches with a platform; railing at the top. Furniture: six tables of four seats and six stools at the counter in the hall, a rack along the wall, a hearth; beds at the top - from the existing model of the bedroom, one for the hero's room and three in the general.

### 2. Capacity

| The premises | landing | stand-up |
|---|---|---|
| tavern | 30 | 10 |
| boardroom | 16 | 10 |
| temple | 10 | 6 |
| town hall | 6 | 6 |
| house | 3–4 | 2 |
| hospital | 6 bed | 4 |
| smithy | 4 | 6 |

Those who do not fit in the tavern, go to the guild, on the benches of the arena or home - decide a simple brain on the fact of capacity. The hero and his companions get seats at one of the common tables. The arrangement is described in [common-table requirements](../visual-polish/specs/character-activity/spec.md#requirement-common-tables-in-the-tavern).

### 3. Personal space
Each room has seating and standing points. The space of stools determines the distance at the shared tables in the tavern. For free positions outside the shared tables, the step of 1,2 m is retained, the distance of 1,5 m to the hero for the NPC out of interaction and the passage of 0,6 m.

### 4. Navigation inside
Each interior has a walking graph: rectangles of rooms and door assemblies, no more than twelve knots per interior. The client leads the model by graph (finding the path through the nodes) and in a straight line inside the room; no one walks through the walls. In the first person, the camera encounters walls and partitions (simple boxes), doorways are passable.

In the tavern, a straight march along the west wall rises to the 2,35 m behind the 14 steps. The second floor floor is interrupted by a stairway with railings. The passageway is open from the side of the platform. From the common corridor, individual doorways lead to the hero's bedroom, the common bedroom and the pantry. The path to the second floor, the door knot and the bed surface is set by `TAVERN_LAYOUT`.

### 5. Plan for the village
The buildings diverge so that between any two there is no less than 4 m. The square remains the center, the tavern grows towards the alley and leaves the town hall and the temple; streets (`STREET_LOOPS`), roads (`ROADS`), points of visit (`TOWN_VISITS`), props and watch posts are attached to new coordinates. The boundaries of the map do not change; the surroundings and hunting grounds do not move.

### 6. Entrance display
As now: the outside of the building is hidden, the interior is shown; with partitions, the view of the "slice" from above shows the rooms simultaneously. The ceiling at the top of the tavern is hidden so that the surveillance camera can see both floors (upper - in displacement, as today).

### 7. Tasks for ImageGen
Three types of "how to become" are added to [imagegen-textures.md](../surfaces-and-biomes/references/imagegen-textures.md): the tavern hall, the top floor of the tavern, the room of the house.

## Risks / Trade-offs
- Shift coordinates move the tests of the plan and routes: re-exhibited after measurements long runs.
- More geometry in the frame: partitions and furniture copy, the measurement of the frame in the most filled tavern is mandatory.
- Two floors in one scene in the first person: the ceiling is hidden only from the surveillance camera.

## Default-accepted (controversial)
- All dimensions and capacity from the tables.
- The tavern has one straight staircase.
- For free positions outside the shared tables, the 1,2 step m, the distance of 1,5 m to the hero for the NPC out-of-course and the passage of 0,6 m.
- Furniture from existing accessories and procedural forms.
