# Web Architecture: A Card of a Thing

## ADDED Requirements

### Requirement: Card of the thing
The line of the thing in the equipment, backpack and stock of the blacksmith SHALL show the name, quality, rank, characteristics with quality adjustment, a list of dropped special properties with signs of action, origin, traces and signature. All texts should come from the server in the picture.

#### Scenario: The line in the backpack
- **WHEN** player opens up the hero's backpack
- **THEN** each thing has a title, quality, rank, characteristics, origin with a phrase, if there are special properties and marks, which ones are in effect now, traces and signature

#### Scenario: 2D mode
- **WHEN** the scene is unavailable and the game is in 2D.
- **THEN** the line of things shows the same fields.

### Requirement: Icons of things
The icon of the thing SHALL be taken from the atlas `gear-icons.webp` manifesto `gear-icons.json` — one icon per pair of "base × rework"; the origin is shown by a stamp over. The thing without the icon in the manifest should show a spare pictogram of the slot.

#### Scenario: Icon and stamp
- **WHEN** player looks at the door-shield from the archive
- **THEN** he sees the icon of the door-shield with the stamped archive on top of it.

#### Scenario: The icons aren't there yet
- **WHEN** the atlas is not assembled or a pair is not in it
- **THEN** the spare pictogram of the slot is shown, the remaining fields of the line are filled

### Requirement: Icons in the style of the game
Icons SHALL be prepared according to the conveyor [icons.md](../../references/icons.md): model render as a reference, generation in ImageGen in the style of the game, assembly of satin and verification according to acceptance criteria. Replacing the icon in the atlas SHALL NOT change the manifesto.

#### Scenario: The Wrong Style
- **WHEN** the generated icon does not pass reference verification by silhouette or style
- **THEN** it doesn't make it to the atlas, and the pair stays with the spare pictogram until the next generation.
