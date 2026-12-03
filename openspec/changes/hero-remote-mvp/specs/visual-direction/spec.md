# Visual Style and Game Screen

## Purpose
A single cartoon parody 3D-style characters, environment, objects and interface makes independent actions readable from the game camera and retains the humor of The Wayward.
The first-person camera and sleep effect are described in the [ ](../hero-possession/spec.md) specification.

## ADDED Requirements

### Requirement: A single parody 3D style
All game visuals SHALL use exaggerated round shapes, expressive silhouettes, large color spots and matte materials with the effect of hand-painting. Munchkin-style fantasy table art serves as direction of tone; characters, images and design are created original. Photorealistic people, realistic textures of the environment and serious epic promo art are not the target style.

#### Scenario: The Joint Stage
- **WHEN** hero, NPC, House, Monster and Chest are shown on the same game screen
- **THEN** they belong to one cartoon system of proportions, shapes and materials; no element looks like an insert from a realistic RPG.

### Requirement: Proportions and Images of Heroes
Male and female characters SHALL look like adult cartoon adventurers with a large head, expressive nose and eyebrows, conspicuous hands and legible feet. Both profiles use one degree of stylization and practical parody gear. The proportions around 4–4, 5 heads serve as the starting point. Gender does not change combat role or character.

#### Scenario: View from the camera
- **WHEN** the male and female characters are shown from a normal playing distance.
- **THEN** distinguishable silhouette, direction of movement, equipment and characteristic posture; readability does not depend on the fine texture of the face

#### Scenario: Comparison of two profiles
- **WHEN** male and female profiles are shown in full height and close-up in the same lighting
- **THEN** the silhouettes are comparable in size to the head, in shape roundness and detail. The close-ups read the shape of the eyelids, the glare of the eyes, and the matte texture of the skin, hair and tissue. Faces are recognized by the portraits. Proportions are checked with the skeleton and camera. [Approved portraits and full-figure references](../../references/visual/hero-pair/README.md)

#### Scenario: Expanding appearance from an approved couple
- **WHEN** the artist adds a face or hairstyle for one of the profiles
- **THEN** the new shape is visible next to the other shapes, all of which retain adult proportions and general stylization, and the face is recognized by changing hairstyle, skin tone and hair color.

### Requirement: Appearance and independent character
Appearances SHALL be assembled from the distinguishable variants of [hero parts](../character-equipment/spec.md) without attaching personality to the gender. Reference nose, freckles, red braid, bristles and grin are examples of specific characters. Animation and pose reflect the current state of the hero.

#### Scenario: The Careful Hero
- **WHEN** the heroine with the appearance of the reference is afraid
- **THEN** posture and reaction correspond to fear; constant conceptual grin does not replace the state of mind.

### Requirement: Walking and turning
Motion visualization SHALL match the step phase and the hero's turn with the speed and direction of the server trajectory. When you stop, the hero moves into the stand or action. Turns, start and stop are checked on both supported profiles.

#### Scenario: Bypassing an obstacle
- **WHEN** the hero turns off the road, skirts the obstacle and stops at the goal
- **THEN** the body follows the direction of the path, the pace of the step changes with the speed of the movement, and the target stops walking.

### Requirement: Modular Character Graphics
Graphic references of dressed heroes SHALL be interpreted as final assembly. Base body production tasks are followed by character-equipment: no clothes and items, with separate interchangeable assets. Comic gear includes a roller and a pot lid; an early sword and a wooden shield do not define the mandatory starting kit.

#### Scenario: Preparation of the model
- **WHEN** the artist uses an attached clothed concept for production
- **THEN** the body, clothing, weapons and items are prepared separately, and the final image is collected and tested in the game.

### Requirement: Color and lighting
The visual system SHALL use warm ochre, brown and brick red with muted turquoise accents. On the surface, the day is illuminated with warm light, the night is cooler. The dungeon combines a cool gray-blue base with warm local springs. The dark areas do not hide the battle that is taking place.

#### Scenario: Night has come
- **WHEN** picture
- **THEN** the icon in the upper right corner of the mini-map changes from sun to moon. The hint shows game time in the format of ChCh:MM. Dawn falls on 05:00, dusk on 23:00. The light on the surface and brightness of the city lights change smoothly over 20 seconds of active time. At dawn, the transition goes in the opposite direction. The warm hearth preserves the readability of the interior of the tavern. The lighting of the dungeon preserves the character of the zone.

#### Scenario: Readability of the dungeon
- **WHEN** hero fights in a room with torches
- **THEN** floor, exits, enemy, weapons and prey are distinguishable without increasing the brightness of the screen or a large approximation

### Requirement: Camera and Scale
In external mode, the camera SHALL show the world from above in perspective, keeping the character small relative to the surroundings. The initial tilt reference is 45–55 degrees. The camera follows the hero and allows you to view the current location without a command of movement. Roofs and interfering walls hide or fall, without changing the collisions and availability of passages.

#### Scenario: Entrance to the tavern
- **WHEN** the hero walks inside the building.
- **THEN** the roof and the wall that overrides the view stops closing the character; his path remains clear, and the door does not turn into a passage through the wall.

#### Scenario: The exit from the square
- **WHEN** the hero moves away from the square in the city
- **THEN** the camera follows its current position, and the influence of the square's observation center gradually disappears as you move away.

#### Scenario: Interrupted show of the fight
- **WHEN** during the round, the server sends a new hero position and the fight scene is interrupted.
- **THEN** the client uses the last picture and continues to follow the hero. Expectation for round showing is limited 2,5 momentarily

### Requirement: Model size by level
Three-dimensional models of heroes, adventurers, citizens and opponents SHALL grow linearly from the original size at the 1 level to 130% on the 60-m. Models without a level use the original size. Body proportions and equipment, species differences, route points and battle rules are preserved.

#### Scenario: High-level character
- **WHEN** the client shows the same character on the 1 and 60 levels.
- **THEN** in 60, his 30% outfit model is bigger on the map, in the arena and in the full-figure card, and his feet stay on the surface, and the table and bed are tied to the furniture.

### Requirement: Sky and weather on the surface
The scene on the surface SHALL show the sky with the movement of the sun and clouds, the change of the day, twilight and night palette. Clouds change with game time, and dense cloudiness brings rain and weakens direct lighting. During rain, the hero and the game HUD remain readable.

#### Scenario: Rain on the surface and entrance under the roof
- **WHEN** during rain, the hero enters a building or dungeon.
- **THEN** the client hides the rainfall and uses indoor lighting, and when you come out, you see the current weather.

### Requirement: The Starting City
The city SHALL use slightly crooked houses with large beams, uneven roofs and rounded details. The tavern, town hall, temple and residential buildings differ in silhouette and signage: a tavern mug, a message board for the town hall, a divine symbol and a bell for the temple. The square, well, shops, barrels, trees and small household scenes keep the scale and humor without cluttering the routes.

#### Scenario: Searching for a tavern with eyes
- **WHEN** player watching the movement on the starting area
- **THEN** the tavern and other key buildings are recognized without reading the long text, and the heroine is not lost among the scenery.

#### Scenario: The facade sign
- **WHEN** the camera shows the facade of the building with the name
- **THEN** the name is read on a wooden plate with a colored field and brass edging, the serif font is selected by the width of the plate, the name in quotation marks is displayed on a separate line under the type of establishment.

#### Scenario: Placement of buildings and furniture
- **WHEN** the hero passes through the village and enters the house, temple, town hall, forge or tavern
- **THEN** the porch, entrance and main passageways are free, the furniture corresponds to the purpose of the room, and the tables and shops have separate landing places.

#### Scenario: Sleep in a tavern
- **WHEN** hero climbs into the rest room
- **THEN** satellites take seats at a table in the common hall, drink ale and return to the group after the descent of the hero

### Requirement: NPC and the environment of the training area
NPCs SHALL retain cartoon proportions of characters and have discernible working silhouettes and actions. Field and forest continue the same style: simplified crowns, large grass spots and stones, readable roads. Comism is also created by poses and props; specific scenes do not anchor NPCs in perpetual animation and do not cancel autonomy.

#### Scenario: The Urban Scene
- **WHEN** the guard is resting or the official is carrying a huge scroll
- **THEN** the action is related to the current state of the NPC and may change after it is decided; the scenery does not replace the independent character.

#### Scenario: Walking outside
- **WHEN** heroes meet passers-by or animals on the street
- **THEN** they can stop on the route, and the pace of the step next to the hero depends on the character or the species of animal.

### Requirement: Underground and Monsters
The dungeon SHALL use modular rooms and arches, large uneven stones, rounded columns, torches and comic architectural details. The opponents have distinctively ridiculous silhouettes; the original visual patterns are a scavenger skeleton in an inappropriate helmet and a purple slug in a pan. The trunk with prey is visually different from the open facial expressions. Hidden rooms are not revealed by lighting, map or decorative details before the hero gains knowledge.

#### Scenario: Several objects in battle
- **WHEN** nearby are a skeleton, a slug and an open chest.
- **THEN** the player distinguishes the current target, another monster and prey in shape and condition; the contents of the as-yet-unknown room are not shown.

#### Scenario: The chest comes alive
- **WHEN** hero opens chest facial expressions
- **THEN** and then you see a moving enemy with paws and a toothy lid, and the name "Small Text Chest" appears on the battle card.

#### Scenario: Different rooms of the dungeon
- **WHEN** hero opens a tank, a pumping or sealed pantry
- **THEN** the rooms are different in equipment, lights and opponents, and the stone paths link the known rooms along the paths that they walk.

#### Scenario: Descent into the Old Cellar
- **WHEN** hero descends from the surface into the cellar
- **THEN** the camera shows the individual descent and open parts of low stone rooms with shelves and barrels. Rooms and corridors open as you approach. Lighting comes from the internal lights. The opponents maintain their positions until the battle begins.

#### Scenario: Meeting in the Guild
- **WHEN** hero enters the guild hall
- **THEN** you can see the errands, the tables, the shops, the trophies and the free adventurers. The objects are outside the main aisles. The map marks the guild waiters and changes the marks when the characters join the hero.

#### Scenario: Seating at the Guild Tables
- **WHEN** the hero talks to the adventurer, and other visitors sit down at tables.
- **THEN** the protagonist and the interlocutor take seats opposite each other, and the rest of the visitors first occupy the free tables, then sit opposite the already sitting.

#### Scenario: The difference between a rare opponent
- **WHEN** an epic or legendary adversary appears in a 3D scene.
- **THEN** the color of the name and the pictogram are rare, and the same pictogram is used on the map and in the signature of the battle.

### Requirement: Visualization of combat and intervention
Combat SHALL display readable swing, contact, response to impact, defense and defeat. Small health strips, short damage/treatment numbers and limited trace of weapons support surveillance. Hero highlighting is unobtrusive. Lightning, treatment and find show the fact of intervention without closing the scene animation; direct attack buttons and skill bar are absent.

#### Scenario: Hitting with a rollercoaster
- **WHEN** server confirms impact on skeleton
- **THEN** the corresponding swing and reaction are visible, health is updated by the event, the number of damage disappears; the brief effect does not close the heroine and the chest.

#### Scenario: Model crosses character's signature
- **WHEN** 3D model is placed before the signature of a visible waiter, companion or opponent
- **THEN** the name, trimming and pictogram of the class are drawn on top of the model, and the caption is tied to the character and hidden with it when it is unavailable in the current scene.

#### Scenario: Class Badge in Stage and Interface
- **WHEN** the interface or scene shows the character class
- **THEN** the knight has a sword and a shield, the wizard has a wand with sparks, the loophole specialist has a dagger, the healer has a cross, the bow hunter.

### Requirement: Recognizable enemy in motion
Pilot opponents SHALL differ in silhouette, resting behavior and characteristic movement. The player sees the preparation, action and reaction to the outcome from the game camera. The dangerous technique is read without sound and without relying only on color. Decorative movement uses the state of the scene and saves the server outcome.

#### Scenario: Guard at post
- **WHEN** the player sees the bone guard in the Archives before the fight and then watches his defense.
- **THEN** the guard is distinguished by a stooped post, a slipping helmet and a support on the shield, the correction of the helmet and the display of the shield are seen as separate phases.

#### Scenario: Boar's runaway
- **WHEN** server reports on the preparation of the boar-shokach
- **THEN** the boar scrapes its hoof and lowers its head, and if it misses, it shows a skid when it brakes, and the contact and reaction match the server outcome.

#### Scenario: Disclosure and bite of facial expressions
- **WHEN** the mimic opens and then prepares the bite.
- **THEN** and when you open it, you see short legs and a massive toothy lid, and before you bite, the mimic opens the lid and carries the weight, then it slams it.

### Requirement: Game scene and fixed HUD
The scene SHALL fill the game area, with the HUD at the edges. The hero frame shows a painted portrait, level, name, class, health, XP, and current activity. The round minimap on the right has quest, settings, and local action buttons. Below it, show up to two quests with ready-to-turn-in quests first. Reserve two fixed lines for the location or destination. Use separate blocks for the event feed, prana, trust, and two signs.

#### Scenario: Compact mobile HUD
- **WHEN** the player observes the world on a phone in either orientation
- **THEN** a four-way control opens Journal, Character, Influence and Quests. The permanent log, quest list and influence controls are folded, and active buffs are represented by labeled icons. Possession uses its own controls.

#### Scenario: Journal and influence on a phone
- **WHEN** the player opens Journal or Influence using the phone controls
- **THEN** Journal fills the available screen height. Influence opens as a compact panel above the four-way control and keeps the resource meters and actions available.

#### Scenario: Party tab on a phone
- **WHEN** the player opens the Party tab in the phone layout
- **THEN** the tab shows the party roster and omits Party History. The tablet and desktop layouts show Party History.

#### Scenario: Tablet HUD
- **WHEN** the player observes the world on a tablet
- **THEN** the full HUD remains visible in portrait and landscape, including the event feed, quest tracker and influence controls.

#### Scenario: Pictures in inventory and characteristic cards
- **WHEN** an illustration has loaded in an equipment, inventory or characteristic card
- **THEN** the illustration occupies its full area. The card displays the fallback pictogram while the illustration is loading or unavailable.

#### Scenario: The working screen
- **WHEN** ready scene of the city, forest or dungeon in the mode of external observation
- **THEN** you can see the character, the action, the availability of the intervention, and the camera keeps the character and the actual target in the readable part of the frame.

#### Scenario: Call button to the arena
- **WHEN** player looks at the intervention block
- **THEN** the Send to the Arena button is next to two signs, and if it's not available, you can see the cause.

#### Scenario: Level and experience of the portrait
- **WHEN** the hero gains experience, raises the level or reaches the limit
- **THEN** the experience bar shows the current progress on the server threshold, the exact experience value or the "Maximum Level" signature is available in the hero card, the level remains in the portrait, the long name and class are placed in the same line with the ability to read the full value.

#### Scenario: Change of current action
- **WHEN** A message about the hero's action appears, changes length or disappears
- **THEN** it always has two lines of space, and the satellite frames are vertical. The long message is shortened after the second line.

#### Scenario: Weather and event near the mini-map
- **WHEN** player looks at a mini-map or opens a weather indicator
- **THEN** on the top right, you can see the clock, on the top left, you can see the weather icon on the surface, and the weather hint shows the name of the weather event, and the name of the current seasonal event, if it's coming.

### Requirement: Disclose partitions without changing the screen
The map, the errands, the diary and the settings SHALL be revealed in the same scene, the hero card opens from the portrait in a separate dialogue with tabs of equipment, backpack, skills and squad, opening the panels does not suspend the simulation.

#### Scenario: Switching details
- **WHEN** player opens the card in an open diary
- **THEN** the diary is folded, the map is opened from the mini-card, the hero continues to act and the signs are available as of the game.

#### Scenario: Narrow Screen and HUD Control
- **WHEN** player uses a keyboard, touch screen or changes window size
- **THEN** all partitions open and close without hovering. Focus is visible and returns to the opening button after closing. On a narrow screen, secondary blocks fold, the open partition scrolls inside the designated area. Intervention buttons are available, text is read without horizontal scrolling, and touch targets are the size of 44 × 44 CSS pixels.

### Requirement: The adventurer's card
The adventurer's card SHALL be opened by name on the guild list, on the map, in the squad, diary and duel card. Above you can see the portrait, name, class, role, level, current and maximum health and occupation. The card shows the personal goal, its known motive, the next step and several significant episodes with references to the diary. Viewing the card does not suspend the simulation.

#### Scenario: Pre- and post-hire status
- **WHEN** the player opens Lada on the map, and she later joins the squad or is injured.
- **THEN** the card opens from the map and from the squad, the same Lada card opens, the portrait is recognizable, the level and health correspond to the confirmed state, the change of role in the campaign does not reset the personal file and the story.

#### Scenario: First acquaintance and new meeting
- **WHEN** the hero first meets Klim, and later learns about his case or with him experiences a significant sortie.
- **THEN** first, the card shows the representation and the information already known. New confirmed information about the motive and the general history emerges as the events unfold. Hidden memories, unknown details and future denouement are not disclosed in advance.

#### Scenario: A story from a duel card
- **WHEN** player opens up opponent's profile from Arena episode
- **THEN** he sees the same portrait and the adventurer's card, and the confirmed match appears among the significant events and opens in the diary.

### Requirement: Designing a travel magazine
HUD SHALL combine cream paper for map and detailed recordings, dark brown text and muted turquoise for prana and navigation. Elements use a thin border, a slight rounding and pictograms of uniform weight. Glass, glare, multilayered frames, ornament and decorative plaques are excluded.

#### Scenario: Navigation and Warnings
- **WHEN** the player looks at a card, a dangerous trick, or a rare target.
- **THEN** the color works with the signature or the form. Decorative surfaces don't compete with the warning.

#### Scenario: The diary button at the event tape
- **WHEN** player looks at the folded diary
- **THEN** the compact button is located behind the right wall of the frame at the top edge, and the text occupies the entire width of the tape. The area of pressing the button is the size of 44 × 44 CSS pixel.

### Requirement: Combat target and remark in the scene
The HUD SHALL show the confirmed action of the hero. Next to the hero during the battle, a target card with a portrait of her model, name, level, a sign of rarity and a health strip is visible. The battleline shows the dangerous reception and assistance of satellites. The replica appears in the speaker or subtitle. Above the enemy are visible the name and the available values of health.

#### Scenario: Target off-frame
- **WHEN** active target is removed from the frame or the client switches to 2D mode
- **THEN** name, level, health and rarity remain available on the target card

#### Scenario: End of animation after fight
- **WHEN** the server no longer reports the target's health, but the animation of the last round is still underway.
- **THEN** you can see the name above the enemy, the formatting pattern and the unknown health are hidden.

#### Scenario: Portrait of Purpose and Influence Panel
- **WHEN** the player looks at the target card and the influence panel
- **THEN** the portrait is squared with the proportions preserved, and right behind the scales of prana and trust, there is a positive sign and then a negative sign.

#### Scenario: Changing purpose
- **WHEN** the hero finishes the fight and begins to collect prey
- **THEN** the signature of the defeated goal disappears, the action and instructions reflect the new state, and the tape and backpack are updated after confirmation of selection.

#### Scenario: A line in the diary
- **WHEN** A hero or mercenary comments on a confirmed event through a diary
- **THEN** the note shows the name and the line apart from the fact of the game.

### Requirement: Known map and destination
The mini-map SHALL show the hero and known landmarks. Destination is indicated next to it. On the surface, the map shows roads and open passageways, including ford. The enlarged map shows satellites, a guild and known rare targets under the zone's rules. Looking at the map doesn't set the path.

#### Scenario: Turning and revising the route
- **WHEN** the hero goes to the fork, changes path after the sign or enters the ground
- **THEN** the position and destination are updated to their current state, hidden rooms, enemies and unknown portions of the path are not disclosed.

#### Scenario: Place name moved to new line
- **WHEN** short signature next to the map is replaced by a long name of the place or the goal of the path
- **THEN** signature height and map position are saved. The signature holds two lines, and the full title is available in the hint

### Requirement: Details upon request
The HUD sections SHALL update the contents of the image. In the hero section, experience, gold, class and its limitations, abilities, rank, guild skills, companions and pets, equipment and backpack are available. The settings include sound inclusion, separate volume of music with effects and dialogue, AI consumption.

#### Scenario: Signing out from settings
- **WHEN** a signed-in player opens the settings dialog
- **THEN** the Sign out button appears at the right edge of the account section.

#### Scenario: First visit with sound
- **WHEN** a player opens the game without saved sound preferences
- **THEN** sound is enabled, music and effects are set to 10%, and dialogue is set to 70%
- **AND** playback starts as soon as the browser permits audio, including after a player interaction if required.

#### Scenario: Returning with saved sound preferences
- **WHEN** a player reloads after changing the sound switch or either slider
- **THEN** the game restores their saved settings.

#### Scenario: Inspection of equipment
- **WHEN** player reveals "Equipment" in the hero section
- **THEN** you can see the full-figure model, the names, the quality, the strength and the bonuses of the current items.

#### Scenario: Inspection of a backpack in a blacksmith
- **WHEN** player opens his backpack in the forge
- **THEN** you can see the backpack's capacity, the number and properties of the items, and the details of the completed transaction appear on the transaction card.

#### Scenario: Seeds only repair things
- **WHEN** during the current visit to the smithy only repairs were made.
- **THEN** information on repairs is available in the transaction card and diary

#### Scenario: Recharging items in a backpack
- **WHEN** reloading of the item in the backpack
- **THEN** at the beginning of the icon, it's black and white under a translucent gray layer, and as you finish recharging, the color is smoothly displayed from top to bottom, and the horizontal strip along the bottom of the icon shrinks, the color returns completely, and the strip disappears when the object is ready.

### Requirement: The Commission and its History
The assignment section SHALL show available and accepted tasks, goals, readiness to surrender and the history to be curtailed.

#### Scenario: Level and Rarity of the Order
- **WHEN** the list shows several assignments
- **THEN** the level of each stands in square brackets before the name, the epic errand marked with a purple pictogram, the legendary amber, the actual assignment shows the reward of experience, and for the rare one the group's requirement is indicated.

#### Scenario: Up to nine errands next to the map
- **WHEN** the hero has received, ready to surrender, available or handed over orders
- **THEN** the tracker shows up to nine accepted orders. Ready to go first. Accessible and delivered are visible in the errand log. When you don't have enough height, you can scroll through the lines.

### Requirement: Intervention status next to signs
The HUD SHALL show two character buttons, prana stock, sign price and hero trust from 0 to 100. Next to the buttons, you can see the cause of the inaccessibility and the state of the request. The timer follows the active tics. The confirmed sign effect and the change in trust are visible in the tape. [Intervention Rules](../divine-intervention/spec.md)

#### Scenario: Trust has dropped to zero
- **WHEN** heroes stop accepting signs because of zero trust
- **THEN** both buttons are turned off, and the status bar explains recovery through observation and hero success.

#### Scenario: The effect on the hero or the target
- **WHEN** the sign has hits, the status has time or a permanent status
- **THEN** the icon is visible near the minimap, and the time effect shows the rest of the time or hits, and the hint conveys the description of the effect and the source.

#### Scenario: Effects are not included in the short list
- **WHEN** it has more than five effects or more than three when the window is up to 560 pixels wide.
- **THEN** the list shows the first effects and the +N button with the number of hidden ones, and it reveals the scroll list, and the arrow rolls it down, and when all the effects are placed, the button is hidden.

#### Scenario: Nightfight
- **WHEN** hero fights at night on the surface with the enemy outside of training
- **THEN** the "Fatury" and "Enemy's Night Strength" are visible at the same time as the time before dawn, the gain sign disappears after the battle is over, and "Fatigue" is active until dawn.

#### Scenario: The Underground After Sunset
- **WHEN** the hero and the satellites are underground, and on the surface night
- **THEN** there are no day-night effects, and fighting, movement, and lighting use the rules of the dungeon, and the clock keeps showing the time of the surface.

#### Scenario: Satellite can impose blessings
- **WHEN** there is a companion in the squad with a blessing.
- **THEN** and you can see, next to the mini-card, a muted icon called "Healer's Cover" or "The Magician's Focus," and when you put a blessing on it, that same icon is highlighted and shows the remaining time, and the hint indicates the companion that exerts the effect.

#### Scenario: Unavailable intervention
- **WHEN** prana is not enough, the world is on pause, the sign is sent, the hero comprehends the sign or acts a general break.
- **THEN** the inaccessible buttons are off, the cause is visible nearby, and if you limit only the negative sign, the reason is related to it.

### Requirement: Reference status and visual acceptance
The current set SHALL include local concepts of heroes, cities, dungeons and HUD. Written requirements take precedence over images. Acceptance takes place on a real Godot web screen with both profiles, appearance options and modular equipment. [Concepts and check matrix](../../visual-guide.md)

#### Scenario: Contradiction of Image and Rules
- **WHEN** the picture shows approximate numbers, eight slots, outdated weapons or inaccurate passage
- **THEN** development follows the settings of the economy, modular contract and passable geometry, while maintaining the overall visual style

### Requirement: Individual Zones and Group Movement
The client SHALL switch the stage to an underground descent at the gateway. The fog hides unknown geometry. The scenery is placed outside the aisles. The chest has an approach, the individual states of the closed and open chest and the transformation into facial expressions.

#### Scenario: Turning in place
- **WHEN** the hero changes the direction of his eyes during the parking lot
- **THEN** the satellites and the pets are positioned, and the satellites are turning in direction, towards the enemy, or towards the target of support.

#### Scenario: The action of the pet
- **WHEN** the animal accompanies the hunter or helps to attack.
- **THEN** the boar and the rat move their legs, the squirrel flaps its wings, and with the help of the pet, it separately rushes to the target and returns.

### Requirement: Smooth transitions on the surface
The surface material SHALL mix soil, grass and coastal sediments along the boundaries of visible areas, and the sides and shores have a natural uneven edge.

#### Scenario: Road, river and lake
- **WHEN** camera shows a road or a pond
- **THEN** the ground of the road passes into the grass through the rubbed side of the road, the river and the lake pass from shallow to wet ground, from the open bank to the grass.

#### Scenario: Meadow, forest and foothills
- **WHEN** camera shows the boundary of a meadow, forest or foothills
- **THEN** the color and texture of the earth change gradually as you approach a forest or rocky slope.

### Requirement: Cards and table conversation
The card party members SHALL sit opposite each other at the same table. The map animation uses exports from Blender, bezels and a shirt made of rendered textures.

#### Scenario: Distribution, opening and collection of cards
- **WHEN** viewer sees a card game in the guild
- **THEN** the cards leave the deck with their shirt up, flip to the dignity and suit of the result of the game, and return to the deck, and the gestures of the participants follow the distribution, opening and collection phases.

#### Scenario: Timon addresses seated contestants
- **WHEN** timon or a sitting interlocutor speaks in the guild
- **THEN** each character sitting in the room retains its seat and the direction of the landing, and the cue marker is above the speaker's model.
