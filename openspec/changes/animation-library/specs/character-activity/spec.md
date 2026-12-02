# Character Employment – `activity` Server Contract

## ADDED Requirements

### Requirement: `activity` field in the image
The server SHALL add a field to the image. `activity` hero `Campaign.snapshot()`, `hero_remote/campaign.py:398` ) and `activity` every record `npcs`, `party`, `guild_adventurers`, `shared_actors` and every species `street_looks`. Values must be calculated from the state of the world at the time of the photo; There are no new fields in the save and version of the scheme.

#### Scenario: Picture after update
- **WHEN** customers can read the world through `/api/world`
- **THEN** the hero, all 20 records have `npcs`, each `party`, `guild_adventurers`, `shared_actors` and `street_looks` have a string `activity`.

#### Scenario: Old Preservation
- **WHEN** the server loads the world saved before the change.
- **THEN** the world opens without migration, and the image already contains `activity`

### Requirement: Closed list of values
The server SHALL be issued in `activity` only the value of the closed list from 34 general `idle`, `walk`, `run`, `combat`, `hunt`, `chest`, `pray`, `sleep`, `recover`, `sit`, `drink`, `cards`, `talk`, `listen`, `social`, `cower`, `serve`, `errand`; labor `hammer`, `sweep`, `tend_bar`, `write`, `pull`, `point`, `scan`, `salute`, `wave`, `beckon`, `dig`, `chop`, `harvest`, `pet`, `inspect`, `drill`.

#### Scenario: The Unknown Meaning
- **WHEN** the client receives a `activity` that is not in his table.
- **THEN** character is shown in the `idle` rack, the error does not interrupt the scene

### Requirement: The Hero Rule
`activity` the hero SHALL be defined by the first rule that works: `combat`; `recover`; `pray`; `sleep`; `chest`; `walk` and `travel.reason == "night_escape"` — `run`; `hunt`; `drink` or `cards`; `talk` or `listen`; `talk` if `_conversation()` phrase; otherwise `idle`.

#### Scenario: Fight is more important than feast
- **WHEN** the hero sits with a mug and at this moment the fight begins.
- **THEN** the image is given to `combat` until `world.combat` is released.

#### Scenario: The Night Escape
- **WHEN** the hero runs away from the enemy to the square at night
- **THEN** `activity` is `run`, not `walk`

#### Scenario: Prayer
- **WHEN** hero prays in temple and `tick` is smaller than `prayer_until`
- **THEN** `activity` is `pray` for all time of prayer.

#### Scenario: Hunting in place
- **WHEN** hero came to the hunting site on `pastime`, no fight
- **THEN** `activity` is equal to `hunt`, and at the beginning of the battle - `combat`.

### Requirement: Employment of NPCs
`npcs[i].activity` SHALL be determined by the first rule that has worked: `cower` window `attacked ≤ tick < flee`; `recover` window `flee ≤ tick < until`; `talk` when `_conversation()` he calls it the NPC who says it.; `sleep` night-out; labour-movement `job == "work"`; `social` tavern-break; otherwise `idle`.

#### Scenario: Attack on blacksmith
- **WHEN** at night, the enemy hit Semyon.
- **THEN** two seconds of his `activity` is `cower`, then `recover` during treatment.

#### Scenario: The scribe speaks to the hero
- **WHEN** the hero stands at the guild counter and Frol says a line.
- **THEN** `activity` Frola is equal to `talk`, not `write`

#### Scenario: Night
- **WHEN** the night came and Sava did not take up duty.
- **THEN** `activity` is `sleep`, and Agatha has a `tend_bar` or `sweep` labor movement behind the counter.

### Requirement: NPC Work Movements
The working motion SHALL be selected from the `NPC_WORK` table by the stroke of the common surface: `movements[(tick // 96 + crc32(id)) % len(movements)]`. The table should give each of the 20 NPC from one to three movements according to the solution of the 10 design.

#### Scenario: Blacksmith
- **WHEN** seeds at work.
- **THEN** `activity` is always `hammer`.

#### Scenario: Master of the pier
- **WHEN** stepan's at work.
- **THEN** `activity` is alternated between `pull` and `hammer` every 24 second.

#### Scenario: Two viewers
- **WHEN** two players are looking at Stepan at the same time.
- **THEN** both pictures show the same movement.

### Requirement: Satellites and guests
`party[i].activity` SHALL follow the hero: `combat` in combat, `walk` in transit, `sit` at the table, otherwise `idle`. `guild_adventurers[i].activity` and `shared_actors[i].activity` must be calculated by the hero rule for their own world; for an adventurer hired by another player, by the companion rule of his leader.

#### Scenario: A squad on the way
- **WHEN** hero Walks on a Road with Two Satellites
- **THEN** both `activity`s are `walk`s and `combat`s when the battle begins.

#### Scenario: Guest of the World
- **WHEN** another player fighting nearby
- **THEN** his entry in `shared_actors` gives `combat`

### Requirement: Street residents
Each `street_looks` record SHALL carry a `activity: "errand"`.

#### Scenario: Resident with basket
- **WHEN** customer reads `street_looks.villager_basket`
- **THEN** the record contains `activity` equal to `errand`.

### Requirement: Animation flag in `/api/view`
`GET /api/view` SHALL give the `animation` field — `legacy` or `mixamo` — from the `HERO_REMOTE_ANIMATION` environment variable, by default `ANIMATION_DEFAULT`. The wrong value must give `legacy` and the entry to the journal. The page must transmit the value of the scene before it loads; the `?animation=` address parameter must take precedence over the field.

#### Scenario: Stand by default
- **WHEN** variable
- **THEN** `/api/view` gives `"animation": "legacy"`, the scene plays the same poses

#### Scenario: Comparison on one stand
- **WHEN** page open with `?animation=mixamo`
- **THEN** the scene works on the mixer, and the adjacent tab without a parameter - on the former poses.

### Requirement: Recoil without reassembly
The `HERO_REMOTE_ANIMATION=legacy` variable and server restart SHALL return the original character appearance without a new export build.

#### Scenario: Recoil at the stand
- **WHEN** the owner set up `HERO_REMOTE_ANIMATION=legacy` and restarted the server.
- **THEN** after the page reload, the characters are animated as before the change

### Requirement: 2D mode without a scene
A page without a 3D scene SHALL work as before: new fields are ignored, status signatures do not change.

#### Scenario: No Godot-built
- **WHEN** `/api/view` gives `godot: false`
- **THEN** the game is drawn on canvas and reacts to commands as before the change.
