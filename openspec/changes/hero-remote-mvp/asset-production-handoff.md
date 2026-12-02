# New session, Assets of Hero and Peace

## Visual reference

Four illustrations are approved: a portrait and a full-length view for each profile. Compare both profiles side by side, in the same scale and light. Keep compact adult proportions, large heads, rounded shapes, recognizable faces and matte materials with the effect of hand-painting. In the editor, the face and hairstyle of the portrait must correspond to a living model. [Approved images](references/visual/hero-pair/README.md) · [Visual requirements](specs/visual-direction/spec.md)

Full-figure illustrations show the assembled suit. Production base bodies for Meshy are prepared separately on neutral projections. [Bodies and equipment](specs/character-equipment/spec.md) · [Z Original technical references](references/visual/base-bodies/README.md)

## Approved fitting

On the stand are taken three dressed physiques of the hero and three heroines. Checked profile, peace, walking and welcome gesture. In male versions, the head and hands are reduced, the legs are elongated and the collar is adjusted. The palms in the stand and walking are facing the body, the cuffs are located above the elbow fold. The original Meshy sculpts are kept separate from the clothing and work options. [Stand fitting room](https://hero-remote.test/art/hero-pair-preview/index.html) · [Landing criteria](specs/character-equipment/spec.md)

This reception covers the demo kit and its animations. Acceptance of game equipment includes mountings, other actions and recovery from preservation. [Check in motion](specs/character-equipment/spec.md#requirement-checking-landing-in-motion)

## Working arrangements

1. Make inventory according to the state of the repository. For each line, write down the game identifier, type, profile or family, current asset, desired geometry, materials, textures and verification method. Start with [gearbox](../../../hero_remote/equipment.py), [nPC variant](../../../hero_remote/actor_appearance.py), [partition](../../../godot/assets/avatar_parts.gd), [stage-asset](../../../godot/assets/), [editor](../../../hero_remote/static/play.js) and [portraiture](../../../hero_remote/static/art/creator/). Verify environments, interactive objects, and adversaries against visual specifications to explicitly list the families that are included in the series.
2. Prepare one agreed base body for each profile. In Blender, fix scale, neutral posture, facial and hairline landmarks, skeleton, joints, weights and attachment points. Collect two compatible versions of each of the six types per profile. The full purpose of the catalogue is ten torsos, pairs of hands, pair of legs, heads, hairstyles and faces per profile, all in all. 120 parts. [Stages 2.8–2.10 and 8.17](tasks.md)
3. Collect a check kit of shirts, pants, boots, rollers and shield covers. Then walk through the families of equipment, props and objects of the world from inventory. For clothes, check the deformation, for hard objects - scale, pivot and fastenings. Procedural equipment separately keep the geometry of families, levels and finishes. [References of the launch kit](references/visual/starter-equipment/README.md)
4. Record UVs and surface designations on control assets. Harmonize the color and texture of the skin of characters, hair, fabric, leather shoes, wood and metal; check base color, roughness and metallicity; add relief maps where they are read and put into the web budget; record sources, versions and terms of use of assets.
5. Collect ten faces and ten hair options per profile. Leave the face of the `0` and the `2` hairstyle as the original pair, save the pilot's IDs. Connect four skin tones and four hair colors to the materials. The `1` hairstyle uses an open head, without a separate hair mix.
6. After checking faces and hair lines with 3D, collect portraits of the extended catalog. Both profiles are 2960 different combinations. A shaved head uses one portrait for all hair colors with the same face and skin tone. Check the round cropping, editor cards and HUD. The pilot's original catalogue contains 312 options. [Editor's requirements](specs/web-platform/spec.md) · [Preparation of portraits](references/visual/creator-portraits.md)

## Pilot gear, models and textures

The original sample for comparison includes 37 GLB files from the Godot Equipment Catalog. Their total size is about 7,39 MB, of which 3,66 MB is embedded images. This is the source size. Export size and memory consumption are checked separately on the same scene. [Asset Catalog](../../../godot/assets/gear/)

1. **Approve the outline before painting.** Collect a simple shape in Blender in real scale and put it in your hand. For the door-shield, check the asymmetrical edge, handle and latch. For the mace printing, it's a big top. Compare the view on the game camera and in the card. For straight hard objects, start with a hand bag. Meshy to use as a source of a draft of a complex shape, which makes sense to bring manually.
2. **Gather general details.** Reuse handles, belts, rings, fasteners and fasteners. For a new shape, change the large part that gives the silhouette. After fitting, save common UVs and mounting points for compatible variants. Reduce the small linings of one object into a common surface if they use the same material and do not move separately.
3. **Start with small cards.** For the pilot, compare 256 and 512 pixels on one prop in the browser. Wide color spots, worn edges and seams should be read from the camera. For wood, iron and fabric, first check the common texture bands, base color and roughness and metallicity constants. A normal map and a separate mask are justified if noticeable in motion or in the card. If you need several data cards, check the package via glTF channels. [GlTF Materials in Blender](https://docs.blender.org/manual/en/3.3/addons/import_export/scene_gltf2.html)
4. **Check that the resource is shared after import.** Collect two variants of one subject. Compare Godot’s shared resource to an option where the same texture is packaged in each GLB. For 3D, compare texture and mipmaps compression available in target browsers by quality, build size, and memory. In one scene with the squad, record the number of surfaces or drawing calls and the time of the frame. [Importing textures of Godot 4.6](https://docs.godotengine.org/en/4.6/tutorials/assets_pipeline/importing_images.html), [3D performance in Godot](https://docs.godotengine.org/en/4.6/tutorials/performance/optimizing_3d_performance.html)

The first comparison is done on the shield, the weapons and the clothes, for each person to save the footage from the game distance and close-up, then choose the easiest option, which remains a recognizable outline, material and landing.

The brief on the model starts with the slot and the existing mount. Next comes the visible silhouette, one characteristic detail, two or three materials and a control angle. Example for "Escape Exit": a one-handed shield from the fragment of a narrow warehouse door, an uneven top, a large handle and a pinch in the front, a grip belt in the back, a chestnut tree, dark metal. The handle and belt are checked in the defense position. The concept is for the shape. Letters, stamps and small scratches are added after fitting, if they are seen in the card.

## Control check

- Compare full height, front face and three-quarters, brushes, hairline and silhouette on the gaming camera, check both profiles with the same lighting.
- Check the compatibility of neighboring parts, extreme assemblies, helmet and hair, body masks, foot support and grip of objects in Blender and Godot web.
- Check materials and UVs for seams, intersections and empty areas, match build size, load time and rendering multiple characters together.
- Verify portraits against selected appearances in the editor, in-game and after saving recovery, and save valid identifiers and current pilot assets as the starting point of the check.

The fitting room contains faces, hairstyles and palettes of both profiles. Checked out. 2960 unique combinations. The new directory is also connected to the standard screen of creating a hero at the start of the game. Selected identifiers are stored in the world and used for the game model. The round portrait, face and hair cards, HUD and hero card use the painted portraits of ImageGen. The assembly covers 2960 combinations. [Leafs and palettes](references/visual/catalog-portraits/README.md)

## Production of the tavern's encirclement

The first batch for Meshy includes an open communal room module, a rack, a round table, a stool and a mug, large shapes with rounded edges, a palette that combines honey-ochre plaster, chestnut wood, dark iron and muted turquoise, and textures that convey the material in broad strokes visible from the game camera.

GLBs are prepared separately for each object and contain textures of materials. When fitting in Godot, scale is checked relative to the hero, passages from door to staircase, the route of the Worlds with a tray and the position of furniture relative to the landing points.

The Meshy.ai model includes the outer walls, the roof and the chimney. In Godot, the entrance is oriented to the square, above it is maintained a sign, the stairs and the upper room furnishings are included in the following lots.
