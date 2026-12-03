# Landing equipment - tasks

## 1. Data and server
- [x] 1.1 `hero_remote/equipment_fit.json` and `hero_remote/equipment_fit.py` module: reading, checking, atomic recording, catalog of fitting items.
- [x] 1.2 `GET` and `PUT /api/admin/fit`, `GET /api/admin/fit/catalog`, `/admin/fitting` page, `fit` field in `/api/view`.
- [x] 1.3 `tests/test_equipment_fit.py`: write and read again, discard identical records, reject an incorrect document, read-only file, completeness of the directory.

## 2. Client: objects and palms
- [x] 2.1 `godot/equipment_fit.gd`: reading `window.heroRemoteFit`, keys, application of the record.
- [x] 2.2 `hero_avatar.gd` and `meshy_hero.gd`: Basic meta transform, rotation when aligning shield and two-handed weapons, grip point, nest orthonormatization, `refit()`.
- [x] 2.3 Headless - check identity with the empty file and shift to exactly offset.

## 3. Client: Clothing
- [x] 3.1 `catalog_hero.gd`: correction of the bind-pose of the skin around the center of the product, key `gender/build/outfit/garment`.
- [x] 3.2 Checks in a live client that the skinned mesh is shifted without reassembly.

## 4. Fitting scene
- [x] 4.1 `godot/hero_fitting.gd`: postures, pointer intentions, palm marker, target selection, key publication; `?fitting` branch in `view.gd`.

## 5. Page
- [x] 5.1 `hero_remote/static/fitting.html`: appearance, postures, equipment, drag, numerical fields, proportions, preservation and download.
- [x] 5.2 Link to fitting room in `admin.html`.

## 6. Figure
- [x] 6.1 Headless is a bone scale inheritance report in the Godot 4.6.
- [x] 6.2 `apply_proportions()`: Root, torso, limbs scale; sliders on the page.

## 7. Play and release
- [x] 7.1 `play.js` transmits `window.heroRemoteFit`; `CLIENT_VERSION` 68; `./tools/export_web.sh`.
- [x] 7.2 README: section about fitting room and landing file.
- [x] 7.3 Live client check: fitting, saving, landing in the game after reboot; full set unittest; lean-review.

## Results of the verification
Headless scripts `.bench/check_equipment_fit.gd` and `.bench/check_fitting_scene.gd` pass without failures: with an empty file, the nest grip and transform objects coincide with the previous formulas; Sword displacement, shield rotation, palm shift, shifting and stretching of clothing around the center, proportions (shoulder lengthening, torso width, lack of inherited scale, sword size on the enlarged figure) and reset are numerically confirmed. In a live client: the shield is pulled on 0,355 m at jerking 70×40 pixels, jacket shifted to 13 cm and visible on models without reassembly, the sliders of the figure change the model, the save recorded the file, the sheet of equipment in the game showed edits after the reboot and the original appearance with an empty file; Recording with outdated audit rejected. On the final assembly additionally: the response of the scene comes before the release of the pointer, the click selects the target without editing, the jerk on the background turns exactly on the pointer. 0,6 radiant 50 pixels. unittest. 392 dough.

Exit Criterion: With an empty file, the appearance is indistinguishable from the previous one; saved shield and jacket editing is visible in the game after the page is reloaded; `openspec validate equipment-fit --strict` and unittest pass.
