# Modular characters and parody equipment

## Purpose
Replaceable body parts and separate equipment allow you to collect individual heroes on a common skeleton and change things during the game.

## ADDED Requirements

### Requirement: Basic Bodies for Meshy
Each Meshy task to generate an outfitted character SHALL explicitly require a base body without clothes, shoes, armor, headdress, backpack, accessories, weapons and items in hand. Clothing and straps must not be drawn in body texture or fused with its geometry. The body is a neutral stylized technical workpiece without detailed intimate anatomy; the game mapping gets a separate base clothing.

#### Scenario: A Task for the Hero
- **WHEN** Meshy request or reference for the base character is being prepared
- **THEN** it defines a neutral body without equipment and free hands; the concept is used only as a reference point of style, not as a goal of generating a single mesh.

#### Scenario: Built-in clothing
- **WHEN** Meshy result contains non-removable boots, belts, sword or painted shirt
- **THEN** it is not accepted as a base body and is corrected in Blender or regenerated.

### Requirement: Universality and compatibility
Base bodies SHALL have documented proportions, scale, orientation, agreed neutral posture and a compatible skeleton contract. Each supported body shape has a fit ID; the item indicates supported shapes or individual fit variants. Universality does not mean automatic compatibility of arbitrary bodies with any clothing.

#### Scenario: The Male and Female Body
- **WHEN** one type of clothing is used on two supported base bodies
- **THEN** a proven landing option is selected for each body, preserving the silhouette and correct deformation

#### Scenario: Preparing two profiles
- **WHEN** the artist selects the silhouette, proportions and materials of male and female profiles
- **THEN** the artist compares both profiles with one pair of full-figure concepts. [General references](../../references/visual/hero-pair/README.md)

### Requirement: Control silhouettes of fitting
The fitting room SHALL show three physiques for each profile. Each variant has its own proven fit of a starting tunic, trousers and boots. Strong expands the shoulders and increases the volume of the torso and arms of the hero. Slimy's torso already retains the volume in profile. Three variants of the heroine differ in the volume of the chest and the contour of the torso. All male versions use a reduced head and hands and elongated legs from approved fitting.

#### Scenario: Inspection of the limiting physiques
- **WHEN** the artist compares “Stroy”, “Mediocre” and “Stroy” from the front and side
- **THEN** the silhouettes are visible at the same scale and lighting, the neck junction with the collar retains a solid contour.

### Requirement: Catalog of parts of the hero
The catalog SHALL contain, according to 10, visually different torso, pair of arms, pair of legs, head, hairstyle and face for male and female profiles. This is a 20 variant for the type and 120 variants of all. A pair of limbs is considered one variant. The head defines the shape of the skull and jaw, the face defines the features separately. The variants differ in shape, silhouette or sets of traits. Painting itself is not considered a new option.

#### Scenario: Replacement of one part
- **WHEN** the collector substitutes another face, hairstyle or pair of hands of the same profile
- **THEN** only the selected part changes. The remaining five options and equipment are retained.

### Requirement: Face and hairstyle identifiers
For each profile, the catalog SHALL use `0–9` identifiers for faces and hairstyles. Hairstyle `1` indicates no hair and is included in ten options. Faces `0`, `3`, `5` keep calm, harsh and soft appearances. Hairstyles `0`, `2`, `8` keep short, long and curly options.

#### Scenario: Downloading part from the pilot
- **WHEN** the collector receives the identity of the face or hairstyle available in the pilot
- **THEN** identifier selects the appropriate hair features or silhouette in the extended catalog

### Requirement: Palette of skin and hair
Each profile SHALL apply four skin tones and four hair colors when assembled. `0–3` skin tones go in the order of "Warm", "Bright", "Bronze", "Dark". The hair color `0–3` is in the order of "Dark chestnut", "Chestnut", "Red", "Honey". The palette acts on all face and hair variants with one set of values.

#### Scenario: Palette over the selected appearance
- **WHEN** player uses one of four skin tones or four hair colors
- **THEN** the material of the selected part varies according to the palette, and the geometry, fit and identifiers of the parts are preserved.

### Requirement: Joints and deformation of parts
The parts of the same profile SHALL be independently aligned on a common skeleton. The neck, shoulders, pelvis, face and hair are given reference coordinates, joint boundaries and material rules. The arms retain the grip and attachment of objects, the legs retain the support of the feet and the fitting of shoes. The boundary of the joint is preserved in animation. The hair has rules for hiding under the headgear.

#### Scenario: Different Heads and Faces
- **WHEN** every face and every hairstyle fits on all the heads of their profile
- **THEN** the lines and the lines of the hair fall into place, and in neutral posture and movement, there are no visible slits, no overlapping of surfaces, no separation from the head.

#### Scenario: Close-up face plan
- **WHEN** the player looks at the face from the front and three-quarters in the editor.
- **THEN** the eye areas and noses form a solid outer surface, with no double contours or dark seams, the hard face is visible from the covered eyelids, the brows, the corners of the mouth, and the soft face is visible from the open look and smile.

#### Scenario: Different proportions under the starting clothes
- **WHEN** the hero is assembled from extreme silhouette options of the torso, arms and legs
- **THEN** the bottom layer and the starting set fit, the masks cover the desired parts, the roller and lid are held in the hands, the feet remain on the ground when walking

### Requirement: Checking the Parts Catalogue
Verification SHALL cover identifiers and number of variants, pairwise compatibility of adjacent parts and extreme silhouette assemblies in animations. The whole combination inherits the confirmed compatibility of each joint. Godot downloads selected parts and reuses the common resources, respecting the budgets of web-build.

#### Scenario: Accepting a new version
- **WHEN** add to the catalogue the option of torso, hands, legs, head, hairstyle or face
- **THEN** it's tested with all the neighboring profiles, with the start kit and the movements that cover it, and in the game frame and the equipment model, it's distinguishable and retains the overall style.

#### Scenario: Meeting of two heroes of the same profile
- **WHEN** in the frame are a tall narrow-shouldered character and a stocky broad-shouldered character
- **THEN** the height, shoulders and hairstyle are visible in the scene, the facial differences are visible when you look closely at the model, the equipment matches the shape of the body and retains the attachment points.

### Requirement: Separate production in Blender
Body, clothing, hats, shoes, backpacks, weapons and other items SHALL be separate controlled assets. Blender is used to clean and fit imported models, prepare the skeleton, weights and attachment points. Godot collects procedural rigid objects at the same attachment points. Deformable clothing is coordinated with the body skeleton; rigid objects have agreed pivot and attachment points.

#### Scenario: Preparing roller coasters and clothes
- **WHEN** shirt, roller and shield cover are prepared
- **THEN** shirt deforms with the body, and the roller and lid use their own geometry and tuned mounts without merging with the body

#### Scenario: Export of textured assets
- **WHEN** body part or object imported into Godot
- **THEN** textures match UV scans, visible surfaces have assigned materials, finishes retain the difference between fabric, leather, wood and metal when changing lights and in the big picture.

### Requirement: Equipment with the game itself
Godot SHALL collect the appearance of the server state of the equipment and change the individual elements without regeneration of the body and without resetting the identity or progress. Items have slot metadata, compatibility, fitting and mounting options; visual slots can be more than existing feature slots. Wearing is determined by the decisions of the hero and rules, not direct control of the player.

#### Scenario: A change of arms
- **WHEN** the hero himself changes the roller to the ladle
- **THEN** the client removes the old model and fastens the new one with the correct grip, preserving the body, clothes and condition of the character.

#### Scenario: Change of equipment after a general sortie
- **WHEN** hero changes weapons after going on a trip with a mercenary
- **THEN** the new kit affects the available activities and the key to the combat habit, profile, memory of the general combat and attitude to the satellite are preserved.

#### Scenario: Unsupported combination
- **WHEN** for the chosen clothing there is no compatible fit on the body or combination of layers
- **THEN** the combination is not applied until the tested variant is prepared; the clothing is not stretched arbitrarily over the incompatible model

#### Scenario: Equipment on the model
- **WHEN** heroes change weapons or clothes in the world
- **THEN** the scene and model in the hero drop-down section use the same server kit and the same body profile.

#### Scenario: Chain and two-handed grip
- **WHEN** hero wears chain and holds two-handed weapons
- **THEN** the chain is tied to the neck in the current position, and both hands hold the pole in front of the body, taking into account the build.

#### Scenario: Distinct landing options
- **WHEN** the hero and the heroine are in one set.
- **THEN** hairstyle, shoulder and hip proportions, chest line and body fit allow you to distinguish between their silhouettes, and the clothing and armor are tailored to each profile.

#### Scenario: Empty slot
- **WHEN** the thing breaks down and frees up the slot
- **THEN** both models remove the weapon or shield from their hand, and when the clothes break, both models show the bottom layer without armor, and the corresponding slot is marked as free.

#### Scenario: Weapons in the palm of your hand
- **WHEN** A hero or companion holds weapons, including a staff, bow or crossbow
- **THEN** the orientation depends on the type of weapon and follows the hand in the scene and in the portrait of the equipment.

#### Scenario: Shooting shot
- **WHEN** the server allows an attack with an arrow, bolt or stone
- **THEN** the scene shows the appropriate projectile and animation of the shot, and when using a two-handed weapon, the object of the second hand is hidden.

#### Scenario: Sleep in a tavern
- **WHEN** hero sleeps in a room on the second floor
- **THEN** the model in the room shows the bottom layer of clothing without weapons, shields, armor and accessories. The state of the slots is stored in storage. After sleep, the model displays the clothes worn.

#### Scenario: Visitors at the table
- **WHEN** A hero or adventurer sits at a table in a tavern or guild.
- **THEN** the model holds a mug instead of a weapon and a shield, the character raises the mug to his mouth and gestures with his free hand, and the clothes are displayed again when the character stands up.

### Requirement: Displaying hairdresser's cosmetics
The catalogue SHALL provide stable identifiers for the hairstyles, beards, body designs and makeup that are supported. Drawings and makeup use separate cosmetic layers. Headgear hides or replaces the hair mix according to the rules of fitting, and clothing hides the pattern on the covered body part. Removing the equipment restores the appearance of the chosen look.

#### Scenario: Drawing under clothes
- **WHEN** the hero with a drawing on his forearm puts on his sleeves and then removes them
- **THEN** the closed part of the drawing disappears under the sleeve and is again visible on the open skin.

### Requirement: Comic equipment
The catalogue of equipment SHALL support parody-comic items with clear combat purpose: a roller-pin instead of a sword, a pan lid instead of a shield and other household items. The starting test set includes a roller-pin and a shield lid. Comism does not negate the correct grip, fastening and readability of the silhouette.

#### Scenario: A domestic hero
- **WHEN** character equipped with a roller and a lid
- **THEN** objects are visually recognizable, match weapons and defense roles, and use suitable combat animations

### Requirement: Checking landing in motion
Every supported body, clothing and item combination SHALL be tested in Blender and Godot on waiting, walking, attacking, defending, taking damage, defeat, interacting and sitting down. Inadmissible intersections, exposure due to deformation, detachment of objects from hands and the fall of weapons into the head or body are also corrected in large previews.

#### Scenario: Checking the kit
- **WHEN** the starting kit is worn on each supported body.
- **THEN** check all of the listed postures and transitions; if problems are adjusted weights, landing, fastening, grip or animation before taking the asset

#### Scenario: Peace, walking and gesture in the fitting room
- **WHEN** the artist plays rest, walking and a welcoming gesture on the control physique
- **THEN** when you're walking and at rest, your palms are facing the body, and when you gesture, the cuffs are above the elbow, the sleeve keeps the landing, the fingers and the hem move without stretching.

#### Scenario: Hidden areas of the body
- **WHEN** clothing covers the area of the body and a mask is used to prevent crossings
- **THEN** only documented covered areas are hidden, and when removing or replacing clothes, visibility is restored correctly.

### Requirement: Procedural catalogue of equipment
The catalogue SHALL create new 1000 records from 40 families, five levels and five trim options. The ID is defined by family, level and finish. The record sets the characteristics, bonus and visual representation. The tag for the quality of the prey is stored separately. The equipment is issued from conventional combat, chests, bosses and an updated stock of forges. Old starter identifiers retain meaning.

#### Scenario: Satellite Equipment
- **WHEN** satellite appears in the scene
- **THEN** magician and healer are recognizable by the fabric and staff, a warrior and paladin by heavy armor and shield, a hunter by skin and bow.

#### Scenario: The New Thing to Keep
- **WHEN** hero with procedural thing is preserved
- **THEN** when loading, the same thing is restored, its quality, strength and visual set.

### Requirement: Distinct equipment
The equipment families SHALL be distinguished on the game camera by silhouette or large detail. The finish and color can clarify the option within the family. The special find gets its own name, recognizable detail, origin and clear game purpose. The item card shows the purpose separately from the short author's signature.

#### Scenario: Two recognizable shields
- **WHEN** two different shields are shown on the hero from the game camera in the same light and without color
- **THEN** the player distinguishes the shapes by contour or large detail, the color of the finish and the signature are not the only differences.

#### Scenario: A back-up exit
- **WHEN** hero finds the shield "Spare exit"
- **THEN** the player recognizes the piece of door with the handle and the chip, and the card shows where the thing came from, what it gives, and what it's connected to, if there's a confirmed connection.

### Requirement: Selecting Things for Business
The hero and the adventurer SHALL evaluate the special properties of the equipment in the context of their purpose, role and experience. The actual effect is set by the server. If the character left the thing because of its usefulness for the current case, the reason can be shown in a card or diary based on the decision data.

#### Scenario: Lada is preparing for exploration
- **WHEN** lada has a reconnaissance jacket and heavier armor with better protection.
- **THEN** if Lada leaves his jacket for reconnaissance, the player sees that reason.

### Requirement: Reuse of equipment
The family SHALL reuse compatible mixes, parts and materials between options. Major features are transmitted by geometry. Texture resolution and additional maps are selected based on the result in the Godot web. Before expanding the catalog, readability, landing, size of the add-on to the web-assembly and load in the scene with the squad are checked.

#### Scenario: Two variants of one finish
- **WHEN** from the same mix, a different color and finishing option are created
- **THEN** the model uses common geometry and compatible maps, and new textures or materials are added only for the confirmed apparent difference.

#### Scenario: Equipment in motion and close-up
- **WHEN** pilot items are shown at the game distance, in the card and in motion with the squad
- **THEN** distinctive details remain readable, mounts are held, and the size of the web-assembly and frame time are compared with the original scene

### Requirement: The grip of a one-handed axe
The one-handed axe SHALL be mounted with a handle in the right hand, and in the waiting area, the cutting edge faces down.

#### Scenario: Inspection of an axe in hand
- **WHEN** the hero holds a one-handed axe in a scene or on a portrait of equipment
- **THEN** the handle passes through the closed grip and follows the brush when moving.

### Requirement: Fixing equipment from opponents and SPC
Weapons, shields, clothing and work equipment SHALL keep the mounting points of opponents and NPCs in the stand and when moving. The arms of swords and hammers pass through the wrist across the forearms. The long staffs are held at an angle to the hand.

#### Scenario: Bone guard strike
- **WHEN** guards stand or attack in Archives
- **THEN** the sword's handle remains in the right hand, and the blade moves away from the forearm and moves with the hand.
