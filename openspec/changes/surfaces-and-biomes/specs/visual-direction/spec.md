# Visual Style and Game Screen: Surfaces and Biomes

## ADDED Requirements

### Requirement: Handwritten surfaces
The walls of houses and guilds, roofs, interiors and ground SHALL use seamless textures from the common package in the game's palette. The fine drawing should be undirected. The joints of boards, tiles and masonry should retain the pattern of the material. In the 10×10 square, the m tile SHALL NOT be read as a repeat.

#### Scenario: Guild and House
- **WHEN** the performer compares the frames of the guild and the house before and after
- **THEN** after you see the stone and guild tree, plaster and tiles of the house, not flat colors

#### Scenario: Tiering
- **WHEN** camera looks at a meadow ten meters in size
- **THEN** repetitive pattern of texture is not striking

### Requirement: Biomes are different
Each biome -- meadow, forest, road, coast, quarry and mountain -- SHALL have its own land texture, a large variation in the brightness and hue of ±12%, and a set of scattered objects. The biomes must be different at first sight without a signature.

#### Scenario: Forest and Coast
- **WHEN** camera goes from the forest to the coast
- **THEN** the earth changes from needles and foliage to sand, and a set of objects - from roots and mushrooms to fin and shells

### Requirement: Flooded cellar
The cellar SHALL show itself flooded: wet brick walls, a strip of streams up to 0,6 m, drops at six points in each room, puddles on the floor and standing water in the two lower rooms. The water plane of the surface SHALL NOT pass through the interior.

#### Scenario: Cellar room
- **WHEN** player enters the cellar room
- **THEN** you can see the streams on the walls, the falling drops with rings, the puddles reflecting the torch, and no plane of water cuts the room.

#### Scenario: The lower room
- **WHEN** hero enters the lower room
- **THEN** he's standing on his ankle in the water, and you hear footsteps on the water.

### Requirement: Budgeting of Surfaces
The package SHALL add no more than 2,5 MB to the web-assembly and no more than 0,5 ms to the frame time.

#### Scenario: Measuring
- **WHEN** the performer compares the assembly and time of the frame before and after
- **THEN** growths do not exceed 2,5 MB and 0,5 ms
