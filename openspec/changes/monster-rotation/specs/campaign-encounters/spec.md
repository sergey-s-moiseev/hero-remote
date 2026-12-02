# Campaign opponents

## ADDED Requirements

### Requirement: Regional rotation of opponents

Meadow burrows, streams, forests, birch edges, gardens, river rocks and quarries SHALL use their own sets of opponents. After victory, the point must empty 22 game seconds. Then another view must appear at the passable point of the same site. The rotation order must be maintained as the world loads and coincide for the players of the common world. The hero's retreat must maintain its current appearance.

#### Scenario: Re-hunting by the creek

- **WHEN** one of the players beats a rat by the creek
- **THEN** the creek is left without a normal opponent for the recovery time, then both players see a reed viper at one new point.

#### Scenario: Return to Conservation

- **WHEN** retention is loaded after winning and recovery time passes
- **THEN** the site shows the following view in rotation order

### Requirement: A variety of sorties

The usual groups in the cellar and archive SHALL change composition between sorties. The composition of the active sorties must remain stable during the transition between rooms and loading.

#### Scenario: A new sortie into the cellar

- **WHEN** the hero begins the next walk into the cellar
- **THEN** common enemies are selected from the new composition for the rooms of this sortie

### Requirement: Expanded Regional Bestiary

Seventeen new species SHALL have their own patterns, characteristics and sets of movements. On the surface, they are rotated into seven grounds. The funerary mite, the salt jelly, the ink moth and the folio guard are found on repeated sorties. The iron jackal and the stove salamander guard the rooms of Liteinaya.

#### Scenario: Meeting a New Species

- **WHEN** regional rotation or composition of the sorties chooses a new type
- **THEN** the server gives its name and parameters, and the client shows its model and animation.

#### Scenario: Different species
- **WHEN** the hero meets a crowned deer, boar, porcupine or other opponent of a particular species.
- **THEN** the shape of the body and the recognizable features correspond to the species, and the general set of movements is allowed for compatible structure.
