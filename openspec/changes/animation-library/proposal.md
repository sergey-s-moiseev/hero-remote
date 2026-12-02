# Animation library from Mixamo, Pose Mixer and `activity` (animation-library)

## Why
All the characters are moved by one procedural scheme. `HeroAvatar.animate()` (`godot/assets/hero_avatar.gd:492` ) rotates four prototype body hinges, `MeshyHero.pose()` (`godot/assets/meshy_hero.gd:187` ) transfers them to the skeleton from 15 bone; The pelvis and head are not animated, sleep, maps, prayer and table position are fixed angles.`sit_at_table`, `card_game_pose`, `prayer_pose` into `hero_avatar.gd:412–594`). All NPCs have the same breath.`godot/view.gd:1666` ), three combat actions of the hero - one curved hand (`_action_arms`, `hero_avatar.gd:553`). Transfer sample ([retarget-probe.md](references/retarget-probe.md) ) showed that the Mixamo clips were placed on the skeleton without altering it. You need a “clip → library → mixer” conveyor, a server employment contract, and a “what does → what can be seen” spreadsheet to keep the village alive.

## What Changes
- `tools/bake_animation.py` (Blender): transfers Mixamo clips to the skeleton according to sample formulas, leads "in place," resamples into 24 fps, renders the contact sheet to the clip and refuses on a closed error list. Intermediate JSON lies in `.bench/animation-bake/`, outside git.
- `tools/pack_animation_library.gd` (Godot headless): Collects one `godot/assets/animations/animation_library.res` resource (`AnimationLibrary`) with clip metadata and a budget ≤ 1,0 MB in web-build.
- Clip Set v1 – 49 clips ([clip-set.md](references/clip-set.md)): Stand, walk, talk, gestures, table, sleep, prayer, combat and 16 working movements; where Mixamo does not have a clip – proxy by the decision of Sergey.
- The server adds `activity` to the image, which is what the hero, every NPC, every adventurer and guest of the world is doing. The list is closed (34 values), NPC work movements alternate on the tick. The animation flag comes to `/api/view`.
- Client: Position mixer on `AnimationTree` (stand and gait → variation of downtime on seed character → one overlay → procedural amendments), tables "activity → clip" for the hero, adventurers and 20 NPC, props NPC, landing anchors, beds and prayers, frame measurement stand.
- The `HERO_REMOTE_ANIMATION` flag with a `legacy` value by default retains the same appearance until the new one is accepted in a live client.

Status: Speck. Approved by Sergey as a 2026-11-29 direction; implementation has not started.

## Impact
The new capabiliti `animation-library`, `character-animation`, `character-activity`. Touching. `hero_remote/campaign.py` (`snapshot`, `_npc_snapshot`, `_adventurer`), `hero_remote/shared_world.py` (`public_presence`), `hero_remote/game_server.py` (`view`), `hero_remote/static/play.js` (`start`), `godot/assets/hero_avatar.gd`, `godot/assets/meshy_hero.gd`, `godot/view.gd`, `godot/actor_performance.gd`. It doesn't touch the skeleton, the body models, `godot/hero_fitting.gd`, `godot/equipment_fit.gd` 2D mode and save format. Equipment in hands and alignment of shield and two-handed weapons remain as amendments; sets of movements, combat effects and sound - change `combat-presentation`; NPC props come from the builder of things (in English).`gear-constructor`). Order of execution - first in [README](../README.md).
