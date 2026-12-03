## ADDED Requirements

### Requirement: A Thing of Four Parts
The directory SHALL be built from `hero_remote/gear_content.json` content. The thing is the basis × rework × origin × rank. The recipe ID should be the `{base}.{conversion}.{origin}.{tier}` string.

#### Scenario: Identifier in the preservation
- **WHEN** hero finds a door-shield from the archive of the third rank
- **THEN** `door.guard.archive.3` is stored in storage, and after loading, the same thing, quality, strength and traces are restored.

### Requirement: Quality characteristics
Basic damage or armor SHALL be equal `power + tier − 1`. The quality correction shall be −1 for the gray, 0 for white, +1 for green, +2 for blue, +3 purple +5 for the legendary. The damage to weapons remains at least 1 , armour not lower 0. For the skill, a quality bonus and an increase are retained +1 s 4 -Ranked.

#### Scenario: White and Blue Sword
- **WHEN** hero compares white and blue `sword.slash.guild.2`
- **THEN** the white sword gives the 10 baseline damage, the blue one gives the 12.

### Requirement: A copy with traces
The copy of the thing SHALL store strength, quality, special properties and up to three traces. The traces should be stored along with the slot and backpack and SHALL NOT give a numerical bonus.

#### Scenario: Three tracks
- **WHEN** the fourth thing that comes to the wearer is
- **THEN** it is not set, the first three remain.

#### Scenario: Sale
- **WHEN** hero sells a piece with traces from a backpack
- **THEN** the price is considered as the rule of strength and quality, traces do not affect anything.

### Requirement: Compatibility with Class
The classes that have the thing available SHALL be redesigned. The starting gear and accessories must be accessible to any class. The two-handedness and ammunition must be prescribed by a prescription.

#### Scenario: Hunter with a staff
- **WHEN** hunter after class selection finds staff with a reworking of the "spell"
- **THEN** the item is not available for the class and remains in the backpack, as the card shows

#### Scenario: The Hunter with the Rock-Rock
- **WHEN** hunter holds the starting rod
- **THEN** it is available to any class.

### Requirement: Prices and strength
The sale price SHALL be `3 + 2 × tier`, the store price should be three times higher. The thing with the rule `sturdy` should have a strength of one and a half times the slot and repairs based on `ceil(missing × 3 / 8)` gold.

#### Scenario: The blacksmith thing in repair
- **WHEN** blacksmith repairs the thing with the rule `sturdy`, the missing 30 strength
- **THEN** repair costs 12 gold and restores 30 strength

### Requirement: Random special properties
The server SHALL select properties for each instance randomly, regardless of origin. Grey and white things. 0 properties, in the green 1 , blue 2 purple 3 , from the legendary 4. Mechanics. `on_quest`, `in_place`, `sturdy`, `wounded_heal`, `vs_tag`, `at_night` and `when_guarding` participate in the drawing without repeating the mechanics inside one copy. The selected list is saved when loading, changing equipment and transferring things.

#### Scenario: A White "Personal Case" from the Archives
- **WHEN** the hero inspects or puts on a white filing "Personal business"
- **THEN** the original has no special properties, and the archived origin does not give a bonus against the undead, the constructs and the officials.

#### Scenario: Two copies of the blue thing
- **WHEN** two blue copies of the same thing fall from the same source.
- **THEN** each one gets two properties in an independent draw, the same sets are possible.

### Requirement: Production by Origin
The domain of the names of the hoax SHALL be `equipment-v2:`. The origin of the thing that fell out should be given by place: the archive gives `archive`, the fortress gives `smith`, the quarries - `quarry`, the training field - `tavern`, etc. - `forest`.

#### Scenario: Chest in the Archives
- **WHEN** hero Opens a Chest in the Archives
- **THEN** the object is of `archive` origin from its pool.

#### Scenario: Reproducibility
- **WHEN** two runs with the same seed reach one prey
- **THEN** the same thing is of the same quality.

### Requirement: The first finds
The first three New World drip SHALL go on the `scripted.first_finds` list in order of "Ordinary" quality. The first rare drop in the Archive should be "Space exit." For adventurers, the script SHALL NOT work.

#### Scenario: The New Hero
- **WHEN** new World Hero Gets First Furniture Drop
- **THEN** this is the "Night Shift" ladle of the first rank tavern, then the "Official" apron and the "Hot Serve" tray.

#### Scenario: The First Chest Archive
- **WHEN** hero Opens First Chest in Archives
- **THEN** the quality of things is not lower than "Rare", and the first drop of this quality is the shield "Spare exit"

### Requirement: The blacksmith sells urban origins
The blacksmith's stock SHALL offer pairs of six urban origins, suitable for slot and hero class, over the `smith-v2:` namespace. At night, the stock is still hidden.

#### Scenario: The magician-hero at the blacksmith
- **WHEN** magician opens up a blacksmith's stock
- **THEN** he is offered only pairs of his class, such as the guild focus and the hospital fabric.

### Requirement: Traces of events
The trace SHALL be placed on the worn thing at the time of the event according to the design.md table: victory over the beast, repairs at the blacksmith, delivery of an errand, defeat, a mug in the tavern, prayer, errand on the spot, winning cards, a gift from above.

#### Scenario: Victory over the boar
- **WHEN** hero defeats the hog-shokach
- **THEN** A canine track appears on the gun if it is not already there.

#### Scenario: Repairing a nearly broken thing
- **WHEN** the blacksmith repairs something that had less than a quarter of its strength before repair.
- **THEN** it's got a Semen patch on it.

### Requirement: Names in cases
The name of the thing SHALL be kept in six forms and a title in quotation marks.; The origin and traces must be added by invariable phrases. The code SHALL NOT bend the name.

#### Scenario: Full name
- **WHEN** server collects the name of the shield from the archive with a patch in the creative case
- **THEN** it turns out "Spare exit shield" from the archive with a Semyon patch"

### Requirement: Vipe and Version
Before release, all worlds SHALL be vaped by a team with a backup and world number reconciliation. `SCHEMA_VERSION` and `CATALOG_VERSION` should become equal to 2; old worlds SHALL NOT be loaded. Things should not migrate.

#### Scenario: The vape team
- **WHEN** operator starts `tools/wipe_worlds.py` with a copy at a stopped server
- **THEN** backup is created, the number of worlds in it coincides with the original, all worlds are deleted, balance settings are saved

#### Scenario: Old Preservation
- **WHEN** after the wipe in the database remained the world version of 1
- **THEN** it does not load or stop the server from running.

### Requirement: Models from the constructor
The model of each base × rework pair SHALL be baked into one file with eight common materials and anchor nodes for stamp, runes and traces. Clothing should have thirteen silhouettes for six bodies. Models should be compatible with the landing keys `gender/slot/shape[/model][/stowed]`.

#### Scenario: Animal tooth
- **WHEN** the player examines or wears the “Beast Tooth of Victory”
- **THEN** miniature and equipped model show a bone fang with a metal fastener

#### Scenario: Rabbit's Foot
- **WHEN** the player inspects or wears the “Rabbit Feet of Happiness”
- **THEN** picture and accessory use the shape of a foot with fingers, pads and a hanging ring.

#### Scenario: One detail, one silhouette
- **WHEN** it compares door-shield and grater-shield.
- **THEN** they differ in contour with the same color.

#### Scenario: Size
- **WHEN** the performer measures the folder `godot/assets/gear/`
- **THEN** it's no heavier than a 7,4 MB.

### Requirement: Checking the texts
Every text of a thing SHALL undergo structural review and editorial review by DeepSeek; the report must be stored with a content imprint; a change SHALL NOT be deemed to have been released without a report on current content.

#### Scenario: Report is outdated
- **WHEN** content changed after the last report
- **THEN** the print does not match and the release is closed until a new inspection

### Requirement: Designing after the designer
Delayed adjustments to the fitting room SHALL roll over new models at the end of the work; the landing keys should remain the same.

#### Scenario: Shield correction
- **WHEN** the administrator moves the door-shield in the fitting room and saves
- **THEN** after reloading the page, the shield is planted in a new way in the game
