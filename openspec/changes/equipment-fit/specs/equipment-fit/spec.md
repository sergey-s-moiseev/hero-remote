# Landing equipment - file, client and fitting room

## ADDED Requirements

### Requirement: Landing file
The server SHALL store the landing edits in the `hero_remote/equipment_fit.json` JSON file of the form `{"version": 1, "entries": {…}}` and give its contents to the `fit` field in `/api/view`. The missing file and empty `entries` mean no edits. The path to the file must be redefined by the `HERO_REMOTE_FIT_FILE` variable.

#### Scenario: File not yet created
- **WHEN** the administrator has not yet saved anything.
- **THEN** `/api/view` brings back `fit` with empty `entries`, and the scene gathers characters without edits

#### Scenario: File has changed on the disk
- **WHEN** the file was updated in checkout, for example, after git pull
- **THEN** next `/api/view` gives new content without restarting the server

### Requirement: Identity without edits
The client SHALL, in the absence of a record for the purpose, apply the current landing: the position, rotation and scale of items, clothing and grip points, as well as the size of the figure coincide with the specified code.

#### Scenario: Accessory is worn in a sitting position
- **WHEN** the character puts on an accessory at the table
- **THEN** the attachment point retains the position relative to the bone, and the character's shift to the chair is not part of the landing correction.

#### Scenario: Empty records
- **WHEN** `entries` is empty empty empty
- **THEN** transformations of objects and nests of grip coincide with the previous formulas, clothes and figure do not differ from the current ones.

### Requirement: Editing the subject
The client SHALL apply to the slot subject `main_hand`, `off_hand` or `accessory` a key recording `gender/slot/shape[/model][/stowed]`: `offset` in meters in space of the parent, `rotate` in degrees around the own axes of the subject, `scale` on the axes. The shield and two-handed weapon must maintain a saved turn when aligned on the torso and second hand.

#### Scenario: Shield removed from hand
- **WHEN** `female/off_hand/kite_shield` moves the shield by two centimeters
- **THEN** the drop-shaped shield is shifted two centimeters relative to the palm of any heroine with this shield, in a stand and when walking, and remains unfolded outside the torso.

#### Scenario: Hiking and protective racks
- **WHEN** varya stands, walks or passes to protection with a shield in hand
- **THEN** in the marching stand, the shield hangs vertically from the side at the left hand
- **AND** when defending, the hand rises and the front side of the shield turns to the enemy.

#### Scenario: The shield behind
- **WHEN** hero with two-handed weapon and shield in second hand has a record with the suffix `/stowed`
- **THEN** shield behind the back is shifted by the record, and the shield in the hand without the suffix does not change
- **AND** for an equipped cloak or backpack, an additional gap is provided

#### Scenario: An object with its own model
- **WHEN** two objects have the same shape, but one has its own model, and the record contains its name.
- **THEN** editing only applies to the object with this model, and the second object of the form is edited without the model name

### Requirement: Editing clothes
The client SHALL apply to skinned clothing a `gender/build/outfit/garment` key recording in the binding space before bone deformation: `offset`, `rotate` and `scale` are considered around the center of the product. Garment is one of the upper styles, `trousers`, `boot_l` or `boot_r`. Clothing must continue to follow the pose. On the other field or physique, the clothing must remain unchanged.

#### Scenario: Armor is great on a strong hero
- **WHEN** `male/2/outfit/guard` is a 1.04 scale.
- **THEN** the watch armor on a strong hero is increased by four percent around its center and bends with the body, and on the average and slender physique and on the heroin does not change.

### Requirement: Crackpoints
The client SHALL apply to the socket in the palm a record with the key `gender/hand.R` or `gender/hand.L`: `offset` and `rotate` with respect to the hand.

#### Scenario: The encircled roller coaster drowned in the palm of her hand
- **WHEN** `male/hand.R` takes the nest a centimeter forward
- **THEN** each object in the right hand of the hero is shifted one centimeter forward, and the object in the left hand does not change.

### Requirement: Proportions of the figure
The client SHALL apply the `gender/body` key to the figure: the total size of the `size`, the width and depth of the torso, the length and thickness of the shoulder, forearm, thigh and shin. The edit must apply to all characters of this sex: hero, companions and citizens. The hand should retain the size, and the anchor of the accessory and equipment behind the back should follow the overall size.

#### Scenario: The heroine will be raised torso
- **WHEN** `female/body` sets the depth of the torso of the 1.03
- **THEN** the torso of the heroine, companions and townspeople is three percent deeper with clothes, and the roller in the hand is the same size.

### Requirement: Live fitting tool
The admin panel SHALL offer `/admin/fitting` with a live 3D scene. Choose gender and appearance as in the creator, a pose (idle, step, attack, hit, magic, shot, defend, talk, potion, flee, sit, pray), and catalog, starter, or villager gear for four slots. Rotate or zoom the character. Drag the target or edit offset, rotation, scale, and body proportions numerically. Changes SHALL appear immediately.

#### Scenario: Shield is pulled back by dragging
- **WHEN** the administrator selects the heroine, puts on a drop-shaped shield and drags it in the second hand.
- **THEN** the shield moves after the pointer in the plane of the screen, the displacement fields show new values, and the character in the game does not change until the screen is saved.

#### Scenario: Position to check
- **WHEN** the administrator switches the position to "step"
- **THEN** the character steps on the spot in his gear and clothes, and the landing is visible in motion.

### Requirement: Preserving landing
`PUT /api/admin/fit` SHALL require administrator credentials, check the structure and limits of the document, discard identical entries, and record the file atomically. An incorrect document must return 422. A file that is not available for recording must return 409 with an explanation; the page must suggest that you download JSON.

#### Scenario: Wrong record
- **WHEN** the document contains a record with an unknown key or an out-of-bounds offset
- **THEN** the server responds to 422, the file remains the same.

#### Scenario: Read-only stand
- **WHEN** file is not available for recording by the server process
- **THEN** save responds with an error with an explanation, the page offers to download JSON, the game continues to work with the previous file

### Requirement: Saved in the game
The game page SHALL pass the document to the scene before any Godot scene is loaded, and the scene must collect all the characters from the saved landing after the page is reloaded.

#### Scenario: The edit gets into the game
- **WHEN** the administrator saved the landing and reloaded the game page
- **THEN** hero, companions and citizens show up with saved edits
