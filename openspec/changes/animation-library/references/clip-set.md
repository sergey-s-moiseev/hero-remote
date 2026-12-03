# Clip-set v1

Date: 2026-11-29. Clip Set – a list of clips that fall into the library `godot/assets/animations/animation_library.res`. Sources - Mixamo mirrors in `.bench/mixamo-library/clips/` (outside git), Mixamo candidates and identifiers [clip-manifest.tsv](clip-manifest.tsv). Working formulas and matching of bones - in [retarget-probe.md](retarget-probe.md).

## How to read a table

- **id** is the name of the clip in the library (`AnimationLibrary`, `mix` section) and in all the tables of the client. Name is by body movement, not by character: one clip is played by both the hero and the NPC.
- **frames** - the range of frames of the source (30 fps, counting from scratch), which goes into the baker; "all" - from the first to the last frame.
- **vid** - `loop` (looped) or `one-shot`; "with movement" - the clip goes around the world, and the bake subtracts the path (it is recorded in `distance`).
- **mask** - `full` (whole body moves) or `upper` (only torso, head and arms; pelvis and legs remain from the bottom layer).
- **contact** - for combat singles: a moment in the clip that should coincide with the stroke of the round (0,24 with, for shot 0,18 c). The artist notes the frame of the source on the contact sheet: complete straightening of the hand, lowering of the bowstring, ejection of the hands.
- **anchor** is the frame range by which the packer calculates the average pelvic displacement (`anchor`) for landing; dashboard - the clip does not rely on furniture.
- **Zopora on the ground** - in clips with anchor the body sits or lies down, so the "body below the ground" check is turned off for them (`ground` in TSV). `write` and `type` play the second stand sitting and the standing overlay - at the counter.
- **spare** is a candidate for the same id if the main one does not pass along the sheet.

Each clip is viewed on a contact sheet (sample rule) before being turned on, and status is in the last column: before being viewed on all `candidate`s.

## Supports and Proxies (Sergei’s Decisions)

- The blacksmith and other “hammers” – `Standing_Melee_Attack_Downward`.
- Sweeping and wiping - `Standing_1H_Magic_Attack_02` (side swing).
- Crossbow – clips of onions (`shoot`, `aim`).
- "Lift from the ground" - `Pick_Up_Item_2`; `Pick_Up_Item` from the sample is not suitable (selection on the run).

## Table

### Movement and rack

| id | source | staff | look | mask | contact | anchor | appointment | play | spare |
|---|---|---|---|---|---|---|---|---|---|
| `idle` | `Idle.fbx` | all (121) | cycle | — | — | — | breath-hold | `idle`, `combat` without reception, all standing states | `Standing_Idle_02`, `Breathing_Idle` |
| `walk` | `Walking_11.fbx` | all (64) | loop | — | — | — | walk-in | `walk`, `errand`, `chest` | `Walking` (here the hero turns his head - a test) |
| `run` | `Jog_Forward.fbx` | all (26) | loop | — | — | — | run (night run) | `run` | `Slow_Run` |
| `injured_walk` | `Injured_Walking.fbx` | all (31) | loop | — | — | — | cleft-handed | `walk` is lower than 50 % | `Injured_Walk` |
| `carry_walk` | `Holding_Walk.fbx` | all (42) | loop | — | — | — | load-step | `serve` is on the move | `Walking_With_Shopping_Bag` |
| `aim` | `Standing_Aim_Idle_01.fbx` | all (114) | cycle | — | — | — | battle-stand | `combat` with long-range weapons | `Standing_Aim_Overdraw` |

### Downtime variations

| id | source | staff | look | mask | contact | anchor | appointment | play | spare |
|---|---|---|---|---|---|---|---|---|---|
| `look_around` | `Look_Around.fbx` | all (135) | single | — | — | — | look back | downtime | `Looking` |
| `search_pockets` | `Searching_Pockets.fbx` | all (151) | single | — | — | — | pocket-stripping | downtime | — |
| `stretch` | `Arm_Stretching.fbx` | 0–190 | single | — | — | — | sipping | downtime | — |
| `yawn` | `Yawn.fbx` | 0–190 | single | — | — | — | yawning (more often at night) | downtime | — |
| `scan_horizon` | `Looking_3.fbx` | all (144) | cycle | — | — | — | gaze out, hand visor | `scan`, `hunt` | `Looking`, `Looking_Right` |

### Conversation and gestures

| id | source | staff | look | mask | contact | anchor | appointment | play | spare |
|---|---|---|---|---|---|---|---|---|---|
| `talk_a` | `Talking.fbx` | all (156) | cycle | top | — | — | one-handed | `talk`, `listen` gestures | `Talking_4` |
| `talk_b` | `Talking_2.fbx` | 0–180 | cycle | top | — | — | conversation | `talk` | `Talking_6`, `Talking_7` |
| `sit_talk` | `Sitting_Talking_2.fbx` | 0–240 | cycle | top | — | — | sitting-in | `talk` and `listen` at the table | — |
| `laugh` | `Laughing.fbx` | 0–180 | single | top | — | — | laughter | speech | `Talking_5` |
| `agree` | `Agreeing_2.fbx` | all (56) | single | top | — | — | nod | listener, gesture of conversation | `Lengthy_Head_Nod` |
| `no` | `Shaking_Head_No.fbx` | all (55) | single | top | — | — | head-shaking | listener, gesture of conversation | `Annoyed_Head_Shake` |
| `shrug` | `Shrugging.fbx` | all (61) | single | top | — | — | shrug | listener, gesture of conversation | `Whatever_Gesture` |
| `point` | `Pointing_Gesture.fbx` | all (60) | single | top | — | — | pointer | `point`, `chest` | `Pointing_Gesture_2` |
| `beckon` | `Beckoning.fbx` | all (79) | single | top | — | — | manite | `beckon` | — |
| `wave` | `Waving_Gesture.fbx` | all (45) | cycle | top | — | — | waving (flag in hand) | `wave` | — |
| `salute` | `Salute.fbx` | all (86) | single | top | — | — | honor | `salute` | `Standing_Greeting` |

### Table, sleep, prayer

| id | source | staff | look | mask | contact | anchor | appointment | play | spare |
|---|---|---|---|---|---|---|---|---|---|
| `sit_idle` | `Sitting_Idle_4.fbx` | all (90) | cycle | — | — | 20–89 | He sits straight, hands on his hips. | `sit`, `listen`, `social`, `recover` without bed | `Sitting_5`, `Sitting_2` |
| `cards` | `Cards.fbx` | 0–220 | cycle | — | — | 20–219 | card-handling | `cards` | `Cards_2` |
| `write` | `Writing.fbx` | all (151) | cycle | top | — | 20–150 | He writes with a pen; sitting - a stand, standing - an overlay. | `write` | — |
| `type` | `Typing.fbx` | 0–240 | cycle | top | — | 20–239 | squirrel | `write` at Yermola | — |
| `drink` | `Drinking.fbx` | 0–96 | single | top | — | — | gulp | `drink`, Potion in Battle | — |
| `sleep` | `Laying_Sleeping.fbx` | all (52) | cycle | — | — | 0–51 | sleeps on his back | `sleep` | — |
| `lay` | `Laying.fbx` | all (96) | cycle | — | — | 0–95 | sleepless | `recover` | — |
| `kneel_pray` | `Praying_4.fbx` | all (59) | cycle | — | — | 8–58 | kneeling, palms folded | `pray` | `Praying_3` |

### Work.

| id | source | staff | look | mask | contact | anchor | appointment | play | spare |
|---|---|---|---|---|---|---|---|---|---|
| `hammer` | `Standing_Melee_Attack_Downward.fbx` | one-stroke cycle, down the leaf | cycle | — | — | — | He hits with a hammer from above. | `hammer`, `chop` (with axe, slowed) | — |
| `sweep` | `Standing_1H_Magic_Attack_02.fbx` | 0–96 | cycle | — | — | — | side stroke (scatters, wipes; support) | `sweep` | — |
| `bartend` | `Bartending.fbx` | all (408) | cycle | — | — | — | pour and serve | `tend_bar` | — |
| `pull` | `Pull_Heavy_Object.fbx` | all (34) | cycle | — | — | — | rope | `pull` | — |
| `dig` | `Digging.fbx` | all (196) | cycle | — | — | — | dig | `dig` | — |
| `harvest` | `Pull_Plant.fbx` | 0–200 | cycle | — | — | — | pull out | `harvest` | `Watering` |
| `pet` | `Petting.fbx` | all (228) | cycle | — | — | — | iron | `pet` | — |
| `inspect` | `Inspecting.fbx` | all (97) | single | top | — | — | hands | `inspect`, `chest`, pause in operation | — |

### Fight.

| id | source | staff | look | mask | contact | anchor | appointment | play | spare |
|---|---|---|---|---|---|---|---|---|---|
| `slash` | `Sword_And_Shield_Attack.fbx` | pruning: contact on 0,24 with | single | — | 0,24 with | — | swing | `attack`, `drill` | `Sword_And_Shield_Attack_4` |
| `slash_alt` | `Sword_And_Shield_Attack_3.fbx` | pruning: contact on 0,24 with | single | — | 0,24 with | — | second-stroke | `attack` | `Standing_Melee_Attack_Horizontal` |
| `strike_down` | `Standing_Melee_Attack_Downward.fbx` | pruning: contact on 0,24 with | single | — | 0,24 with | — | top impact (slip, hammer) | `strike`, no weapon in the other hand | — |
| `punch` | `Punching.fbx` | all (27) | single | — | 0,24 with | — | punch | `attack` without weapons | `Right_Hook` |
| `cast` | `Standing_2H_Magic_Attack_01.fbx` | pruning: contact on 0,24 with | single | — | 0,24 with | — | double-handed | `magic` | `Standing_1H_Magic_Attack_01` |
| `heal` | `Magic_Heal.fbx` | pruning: contact on 0,28 with | single | — | 0,28 with | — | treatment | `assist_heal`, `first_aid` | `Two_Hand_Spell_Casting` |
| `shoot` | `Standing_Draw_Arrow.fbx` | all (32), descent to 0,18 with | single | — | 0,18 with | — | tension | `shoot`, crossbow | `Standing_Aim_Recoil` |
| `guard` | `Standing_Block_Idle_2.fbx` | all (56) | cycle | — | — | — | block-round | `defend` | `Sword_And_Shield_Block` |
| `startle` | `Scared.fbx` | 0–60 | single | — | — | — | I retracted, hands to my head. | `flee`, `cower` | `Reacting` |

### To change item-journal

| id | source | staff | look | mask | contact | anchor | appointment | play | spare |
|---|---|---|---|---|---|---|---|---|---|
| `pickup` | `Pick_Up_Item_2.fbx` | all (37) | single | — | — | — | tilt and lift | find-point | — |
| `show` | `Victory_Idle.fbx` | all (55) | single | top | — | — | lifts up | find-out | `Cheering_2` |

Total 49 clips, the estimate of volume before compression - about 4100 frames in 24 fps (1,3 MB), after discarding fixed keys and compression - 0,4–0, 7 MB.

## Selection 2026-11-30

The tables above retain the original versions. The selected sources and trimmings for rebaking are recorded in [working TSV](../../../../tools/animation_clips.tsv). Reports and contact sheets are in `.bench/animation-bake/review-timeline/` and `.bench/animation-bake/selection-trials/`.

| clip | That the bake and the sheet went through |
|---|---|
| `idle`, `walk`, `run` | `Breathing_Idle` gives a calm rack. `Walking` gives a full cycle with moderate head rotation; two proven `Walking_11` start shifts failed to pass the junction tolerance. `Jog_Forward` remains on the original table. |
| `sit_idle`, `sleep`, `guard` | The initial options remain. The bed and the position must be checked in the scene. |
| `carry_walk`, `talk_b`, `sit_talk`, `point` | `Walking_With_Shopping_Bag`, `Talking_7`, `Talking_6`, `Pointing_Gesture_2`, respectively. `Talking_6` is used sitting. |
| `harvest`, `show` | `Watering` shows the care of plants. `Victory_Idle` has the range from the 18 frame that saves the hand lift to show the find. |
| `punch`, `heal` | In `Punching`, the area from the frame 4, contact 11 (0,233 c). In `Magic_Heal`, the area from the frame 23, contact 31 (0,267 c). |
| `type` | The full cycle of `Typing` 0–494 is closed and the hand movements are kept sitting. |
| `slash`, `slash_alt` | Low swing `Standing_Melee_Attack_360_Low` 4–25, contact on 12. Uphill hit `Standing_Melee_Attack_Backhand` 11–25, contact on 18, after contact 0,53×. |
| `strike_down`, `cast` | Smash from top `Zombie_Attack` 33–45, contact on 41, after contact 0,60×. Hand throw `Standing_1H_Magic_Attack_01` 25–69, contact on 33. The grips of objects in these poses are checked in a live client. |

| `cards` | The full `Cards` closes. The source is taken standing, so the card distribution is used as an overlay of the top of the body to the `sit_idle` sitting position. |
| `shoot` | Full `Standing_Aim_Recoil` with the release of a boom on the frame 5 (0,167 s). After the frame release, the motion is baked at the speed of 0,30 × to maintain recoil in the tolerance of angular velocity. |
| `pet`, `sweep` | `Petting` with 0,85 × speed and return for 10 frames. Full lateral mach `Standing_1H_Magic_Attack_02` (66 frames) with speed 0,55 × and return for 12 frames. |
| `hammer`, `dig`, `pickup` | Top impact 7–51 at speed 0,46×, return for 14 frames. 12–96 shovel movement at speed 0,43x, return for the 16 shots. `Pick_Up_Item_2` site 5–25 0,45 velocity retains tilt, movement of the hand to the ground and rectification; horizontal movement removed. |

Details of the selection and additional sheets are in `.bench/animation-bake/range-recovery/`, `.bench/animation-bake/retiming/` and `.bench/animation-bake/retiming-b/`. Landing, grips of objects, recoil and readability of working movements are checked in a live client.

## What's not included in v1

- Reactions to hit, fall and rise (`Standing_React_*`, `Falling_*_Death`, `Getting_Up`) - a change in `combat-presentation`;
- Dance (`Silly_Dancing`, `Salsa_Dancing_10` and others), fishing, door, lantern - there is nowhere to play;
- Animals are beyond the scope of change.

## Procedure for reduction in excess of budget

1. Half trim `talk_b`, `sit_talk`, `bartend`.
2. Remove `slash_alt` (always `slash`), `type` (Yermolaj writes like the others), `carry_walk` (waiters go the usual step).
3. Remove `stretch`, `yawn` (remains `look_around` and `search_pockets`).

Items are executed one at a time until the resource is included in 1,0 MB; id of the remaining clips are not changed.

## Expanding combat-presentation

The base build contains 49 clips. The `tools/build_animation_library.sh --combat` team adds twelve lines from the [combat TSV](../../../../tools/combat_animation_clips.tsv) and collects a test resource in `.bench/animation-bake-combat/`. All added clips are single.

| id | Source | Footage | Mark on the sheet |
|---|---|---|---|
| `hit_small` | `Standing_React_Small_From_Front.fbx` | 9 - End of story | Beginning of a mild reaction to 9 |
| `hit_large` | `Standing_React_Large_From_Front_2.fbx` | 2 - End of story | start of recoiling on 2 |
| `death_back` | `Falling_Back_Death.fbx` | 29–56 | fall phase with 29, lying on his back towards the end |
| `death_forward` | `Falling_Forward_Death.fbx` | 25–40, speed 0,55 x | from knee support on 25 before falling face down |
| `stunned` | `Stunned.fbx` | 6–53, speed 0,72 x | beginning of loss of balance on 6, the final lying posture |
| `get_up` | `Getting_Up.fbx` | 0–49, speed 0,70 x | start-up from the floor on 0 |
| `victory_idle` | `Victory_Idle.fbx` | 18–54 | raised right hand on the 24 |
| `victory_idle_3` | `Victory_Idle_3.fbx` | 7–45, speed 0,65 x | The beginning of the gesture on 7, hands raised in the middle |
| `cheering_2` | `Cheering_2.fbx` | whole | The hand is raised on the 15. |
| `wiping_sweat` | `Wiping_Sweat.fbx` | 6–66 | hand at forehead on 30 |
| `inspect_loot` | `Inspecting.fbx` | 5–64 | hands with prey in front of the chest on 28 |
| `taunt` | `Standing_Taunt_Chest_Thump.fbx` | 15–42, speed 0,75 x | start of gesture on 15, then a blow to the chest |

The test resource contains a 61 clip and occupies a 684 063 byte. Testing the positions in Godot on six bodies showed the maximum error of the world turn 0,485°. The sheets are in `.bench/animation-bake-combat/extension-final/sheets/`. Transitions to fall, support and hands with objects are checked in a live client.
