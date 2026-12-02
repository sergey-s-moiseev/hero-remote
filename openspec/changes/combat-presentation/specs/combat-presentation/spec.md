# Battle pitch

## ADDED Requirements

### Requirement: A set of movements from facts
The client SHALL choose the clip, the moment of contact and the impact of the set of movements received from the server. Heavy sets `two_handed` and `polearm` should beat on 0,34 c, the rest of the near ones on the contact from the animation library; the round length should remain 0,95 c.

#### Scenario: Blade and Door
- **WHEN** sword hero and roller-roller attack in one round
- **THEN** the first one plays a clip of a blade with an arc at the target, the second one - a swing with a cloud ring, and both fall at the time of the appearance of the damage figure.

#### Scenario: Heavy pole
- **WHEN** two-handed hex hero attacks
- **THEN** the swing is longer, the contact and damage figure are on the 0,34 with, the round lasts the previous 0,95 with the

### Requirement: A spell with a household object
The action of `magic` and the help of `assist_spell` SHALL be shown as a throw of a household item: charge at the hand, flight of an object with a 0,20 plume with, hitting 0,44 with.

#### Scenario: Three rounds of the magician
- **WHEN** the magician three rounds in a row applies the "household spell"
- **THEN** he throws three different household items off the designer's list, and in each round, a damage figure appears when hit.

#### Scenario: The same seed
- **WHEN** two viewers are watching the same world.
- **THEN** in one round, the magician throws the same object.

### Requirement: Treatment and other activities
“Urgent dressing” and help `assist_heal` SHALL appear unwinding bandage and green sparks; potion – bubbles; flight – clouds of dust; distracting maneuver – a sign over the hero; defense – resistant to the length of the round.

#### Scenario: Bandaging
- **WHEN** the doctor uses "urgent dressing"
- **THEN** around the torso of the hero passes a white ribbon, green sparks rise, health gain is shown on the 0,50 with the help of the silk.

### Requirement: Reactions and Falls
Receiving a blow by the hero and enemy on the skeleton of the character SHALL play a reaction clip; death - a clip of the fall; rise after recovery - clip `get_up`. Enemies on procedural models should retain the existing recline.

#### Scenario: The Death of a Hero
- **WHEN** the hero's health drops to zero
- **THEN** he falls down the clip, stays down until the end of recovery and rises with a clip of lifting.

### Requirement: Last strike to the end
The opponent's model SHALL remain on stage until the contact of the last strike and the showing of the fall of the opponent pass, a new fight or the departure of the hero must stop the show.

#### Scenario: Finishing
- **WHEN** the hero's strike deprives the opponent of the last unit of health
- **THEN** the enemy stays, takes a blow at the time of contact, falls and only then goes out, and the hero does not leave before.

### Requirement: A winning gesture
After the victory, the hero SHALL show a victory gesture of 2 seconds, selected by his character traits: vanity shows, greedy examines the prey, the rest of the spirits or wipes the forehead; after the boss, always shows. The gesture must delay the display of the hero's movement no more than 2,2 seconds and SHALL NOT change the simulation. The server must write the name of the gesture by fact.

#### Scenario: The fight ended in one round
- **WHEN** A fresh shot brings a decisive round and the opponent has already disappeared from active meetings.
- **THEN** the client recovers the opponent from the facts of the round and shows the action, and the transition to the next location waits for the end of the show of the round.

#### Scenario: Vanity hero
- **WHEN** 70 vanity hero defeats a common enemy
- **THEN** it shows the victory, and the fact of the gesture is available in the magazine.

#### Scenario: A new fight
- **WHEN** heroes are attacked during a victory gesture
- **THEN** the show is interrupted, and the hero immediately gets into battle on the server position.

### Requirement: Mobs don't disappear
Each group of opponents SHALL have displays of defeat, "shows off" after the hero's flight and flight when the battle breaks down according to the design.md table. The model SHALL NOT go out immediately, but after the display; the remains should not remain.

#### Scenario: The hero ran away from the boar
- **WHEN** hero escapes from the hog-shokach
- **THEN** the boar stays in place, snorts and tramples with its hoof, rather than disappearing.

#### Scenario: Fight cut short
- **WHEN** the hero leaves the battlefield portal
- **THEN** the enemy runs away in a second and goes out behind the edge of the screen

### Requirement: Flashes and splashes
When hit, the model flash on the 80 ms and the star at the point of impact SHALL be shown, as well as cartoon splashes and blots on the ground in the color of the enemy group. The Blood switch should replace the splashes and blots with dust and stars.

#### Scenario: A boar strike
- **WHEN** hero hits boar
- **THEN** the boar flashes white for a moment, red drops fly from the impact and a blot remains on the ground, which goes out in 15 seconds.

#### Scenario: Blood is off
- **WHEN** the player turned off the Blood.
- **THEN** when hit, dust and stars are visible, without drops and blobs

### Requirement: The Library of Effects
The effects SHALL be assembled from opaque simple figures and a code-generated 512×512 atlas, without GPU particles. The atlas must weigh no more than 0,5 MB in assembly. The state icons must show four groups: Burning, Recovery, Curse, Blessing.

#### Scenario: Curse and Blessing
- **WHEN** the hero hangs the curse of the boss and the blessing of the temple.
- **THEN** A cloud and sun are visible above his head while the states are active.

#### Scenario: Replacement of personnel
- **WHEN** sergey replaces the atlas frames with ImageGen drawings
- **THEN** the code of effects does not change, the effects play the same stripes.

### Requirement: The sound of battle
Each effect SHALL have a sound from among the existing and eight new ones generated procedurally. NPC work loops should only sound during the day, within a radius of 6 m from the camera's point of view, not louder than −18 dB relative to the effects, and not more than two at a time.

#### Scenario: Two NPCs Next to You
- **WHEN** the blacksmith and the master of the pier work six meters from each other
- **THEN** no more than two working loops, quieter combat effects

### Requirement: Lightweight graphics
The settings SHALL offer a browser-save mode, "Light graphics." Normal mode uses light from hits, additive glow of magic and rare equipment, particles and animated weather. In 2D mode, the camera shift should always be absent.

#### Scenario: The switch is on
- **WHEN** the player includes "Lightweight Graphics"
- **THEN** the camera shifts, the shadows from the sun and the extra light from the hits are turned off. Rain, glow and particle numbers are reduced. Clouds and state icons are stationary. Hits and basic actions remain visible.

### Requirement: 2D mode
The 2D mode SHALL show the same round facts in text, without effects or combat sound.

#### Scenario: Round in 2D
- **WHEN** magician throws object in 2D mode
- **THEN** in the round line, it says that the hero threw this object, and the damage is shown.

### Requirement: Fighting budget
On the control scene (detachment, 20 NPC, fight in the Archive), the frame time SHALL grow no more than 1,5 ms, the number of drawing calls in combat - no more than 12, atlas - no more than 0,5 MB.

#### Scenario: Measuring didn't pass
- **WHEN** the frame time has increased more than on 1,5 ms
- **THEN** the task is not closed until the effects are eased before the budget.
