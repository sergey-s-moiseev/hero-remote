# Planting equipment - design

## Context
The Godot scene collects the character's appearance in `HeroAvatar.configure()`. Hard objects build. `EquipmentVisual.build()` then `_update_generated()` into `godot/assets/hero_avatar.gd` put them in the nest of the palm, on the back or on the chest. Shield and two-handed weapons are matched by each frame.`_align_shield`, `_align_two_handed_weapon` ), the chain follows the head. Clothing - skinned clothes on the skeleton of the body (`CatalogHero.wear()` ), the sleeves are tied to the shoulder bones. The size of the figure - constant `actor.scale = 1.82`. The page communicates with the scene through string variables `window.heroRemote*` The scene is interrogated by each frame.

The catalogue skeleton is checked by headless: 15 bones, all rest scale 1; `spine` is the parent of the head and shoulders, limbs go chained. The wardrobe lies in the same space as the body, with a single transform. In Godot 4.6, the position of the bone posture replaces the rest position in the parent system, rather than being added to it.

## Goals / Non-Goals
Goals:
- to rule the landing of objects, clothes, grip points and proportions of the figure, looking at a live model in the poses of the game;
- save edits to a file that leaves with the assembly to any stand and rolls back through git;
- The empty file reproduces the current character without distinction.

Non-Goals:
- editing of scales and local intersections of clothing in the joints is Blender;
- Planting, depending on the posture or physique (except for clothes that have a wardrobe already on the physique);
- 3D-gizmo turn, head scale, editing the appearance of the individual hero.

## Decisions

### File in repository, not database
Landing is content, not stand setting: one truth for all environments, discernible in diff. The file is in the `hero_remote/` package and enters the image via `COPY hero_remote/`. The path redefined `HERO_REMOTE_FIT_FILE`. The server reads the file at each `/api/view` - editing on the disk is picked up without restarting. The booth container runs under uid 10001 and cannot write it: saves 409 with an explanation, the page offers a download of the wall, and who wants to edit the wall.

Atomic replacement does not protect against tabs loaded before someone else’s change, such as after git pull. Therefore, `GET /api/admin/fit` it gives an audit — an imprint of the contents of the file — and `PUT` i have to repeat it.; outdated audit responds to 409 and the draft stays on the page. A file that cannot be read or disassembled must not break the game: `/api/view` he writes the error in a journal and gives away the empty notes. `GET /api/admin/fit` respondent 409 with reason.

### Keys and units
- subject: `gender/slot/shape[/model][/stowed]`, slots `main_hand`, `off_hand`, `accessory`; `model` is added when the object has its own glb (for example, a fettered roller), otherwise editing common to the form; `stowed` - shield behind the back with two-handed weapons.
- clothing: `gender/build/outfit/garment`, garment - top style, `trousers`, `boot_l`, `boot_r`;
- palm: `gender/hand.R`, `gender/hand.L`;
- Figure: `gender/body`.

General writing diagram: `offset` in meters in parent space, `rotate` in degrees around the object's own axes in the order of YXZ, as reads `Basis.from_euler`, `scale` in the axes. Figure: `size`, `torso [width, depth]`, `upper_arm|forearm|thigh|shin [length, thickness]`. The server checks the structure and limits, discards identical records and writes a file sorting keys. Rotating a two-handed weapon around the longitudinal axis does not break the grip; the second transverse example shows this in the arched hand.

### Subjects: Basic Transform in Meta
`_update_generated()` saves the transformation calculated by the current code to the meta `fit_base`, then superimposes the record. Alignment of the shield and the two-handed weapon each frame multiplies the result by the saved turn. Reuse always comes from the base, so the edits do not accumulate. The node hierarchy does not change: the rest of the code continues to work with the `generated[slot]`.

### Clothing: correction in the anchoring space
The skinny mesh cannot be moved like a knot. The record is applied to the skin's bind postures: `bind' = bind · D`, where `D` is the displacement, rotation and scale around the center of the product in the space of the vertices. The mesh is deformed by the bones as before, so the sleeves bend with the arms. The displacement is stored in meters around the character and divided by the scale of the skeleton, because the mesh is drawn in its units. The skin is duplicated by the instance of the garment, the imported resource is not touched; reuse is counted from the original, and the reset returns it.

### Palms and figure
The grip point is the base plus the record. Each frame is reduced to a single world scale: the gear retains its size and follows only the position and rotation of the hand. At single proportions, the formula is the same as the previous `Vector3.ONE / rig_scale`.

The scale of the bone in Godot is inherited by the daughter bones: an elongated shoulder would stretch the forearm and skew it on the fold. Therefore, the proportions are made differently. The area of bone scales around her joint inside the skin — only the tops with her scales are affected. The daughter joint shifts by the same amount of posture recording `rest.origin × scale`. As a result, the elongated limb remains intact, nothing further along the chain is stretched, and the shoulders diverge along with the width of the torso. The axes "length" and "width" are calculated from the rest-poses of the skeleton. The scale of the root of the model and the anchor of the accessory and equipment behind the back are multiplied by `size`.

### Approximate
The `/admin/fitting` page embeds the same scene assembly with the fourth `?fitting` mode. The `hero_fitting.gd` scene inherits lighting and camera previews of the gear, shows poses from the game's dictionary and knows the key rules: after each appearance change, it publishes a target-key match, the page calculates nothing. The avatar is processed before the scene, so drag and drop is counted on the current frame's nest.

### The pointer is in the parent
All work with the pointer remains on the page through overlay and `setPointerCapture` as in the existing `creator-drag` and `equipment-drag` : canvas Godot in the frame does not hold the grip outside the frame. The scene gets intentions (`pick`, `drag`, `nudge`, `release` through `window.heroRemoteFittingInput`. One string variable loses commands that come between two frames, so the page holds the queue of intentions with numbers and shoots only those confirmed by the scene.; The scene misses the already processed ones. `pick` it leaves when you press it, and the first movement waits for a response to get into what you pressed.

## Risks / Trade-offs
- The growth-out-of-avatar attachments (1.64 first-person camera, 1.05 projectile origin, 2.43 name in `view.gd`) do not scale with `size`.
- The portraits don’t reflect the proportions.
- `tools/hero_pair_preview/verify_equipment.gd` checks the landing constants and does not read the file; it stays true until the base constants change.
- The default values are single: the look doesn't change until the wearer moves the slider. Proportions are the wearer's tool, the correct values are matched by the eyes in a live client.

## Remaining Validation
- Live client: Shift of clothing through bind poses is visible on the model and picked up by the renderer without reassembly; the saved file changes the landing in the game after the page is reloaded.
- Headless checks in `.bench/check_equipment_fit.gd` and `.bench/check_fitting_scene.gd` confirm identity without records, exact shift of each type of editing and reset.
