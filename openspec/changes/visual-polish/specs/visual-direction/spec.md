# Visual design of maps, surfaces and dungeons

## ADDED Requirements

### Requirement: Pictograms of maps and things
The map SHALL distinguish between the main types of landmarks with drawn pictograms. The hero card and the inventory should show the icons corresponding to the type of object. In the description, the color of the quality should be visible in the design of the icon and its frame.

#### Scenario: Guidelines on the General Plan
- **WHEN** on the map you can see the Guild, forest, dungeon and crossing
- **THEN** each type of landmark has its own silhouette

#### Scenario: Things in the backpack
- **WHEN** next to them lie a shield, a bow and a potion.
- **THEN** each item has a corresponding pictogram.

#### Scenario: Finds of different quality
- **WHEN** in the inventory, you can see things of different quality found nearby.
- **THEN** their icons differ in color quality, and silhouettes are read on a colored background

### Requirement: Readable minicard
The minicard SHALL draw the neighborhood of the hero in the resolution of its apparent size. The relief should use soft colors, roads and water should vary in color. The hero, path and accessible landmarks should be read over the relief. The presence of adventurers and satellites should be marked with markers without a name list.

#### Scenario: Small-scale orientation
- **WHEN** hero walks on the way to the crossing
- **THEN** the minimap shows its position, road and intersection with water.

#### Scenario: Weather and time of day
- **WHEN** the player hovers or focuses on the weather pictogram
- **THEN** the clue shows the current weather on the surface and the name of the event, if any, the clear weather sign is different from the clock, and the clues do not overlap the buttons.

#### Scenario: Event card
- **WHEN** player presses the weather pictogram during the event
- **THEN** opens a card with an illustration, history, place, game effects and an accessible assignment with a level of tolerance.

#### Scenario: Normal weather between events
- **WHEN** no active event
- **THEN** the pictogram is where the current weather is displayed, and the click does not open the card, and if the event ends with the card open, it closes.

#### Scenario: Closing the event card
- **WHEN** player opens the event card
- **THEN** in the corner of the illustration, you can see a contrasting cross, the map marker is just next to the name of the place, and the order line is read separately.

### Requirement: The surface of the road
The map SHALL paint the road in a continuous silhouette with a separate texture of the ground. In the Godot scene, the road should use a repeatable texture without directional stripes and with mip filtering.

#### Scenario: Traffic along the road
- **WHEN** camera follows hero on the way
- **THEN** the drawing of the soil remains flat in the near and far plane, and the road is read separately from the adjacent land

### Requirement: Surface of the sand
Sand on the banks and arena SHALL use a separate texture with mip filtering and without directional stripes.

#### Scenario: The hero passes the shore
- **WHEN** sandbank moves in frame after camera
- **THEN** in the sand, there is a soft heterogeneity without repeated diagonal lines.

### Requirement: A small drawing of surfaces
The earth, building materials and dungeon floors SHALL use textures without regular diagonal stripes; the repeatable textures and layers of atlases should be filtered when the camera is removed; the joints of boards, plates and shingles should remain distinguishable.

#### Scenario: The Far Forest Cordon
- **WHEN** the camera moves over the grass at the far forest cordon
- **THEN** natural soil spots are visible on the ground, and regular diagonal stripes are absent.

### Requirement: Small puddles in the cellar
Small puddles in the cellar SHALL show the floor through translucent water. The shore edge should be uneven and soft, and the surface should show glare.

#### Scenario: Raw vault
- **WHEN** hero passes through the Raw Vault
- **THEN** under the puddle reads the stone floor, and its border gradually dissolves on the stone.

### Requirement: Rain puddles on the surface
Rain puddles SHALL have an uneven soft edge, translucent water and local glare. The road pattern should be read underwater.

#### Scenario: Wet road
- **WHEN** during the rain, puddles appear on the road.
- **THEN** the puddles look like part of the wet ground and differ in shape

### Requirement: Water in the flooded rooms of the cellar
In the two lower rooms of the cellar, the water SHALL show floor slabs below it. The shade and transparency of the water should vary in area. The glare and ripples should show the surface of the water. The movement should take into account the "Less Motion" setting.

#### Scenario: Water up to the ankle
- **WHEN** hero enters a flooded room
- **THEN** the water is covered with water, and the water is stained with water.

### Requirement: The environment on the way to the room
The environment of the open dungeon room SHALL appear with its visible geometry and be displayed on the approach. Water, puddles and props should remain visible after leaving the room while it is in view. Visibility should take into account the fog and the area studied.

#### Scenario: Approach to a flooded room
- **WHEN** the hero walks down the corridor to an already opened flooded room.
- **THEN** water and environment are visible from the corridor to the entrance of the hero

### Requirement: Traces of the Archive
The Archive rooms SHALL have a web and paper props of drawn sprites, books, scrolls and pages on the floor, a web on the edges of the walls, props should be kept permeable.

#### Scenario: Inspection of the Archives Room
- **WHEN** hero enters the Archives room
- **THEN** at the edges of the room are visible traces of an abandoned archive, and the hero passes along the usual route.

### Requirement: Distinct gender of the Archive
The floor of the Archive SHALL be different from the walls in a warmer tone and variation in the shades of the plates. The joints of the plates should be read by the light of the torches. The floor pattern should maintain its distinctiveness at the edges of the room.

#### Scenario: A room in the light of a torch
- **WHEN** player looks into Archive room from surveillance camera
- **THEN** it distinguishes the floor and walls in tone, and on the floor you can see individual plates of different shades.

### Requirement: Shadows from Local Lighting
Lamps and torches in dungeons, interiors and at the entrance landmarks SHALL illuminate the surface with a smooth decline in brightness. Shadows from the setting and characters should preserve the readability of the material in the shaded area. The lamp body and flame should be excluded from the calculation of shadows.

#### Scenario: Hero passes between torch and wall
- **WHEN** hero crosses the torchlight
- **THEN** the shadow moves with the hero, and the texture of the shaded wall remains visible.

### Requirement: Trees outside buildings
Trees SHALL be placed according to the size of the buildings and the size of the crowns, and decorative vegetation should leave the interior free.

#### Scenario: Open Building
- **WHEN** in the observation mode, the interior of the city building is visible
- **THEN** the trunks and crowns are located outside its walls.

### Requirement: Workers in tavern and forge
The viewing scene SHALL show the innkeeper and the blacksmith in the workplace with a name-name signature, when the corresponding interior is open and the employee is present from the picture of the world. During the conversation, the camera should hold the hero and the worker in the frame. In a narrow window, the camera should frame their work area and out of conversation.

#### Scenario: The conversation behind the counter
- **WHEN** hero addresses working innkeeper or blacksmith
- **THEN** both characters are visible from the camera, including a narrow window.

### Requirement: State tags on the hero's ring
In observation mode, the active amplification and weakening tag SHALL move slowly along the selection ring under the hero. Color and shape should distinguish between the types of effects. With the "Less Motion" setting, the tag should remain on the fixed points of the ring.

#### Scenario: Strengthen and weaken at the same time
- **WHEN** the hero has a strengthening and a weakening
- **THEN** the observer sees the distinguishable marks on the ring at the feet of the hero

#### Scenario: Reduced traffic
- **WHEN** player includes “Less Motion” with active effect
- **THEN** tag remains on the ring without rotation
