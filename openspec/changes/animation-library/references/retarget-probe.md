# A sample of transferring Mixamo clips to the skeleton of characters

Date: 2026-11-29. The goal is to see if the current skeleton is enough for the Mixamo animation library or if it needs to be changed. One-time trial: the [retarget_probe.py](retarget_probe.py) script is not a gaming tool. These are offline renders: they only answer the question "easy or not"; receiving in a live client remains a change task.

## What's done?

- Body: `godot/hero_catalog/male.glb`, skeleton `Character`, 15 bones, rest posture A-pose (hands under 30°), growth 1,0245 m in Blender.
- Clips: `.bench/mixamo-library/clips/*.fbx` (mirror of the Mixamo library, single skeleton of `mixamorig` from 65 bones, 30 frames / s).
- For each clip, six even frames, a Workbench render, a three-quarter view at the front. Leafs: [1](probe/sheet_01_Walking.png), [2](probe/sheet_02_Writing.png), [3](probe/sheet_03_Injured_Walking.png), [4](probe/sheet_04_Bartending.png), [5](probe/sheet_05_Talking.png).

## Bone matching

| Character bone | Source | Commentary |
|---|---|---|
| `hips` | `mixamorig:Hips` | whole turn; shift × 0,5026 (leg length ratio) |
| `spine` | `Spine1`, `Spine2` | Slerp 0,5 (average) of world turns |
| `head` | `Head` | The world turn already involves the neck. |
| `upper_arm.L/R` | `LeftArm` / `RightArm` | with alignment of the A-pose → T-pose |
| `forearm.L/R` | `LeftForeArm` / `RightForeArm` | leveling |
| `hand.L/R` | `LeftHand` / `RightHand` | leveling |
| `thigh.L/R` | `LeftUpLeg` / `RightUpLeg` | |
| `shin.L/R` | `LeftLeg` / `RightLeg` | |
| `foot.L/R` | `LeftFoot` / `RightFoot` | |

Not tolerated: collarbone (their movement is already entering the world shoulder turn), `Spine`, `Neck`, fingers and foot socks - the character does not have such bones. The grip is closed by the blend-forms `GripL`, `GripR`.

## Formulas

All turns are counted in the world axes of Blender.

- Rotation of the source relative to rest posture: `D = Rs(t) · Rs(rest)⁻¹`.
- Character bone rotation: `Rt(t) = D · C · Rt(rest)`, where `C` is alignment (hands only: minimal rotation from the direction of the bone in A-position to the direction in T-position), for the remaining bones of `C = I`.
- Child bones follow the parent: the local matrix of `B = (Mp · Mp0⁻¹ · Mb0)⁻¹ · Mb`.
- "In place": horizontal pelvic shift per clip is considered linear and subtracted; rotation of the pelvis around the vertical is subtracted from all bones until the axis of the pelvis has deviated from the vertical more than at 35° (for the supine position, turn is not touched).

## The result

| clip | Leglo. | Observation |
|---|---|---|
| Walking | yes | step on the spot; in this clip, the hero turns his head - for the base of gait, choose another option |
| Injured_Walking | yes | cleft-handed |
| Zombie_Walk | yes | crooked-walk |
| Sword_And_Shield_Attack | yes | deep slap with swing, body and legs read |
| Punching | yes | distance-kick |
| Magic_Heal | yes | caste with two hands, reads like a spell |
| Talking | yes | gesture with one hand, the elbow bends |
| Standing_Greeting | yes | head-to-head |
| Shaking_Head_No | yes | Only the head moves, the hands move. |
| Laughing | yes | head back, hand gestures |
| Writing | yes | sitting, leaning forward, hand writing |
| Sitting_Idle_4 | yes | sitting upright, hands on hips |
| Cards | yes | hand-out |
| Drinking | yes | The hand goes up to the mouth, the head rolls back. |
| Laying_Sleeping | yes | lie-down |
| Praying_4 | yes | kneeling, palms folded |
| Bartending | yes | Pour and serve, both hands busy |
| Arm_Stretching | yes | sipping |
| Pick_Up_Item | partly | This is a pick-up on the run; to "lift from the ground" you need another clip |

Shift of the body in the original clips during the show (in the meters of the model): Walking −0,66, Sword_And_Shield_Attack −1,14, Injured_Walking −0,73, Zombie_Walk −0,57, Pick_Up_Item −2,29. The gestures, sitting and recumbent clips do not shift.

## Conclusions

1. **We don't change the skeleton.** 15 the bones are enough for conversations, emotions, everyday life, work, walks and combat. No neck and shoulders.
2. **Z Clips must be brought "in place."** In the mirror are clips with the movement of the body around the world and turn; the pipeline must subtract both.
3. **Each clip is viewed before inclusion.** The same title clips differ in content (see below).`Walking` looking back, `Pick_Up_Item` on the run. Pipeline tool renders the contact sheet, the performer chooses on it.
4. **The arms are shorter than the source.** The brushes do not reach the same points relative to the body.; On a gaming camera, this is acceptable, but hand-to-face gestures are checked in the client.
5. **The order of the quaternion component in Blender `(w, x, y, z)`.** This tripped the first version of the test (characters stood with their backs).

## That the sample didn't check.

- Reproduction and mixing in Godot, speed and smoothness of transitions.
- The body of the female profile and slim/fuller physique.
- Clothing wardrobe in new poses: crevices, holes, intersections in the elbows and knees.
- Landing on the chairs of the tavern and guild, sleeping position on the bed, grip of weapons and objects in new poses.
- Game camera readability and performance with 20+ characters.
