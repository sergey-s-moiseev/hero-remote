# Visual style and game screen: dungeon fog

## ADDED Requirements

### Requirement: The deep fog in the dungeons
In the dungeons SHALL include a fog depth with the color of the background darkness: in the universe visibility about 9 m, from the surveillance camera - about 26 m Outside of visibility should remain only the color of the background. the surface and interiors of the city should remain fog free.

#### Scenario: The Emergence in the Archives
- **WHEN** player takes over the hero in the Archives room
- **THEN** outside about nine meters, only darkness is visible; the surface behind the wall is not visible.

#### Scenario: Surveillance camera
- **WHEN** player looks at the archive from a regular camera
- **THEN** the current room and the adjacent corridor are read, the far rooms dissolve in the dark.

#### Scenario: Exiting the dungeon
- **WHEN** hero comes out
- **THEN** the fog is turned off, the surface is visible as before.

### Requirement: The cost of fog
The frame time in the dungeon with fog SHALL differ from the time without fog no more than on the 0,5 ms on the control scene.

#### Scenario: Measuring
- **WHEN** the performer compares the time of the frame in the same place of the Archive with fog and without
- **THEN** the difference is not greater than 0,5 ms
