# Animation library - bake, packer and format

## ADDED Requirements

### Requirement: The baked goods tool
`tools/bake_animation.py` SHALL transfer Mixamo clips to the `godot/hero_catalog/male.glb` reference body skeleton using the formulas and bone matching (`references/retarget_probe.py`): 15 bones, arm alignment from A-position to T-position, leg-length scale. Entrance - FBX from `.bench/mixamo-library/clips/` and `tools/animation_clips.tsv`; output - JSON tracks in the Godot and `index.json` axes.

#### Scenario: Clips from the clip set
- **WHEN** the performer launches the bake with `--ids walk,talk_a`
- **THEN** `.bench/animation-bake/` appears in `walk.json`, `talk_a.json`, `sheets/walk.png`, `sheets/talk_a.png`, and by recording in `index.json`.

#### Scenario: Lacking source bone
- **WHEN** FBX has no `mixamorig:LeftForeArm` bone
- **THEN** bake stops with the exit code 2 and a message with the name of the clip and the bone, the files of this clip are not recorded

### Requirement: Bringing "into place"
The instrument SHALL subtract from the clip the horizontal pelvic shift (linear per clip) and the rotation of the pelvis around the vertical until the pelvic axis has deviated from the vertical more than at 35°; recumbent clips must be kept. The length of the subtracted path of the clips `moving` should be recorded in `distance`; the vertical stroke of the pelvis should remain in the track.

#### Scenario: Walking
- **WHEN** `walk` clip with `moving` flag
- **THEN** the pelvis does not move horizontally in any frame, and the `distance` is equal to the length of the source path in model units.

#### Scenario: A thrust with a move forward
- **WHEN** `slash` single clip without `moving` flag
- **THEN** swing and body return are saved, the total shift per clip is zero, and the initial shift is recorded in `travel`

#### Scenario: The recumbent clip
- **WHEN** baked with `sleep`
- **THEN** pelvic rotation is not subtracted, the supine posture is retained

### Requirement: Resampling in 24 fps
The tool SHALL produce frames in moments `start + k·30/24`: cycle - `round((end − start)·0,8)` frames without repeating the last, single clip - frame more, with the final pose. The angle between the poses of the first frame and the frame next to the last, more 8° should be considered a failure for the cycle.

#### Scenario: Cycle closes
- **WHEN** `walk` cycle first and next after last frames differ less than 8°
- **THEN** the bake gives a clip of the length of `N/24` seconds with `loop: true`

#### Scenario: Cycle is broken
- **WHEN** trimming of the cycle takes place in the middle of the step
- **THEN** bake fails with the code 2 and the name of the clip, the performer changes the range in TSV

### Requirement: Contact list
For each clip, the tool SHALL render a contact sheet: eight uniform frames, a view of three-quarters; for cycles, the first frame and the next frame after the last one are next to each other; the clip should be considered included only after viewing the sheet and marking in `references/clip-set.md`.

#### Scenario: A sheet before inclusion
- **WHEN** the slack was working for `talk_a`.
- **THEN** the performer views `sheets/talk_a.png` and assigns the status of approved or replaced to `clip-set.md`.

#### Scenario: Defect on the leaf
- **WHEN** the sheet shows a constant movement of the head in the clip of gait or selection on the run instead of lifting
- **THEN** the performer takes a reserve candidate from the table and repeats the baker for this id

### Requirement: Intermediate files outside git
FBX and JSON bakes SHALL only be stored in `.bench/` and not be included in git. The repository should get a single file of the `godot/assets/animations/animation_library.res` library and clip lists.

#### Scenario: After the bake
- **WHEN** bake and packer worked out
- **THEN** `git status` shows the new `animation_library.res`, and `.bench/animation-bake/` and `.bench/mixamo-library/clips/` are not displayed

### Requirement: Packer and Library Format
`tools/pack_animation_library.gd` Godot headless SHALL collect one resource. `AnimationLibrary` from JSON Bakes: For the clip, `Animation` s 15 pelvic position paths and pelvic line, length `N/24` seconds, `LOOP_LINEAR` for cycles and `LOOP_NONE` singles, with meth `id`, `loop`, `distance`, `contact`, `anchor`, `source`, `start`, `end`. The names of the clips are id from the clip set.

#### Scenario: Search for clip
- **WHEN** customer requests `talk_a` clip from library
- **THEN** `Animation` gives a `N/24` length of seconds with a cycle and meth `source` equal to `Talking.fbx`

#### Scenario: Singles clip
- **WHEN** customer requests `slash`
- **THEN** resource gives `Animation` without a cycle, with a meth `contact` within 0,21–0,27 seconds

### Requirement: Tracks of the reference body
The tracks SHALL store local rotations of the posture for the body `male`: `L(b) = G(parent)⁻¹ · G(b)`, `G(b) = D(b) · R0m(b)`, where `D` is the world rotation of the bone relative to rest from the baker. The client on the remaining bodies must apply the correction `L'(b) = E(parent)⁻¹ · L(b) · E(b)`, `E(b) = R0m(b)⁻¹ · R0(b)`, and multiply the displacement of the pelvis by the ratio of the leg length of the body to `male`.

#### Scenario: Feet of the heroine
- **WHEN** `walk` is played on the body of `female`.
- **THEN** the foot in each frame is on the floor in the same way as on the `male`, without tilting at 10°

#### Scenario: The brushes of a slim body
- **WHEN** `write` is played on the `male-slim`.
- **THEN** the world's brush turns differ from `D · R0` no more than 0,5°

### Requirement: Thinning and compression
Packer SHALL bring neighboring quaternions to one hemisphere, then apply `Animation.optimize(0.01, 0.0087, 3)` and `Animation.compress()`. If the compression gives the artifacts of mixing in Godot 4.6.3, it should be turned off and the budget is reached by clipping.

#### Scenario: Pose undisturbed
- **WHEN** `tools/check_animation_library.gd` compares the posture of the clip before and after `compress()`
- **THEN** the angle between the turns of each bone does not exceed 0,5°.

### Requirement: Library budget
`godot/assets/animations/animation_library.res` SHALL weigh no more than 1 048 576 byte; `index.pck` web build growth is no more than that. Packer should stop with the 1 output code and the clip-byte table while the file is larger; the shortening is in order from `clip-set.md`.

#### Scenario: Exceeding
- **WHEN** the resource weighs 1 200 000 byte
- **THEN** the packer does not write the file to `godot/assets/animations/`, prints the sizing table and comes out with the code 1

#### Scenario: After the cut
- **WHEN** talk and work cycles are cut in order
- **THEN** the resource weighs no more than 1 048 576 byte, the packer comes with the code 0

### Requirement: Contact Reception
Combat single clips SHALL be cut so that the contact frame falls on the 0,24 from the beginning (0,18 with for `shoot`), with a tolerance of ±0,03 with. Packer must not miss the clip out of tolerance.

#### Scenario: Sword strike
- **WHEN** `slash` baked with contact frame on seventh cropping frame
- **THEN** meta `contact` is equal to 0,233 with and falls into the tolerance

#### Scenario: Shot
- **WHEN** `shoot` baked with descent on the sixth frame
- **THEN** meta `contact` equals 0,20 with, packer skips the clip

### Requirement: Reproducibility and verification
The same version of `tools/animation_clips.tsv` and FBX SHALL give the same resource. `tools/check_animation_library.gd` should check the structure of clips, contact windows and matching world turns on all six bodies after correction (no more than 0,5°); `tools/build_animation_library.sh` should launch it after packer.

#### Scenario: Reassembly
- **WHEN** the player twice starts `tools/build_animation_library.sh` without changes to inputs
- **THEN** `animation_library.res` by byte matches, the check comes out with the code 0

#### Scenario: Correction on the body
- **WHEN** the test applies the clip `slash` to the body of `female-fuller` with the amendment
- **THEN** the world rotation of each bone differs from the `D · R0` by no more than 0,5°.
