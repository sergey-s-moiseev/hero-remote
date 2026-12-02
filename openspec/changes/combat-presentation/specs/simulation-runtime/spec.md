# The order of the simulation: facts of the round for the submission of the fight

## ADDED Requirements

### Requirement: Facts of the round
The `round_resolved` event SHALL contain the enemy ID, `movesets` for participants, `spell` with actor and type of spell effect, and `care` with a recovery view. The campaign adds the battlefield, and for a ground meeting indicates the enemy position. The set of hero and satellite movements must be taken from the wearable, without weapons, `blunt`.

#### Scenario: The Knight Uses Simple Magic
- **WHEN** knight with one or more magic points pays for a lesson from Yarina in the guild
- **THEN** the "silicon spark" behind 14 gold or the "word of resilience" behind 18 are available in combat and in the arena. The spark does little damage, the word restores some health. Both spells depend on magic and share a four-round recovery with "Big Strike."

#### Scenario: The magician learns a household spell
- **WHEN** magician takes a lesson in Yarina for 12 gold
- **THEN** the "household spell" is made available. The lesson is paid once and saved after download. Class selection and magic glasses alone do not open spells.

#### Scenario: The Magician's Round Event
- **WHEN** A magician with a staff applies a “household spell” against a rat
- **THEN** the event contains `movesets` with `cast` in the hero and `blunt` in the rat and `spell` with one of ten base shells.

#### Scenario: No weapons
- **WHEN** he has no weapon in his right hand and he is attacking.
- **THEN** his set of movements in the event - `blunt`

### Requirement: The subject of the throw reproduce
The subject of the throw SHALL be selected by the war generator of the world and recorded in the event. The model SHALL NOT choose or name the object.

#### Scenario: Repeat the same world
- **WHEN** the world with the same seed goes through the same round.
- **THEN** same-thrower

### Requirement: Enemy Sets
The `ENEMY_MOVESETS` table SHALL set the set of movements of each enemy species according to design.md; the stuffed one does not set. The sets should be read by the pitch of the fight and the narrator.

#### Scenario: Bone guard
- **WHEN** guard-off
- **THEN** the event calls it the `slash` set and he plays the blade clip

#### Scenario: Boar
- **WHEN** boar-shokach hits hero
- **THEN** the event is called a `blunt` set, the motion remains procedural.
