# Character animation - mixer, state and acceptance

## ADDED Requirements

### Requirement: One Pose Writer
In `mixamo` mode, the character's skeleton SHALL write only `PoseMixer` (`AnimationTree` manually, `advance()` from `HeroAvatar._process()`); in `legacy` mode, the pose code must remain the same. The character without a catalog body or without a library must remain on the former pose writer.

#### Scenario: The former regime
- **WHEN** scene launched with `animation=legacy`
- **THEN** hero, Satellite and NPC poses are considered `HeroAvatar.animate()` and `MeshyHero.pose()` before the change

#### Scenario: The New Regime
- **WHEN** scene launched with `animation=mixamo`
- **THEN** no character on the catalog body is called `MeshyHero.pose()`, the skeleton writes the mixer

### Requirement: Four layers
The mixer SHALL mix no more than four clips: the `idle` stand, the second stand (`aim`, `sit_idle`, `write`, `type`, `cards`, `sleep`, `lay`, `kneel_pray`), the second stand (`walk`, `run`, `injured_walk`, `carry_walk`), one variation and one overlay. Overlay should have priority in the above conversation; the conversation resumes after the above.

#### Scenario: Talk interrupts work
- **WHEN** seeds wave hammer and say a line
- **THEN** `talk_a` plays during the replica, after which the hammer returns with a smooth entrance.

#### Scenario: Sitting with a drink
- **WHEN** hero drinks at the tavern table
- **THEN** the second `sit_idle` strut holds the pelvis and legs, the overlay `drink` mask "top" moves only the torso, head and hands

### Requirement: Variations of downtime
Standing idle character SHALL once in 8–18 with play one variation (`look_around`, `search_pockets`, `stretch`, `yawn`), the interval and clip are selected by seed from the id of the character. At night, `yawn` should occur twice as often. In combat, in the second rack except for `sit_idle` and when the overlay is occupied, the variation SHALL NOT be played.

#### Scenario: Two NPCs Next to You
- **WHEN** ulyana and Efim are standing next to each other.
- **THEN** they look around and stretch at different times.

#### Scenario: There is no variation in combat
- **WHEN** hero
- **THEN** variations do not start until the end of the battle.

### Requirement: Transition times
The weight of the layers SHALL change linearly over time from the design table E: gait 0,25 s; second pillar. 0,45 (c) Input 0,35 exit; `aim` 0,25 s; overlay 0,20 c 0,30 s; reception 0,06 c 0,18 s; variation 0,40 c 0,40 c. All numbers are customizable.

#### Scenario: Sit down and get up
- **WHEN** the satellite sits at the table, and in a minute stands up.
- **THEN** landing comes after 0,45 with, lifting beyond 0,35 with, without pelvic jump

### Requirement: Amendments
After mixing, the mixer SHALL apply rest posture correction for bodies other than `male`; turn the free brushes `HAND_ROLL = 1,10` rad; replace the poses from the previous writer's constants - shield, bow, two-handed weapon, tray - with scales from the design. Shield alignment, `GripL`/`GripR` grips and the chain at the gate must remain the same.

#### Scenario: Shield in left hand
- **WHEN** shielded heroine walking down the street
- **THEN** left hand holds the shield at the body, right walks out of the clip, the shield is deployed outwards

#### Scenario: Two-handed axe
- **WHEN** the hero with a two-handed axe stands and strikes
- **THEN** both hands are on the pole, during the impact the grip softens to the weight of 0,6

### Requirement: Grab of items
The hand SHALL be rotated only to the free hand; the hand with the object should receive a turn through the socket (`grip_roll` from the landing file). The grip shape of `GripL`/`GripR` should be limited to the range from 0 to 1.

#### Scenario: Sword in hand
- **WHEN** hero
- **THEN** fingers wrap around the handle, the palm is not turned, the weapon is in the hand, not on its back side

#### Scenario: Free hand
- **WHEN** objectless
- **THEN** the hand is turned palm to body, as in the A-position of the body

### Requirement: Carrying two-handed weapons
The two-handed weapon SHALL be placed in the right nest with its local axis, as a one-handed one; the left hand should reach the grip point at 0,35–0, 45 m below the right along the shaft. The carry-on should be diagonal: the heel of the pole at the thigh, the head up and forward past the shoulder, the elbows bent, the hands under each other; the direction “line between the nests” SHALL NOT be used.

#### Scenario: Forks on the go
- **WHEN** hero carries pitchforks on the street outside the battle
- **THEN** the pitchforks are diagonally pointing back and up, both hands on the shaft one under the other, the elbows are bent.

#### Scenario: Sequira in the rack
- **WHEN** hero with a sequira stands in a battle stand
- **THEN** the axe is pointed head up and forth, the arms are not stretched forward parallel to the ground.

#### Scenario: The battle round
- **WHEN** hero strikes with two-handed weapon
- **THEN** swing and punch come from the clip of the two-handed reception, and the left hand remains on the shaft.

### Requirement: Step in time
The speed of the gait clip SHALL be equal to the ratio of the speed of the world to the length of the clip with the limits of 0,7 and 1,6: `clamp(world_speed / (distance · scale · 24 / frame_count), 0.7, 1.6)`.

#### Scenario**:** Step on the road
- **WHEN** the hero is walking at a speed of 1,5 m / s
- **THEN** the feet do not slide on the ground, the step cycle accelerates exactly as much as necessary.

### Requirement: The Hero's Conditions
The client SHALL choose the clips of the hero on the field `activity` picture on the table A of design: the second rack (`sit_idle`, `cards`, `sleep`, `lay`, `kneel_pray`, `aim` ), gait and overlay`drink`, `talk_a`, `talk_b`, `scan_horizon`, `inspect`). Lameness `injured_walk` it should be included in the health of the hero below half.

#### Scenario: Overnight
- **WHEN** he rents a room and sleeps
- **THEN** he's lying on the bed with a clip of `sleep`, a pelvis on the mattress.

#### Scenario: Prayer
- **WHEN** hero prays in the temple
- **THEN** he kneels with a clip of `kneel_pray` facing the altar and gets up at the end.

#### Scenario**:** Lameness
- **WHEN** he has less than half his health and he's walking along the road.
- **THEN** played by `injured_walk`

### Requirement: Battle Rounds
The action of the round SHALL run a single clip on Table D: `attack` — `slash` or `slash_alt` unarmed `punch`; `strike` — `strike_down`; `magic` — `cast`; `shoot` — `shoot`; `defend` — `guard` round-long; `potion` — `drink`; `first_aid` and `assist_heal` — `heal`; `distract` — `inspect`; `flee` — `startle`. Coincidence of contact with the display of damage should be ensured by cropping the clip.

#### Scenario: Hitting in the stroke of the number
- **WHEN** round-off
- **THEN** the hand is straightened into the frame when the enemy's damage figure appears

#### Scenario: Satellite Shot
- **WHEN** bow-satellite helps with shot
- **THEN** played by `shoot`, the arrow appears on the bowstring

#### Scenario: Escape
- **WHEN** hero chooses to flee
- **THEN** he recoiled with his hands at his head (`startle`) until the round was over.

### Requirement: Adventurers
Satellites SHALL follow the hero: `combat` in combat, `walk` in transit, `sit` at the table with variations of the mask "top", help by `performance.assistance`. Solo adventurers and guests of the world must use table A with their `activity`, including the prayer `pray`; their background combat should show reception once in 1,5 with class.

#### Scenario: Conversation in the Guild
- **WHEN** two adventurers talking at a table at the board
- **THEN** speaker plays `sit_talk`, listener - gestures `agree`, `no`, `shrug`

#### Scenario: Background combat
- **WHEN** A solo adventurer fights on a forest line without a hero
- **THEN** knight waving `slash`, magician `cast`, physician `heal` every 1,5

### Requirement: NPCs in the workplace
The client SHALL play the NPC loop on `activity` from table C: clip, view (stand or overlay) and props. Single movements must be repeated every 4–6 s; phases alternate server, repeats within phases the client considers `render_tick`. Position, rotation and support of the rope must be taken from the table `STATIONS`.

#### Scenario: Blacksmith
- **WHEN** seeds at work at the forge
- **THEN** he hits the anvil with a `hammer` cycle, every fourth cycle is considered work (`inspect`).

#### Scenario: Pisari
- **WHEN** savva in town hall and Frol in the waiting room at work
- **THEN** both sit at a table with a book, writing with a pen in their right hand (`write`); Yermolaj scribbling (`type`)

#### Scenario: The innkeeper
- **WHEN** agatha at the counter
- **THEN** she then pours (`bartend`), then wipes the table with a rag (`sweep`) in the phase of the stroke.

#### Scenario**:** Crossing guard
- **WHEN** nice to work.
- **THEN** it pulls a rope stretched from the palms to the support (`pull`), and beckons (`beckon`)

### Requirement: NPC prop
`NpcProps` the prop SHALL be fastened in three ways: in the hand through the socket of the palm, in place at the station and with a rope between the palms and the support. Identifiers (`hammer`, `axe`, `shovel`, `chisel`, `flag`, `rope`, `mooring_pole`, `ledger`, `quill`, `lectern`, `mug`, `cloth`, `broom`, `bandage`, `training_weapon`, `tray` ) must be stable; ready `gear-constructor` the plugs have to work.

#### Scenario: Feather in hand
- **WHEN** gleb writes in the quarry office
- **THEN** the pen follows the right brush, the book lies on the table in front of it.

#### Scenario: The rope
- **WHEN** stepan pulls the rope
- **THEN** rope stretched from both palms to the mooring stand and changes the slope with the movement of the hands

### Requirement: Pelvic anchors
Sedentary and recumbent states SHALL be placed at the anchor of the clip: the pelvis falls to the point of support according to the solution formula 12 design, the shift is fed through `HeroAvatar.present()`. The height of the seat shall be 0,635 ?; beds - table `BEDS` into `godot/town.gd`. `sleep` no bed in the room should hide the NPC. `recover` without a bed to show `sit_idle`.

#### Scenario: Tavern stool
- **WHEN** hero sits down to drink at the tavern table
- **THEN** pelvis lies on a stool, feet on the floor, face facing the table

#### Scenario: Home at night
- **WHEN** hero enters the house where the NPC sleeps at night.
- **THEN** NPC lies on a bed of `BEDS`; if a room has no bed, NPC is not shown

### Requirement: Street residents and waiters
Street residents SHALL walk on the `street_life.gd` rings without changing this file: `walk` in motion, `idle` at the stop. The waiter with the tray must walk with the `carry_walk` clip with the tray correction, at the stop stand in `idle`, after the full circle of the route - `bartend` 6 with the first point.

#### Scenario: The waitress
- **WHEN** the world bypassed the tavern route
- **THEN** she stops at the counter and 6 works behind the bar, then goes on with the tray.

### Requirement: Flag in the client
The scene SHALL read the `legacy` or `mixamo` mode from `window.heroRemoteAnimation` (on the web) or the `--animation` argument at launch; the mode must be common to scene avatars. When selecting `legacy` or if the library is not available, the scene must use the previous body postures.

#### Scenario: Default mode
- **WHEN** the page is open without a setting and the server flag is not set.
- **THEN** the scene uses `mixamo` for compatible avatars.

#### Scenario: No library
- **WHEN** `animation_library.res` resource is not loaded
- **THEN** characters animated by a former writer, in the scene log an error record

### Requirement: The frame budget
On the control scene (hero, four satellites, 20 NPC, combat round), the frame time in `mixamo` SHALL NOT exceed `legacy` more than at 1,5 ms. If the characters are exceeded, the 14 m from the camera focus should be updated through the frame; the budget should not be raised.

#### Scenario: Measuring passed
- **WHEN** the median of six runs gives rise to 0,9 ms
- **THEN** change is considered to be met, numbers are put into the task.

#### Scenario: Measuring didn't pass
- **WHEN** growth equal to 2,1 ms
- **THEN** update is included through the frame for distant characters, the measurement is repeated until the result is no more than 1,5 ms.

### Requirement: Measurement stand
The `?animation=bench` address setting SHALL collect the control scene: a 5 × 5 grid of hero, four satellites and 20 NPC in front of the square camera, a fight round every 0,95 with, on top of the average `TIME_PROCESS` and `get_frame_setup_time_cpu()` per 600 frames after the 120 frame heating and frame rate. `bench-legacy` should give the same scene in the previous mode.

#### Scenario: Comparison
- **WHEN** the artist opens the stand six times, alternating `bench` and `bench-legacy`
- **THEN** the average for each run is the average, and the median is taken from them.

### Requirement: Acceptance in a live client
The change SHALL be made in a live Godot client on the booth, on the checklist of the fitting room: stand, step, attack, hit, magic, shot, defense, conversation, potion, flight, sitting at the table, prayer. The scenes of `godot/hero_fitting.gd` and `godot/equipment_fit.gd` SHALL NOT be entry points. The task should be accompanied by screenshots from the 16 solution list.

#### Scenario: Twelve Poses
- **WHEN** the player opens the game with `?animation=mixamo&pose=attack` and the remaining eleven values
- **THEN** each pose is shown on a live model, screenshots are attached

#### Scenario: Six bodies
- **WHEN** the bodies of `female`, `male-slim`, `male-fuller`, `female-slim`, `female-fuller` in stand, gait and sitting were removed.
- **THEN** foot on the floor, hands not turned, clothes without creases beyond today

#### Scenario: The former species preserved
- **WHEN** one scene in `legacy` and `mixamo`
- **THEN** body postures in `legacy` match the postures before the change

### Requirement: Independent facial expressions of the character
The catalogue avatars SHALL blink and change facial expressions in speech and game events. The movement has to preserve the selected facial features. The editor has to show the facial expressions close-up.

#### Scenario: Remark in the scene
- **WHEN** character
- **THEN** lips and eyebrows move, after the replica the face returns to a calm expression
