# Landing equipment and fitting room (equipment-fit)

## Why
The entire landing of the equipment is sewn up with constants in GDScript: the scale of the dagger and shields and the accessory point in the `godot/equipment_visuals.gd` , grip in hand, position behind the back and turns of the shield and two-handed weapons in `godot/assets/hero_avatar.gd` snatch points in `godot/assets/meshy_hero.gd` , the size of the figures in `godot/assets/catalog_hero.gd`. Clothing collected in Blender by tables `STYLES` and `FITS` (`tools/hero_pair_preview/`). Any edit - "shield hits the hand", "jacket sits low", "skeleton fell in the palm" - means editing a code or table and reassembly. You need a fitting room in the admin: choose a character, pose and equipment, correct the landing with your eyes and save it so that the game picks up.

## What Changes
- `hero_remote/equipment_fit.json` landing file: edits to the keys "floor/slot/shape", "floor × physique/garment", "floor/hand" and "floor/figure". Empty file - game looks like it's now.
- Godot client applies recordings on top of the current landing: objects - by displacement, rotation and scale relative to the basic transform; clothing - by correction in the binding space before deformation by bones; figure - by the scale of the root of the model and bones.
- The server gives the file to `/api/view`, checks and atomically saves it through `/api/admin/fit`, gives a catalog of items for fitting.
- `/admin/fitting` page: appearance as in the editor, poses from the game, any equipment from the catalog, dragging the target, numerical fields, saving and downloading JSON.

Status: solutions are fixed by Sergey 2026-11-29 - file storage in the repository; the review of the character, grip points and proportions (total size, torso, arms and legs) is corrected; proportions act on all gender characters; clothes also need to be moved.

## Impact
The new capability `equipment-fit`. Touching. `hero_remote/game_server.py` (Two administrative routes, page, field in the `/api/view`), `hero_remote/static/play.js` (file transfer to scene), `godot/view.gd` (mode) `?fitting` ) and assembly of items in `hero_avatar.gd`, `meshy_hero.gd`, `catalog_hero.gd`. Partially closes unclosed tasks 2.8 and 8.6 mVP plan: Metadata mounting points and landing options. Planting adjustments do not depend on the pose and do not change the weight of clothing: local intersections in the joints remain work in Blender.
