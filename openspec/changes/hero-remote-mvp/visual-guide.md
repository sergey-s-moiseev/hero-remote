# Graphic direction of The Wayward

The document links MVP visual solutions with references. [Game screen requirements](specs/visual-direction/spec.md) · [Manufacture of bodies and equipment](specs/character-equipment/spec.md)

## Mainstreaming

A cartoonish, tabletop fantasy-satire-style parody 3D-RPG: characters take their ridiculous feats seriously. Big noses and eyebrows, small stocky figures, massive shoes as stand-alone gear, worn-out household props. The world, NPC and interface all share the same stylistics. Munchkin's inspiration is about tone and caricature, not copying specific characters, drawings or logos.

Hand-painted mattes, large color spots, moderate detail, and simple readable lighting. The close-ups show the texture of the skin and fabric, the shape of the eyelids, the glare of the eyes, and the individual strands. Muddy phototextures, dramatic photorealism, and epic advertising shots go beyond the direction. The light outline, let's say, is the specific shader technique open. In the palette, chestnut leather, brick roofs, muted turquoise, cream interface, and dark-cored HEX fonts and letters are to be checked.

## Current images

### Hero and heroine

Both adult adventurers use the same degree of caricature: a large head, a round nose, expressive eyebrows and a compact silhouette are read in both figures. Individual appearances are given by hairstyle, features and facial expression. [Actual portraits and full-figure prototypes](references/visual/hero-pair/README.md)

In the accepted fitting, "Stroyny", "Mediocre" and "Strong" are compared on the same scale. The hero’s shape differs primarily in the shoulders, arms and torso, the heroine reads the difference in the volume of the chest and the contour of the torso. Choosing a face, hair, and flowers does not change the proportions of the body. [Stand fitting room](https://hero-remote.test/art/hero-pair-preview/index.html)

The back and top views on the early sheets help assess the readability of the silhouette and props. The starter test kit includes a roller and a pan lid. [Early sheet of the hero](references/visual/hero-male-concept.png) · [Early sheet of the heroine](references/visual/hero-female-concept.png)

### Launch City – World Reference and Cameras

![Starting City](references/visual/starter-town-gameplay.png)

The little heroine in the world, the camera at the top at an angle, the crooked architecture and the expressive NPC. The tavern is marked with a mug, the town hall with announcements, the temple with a divine symbol. The well, the shops, the barrels and the trees support the square, but do not interfere with the movement. The sleepy guard, the official with the scroll and the resident with the cabbage are examples of everyday humor, not forever given states of AI. The whole city uses the style of heroes, without mixing with realistic assets.

### The Dungeon - the reference of peace and battle

![Underground](references/visual/dungeon-gameplay.png)

Modular rooms, large stone blocks, open view through cut walls, warm torches, a heroine with a rolling-roll and a shield lid, a ridiculous skeleton-a scavenger and a slug in a pot, a chest with recognizable prey, discernible silhouettes, simple health strips and a short number of damage. Objects do not merge with the body and do not obscure the action. Skeleton and slug are the original design patterns, and the exact characteristics, the names and set of enemies set the content catalog.

### Forest - two concept frames of HUD

![Road to the fork and fight with a boar with an open diary](references/visual/hud-forest-concept.png)

On the left is the direction along the trail, on the right is the health of the opponent in the scene and the raised edge of the diary. From the frames we take a free stage, a paper mini-map and compact combat signatures. In the game version, the target is placed next to the map, the block of characters occupies only the desired width, and instead of checkboxes, the records display time. The status of the hero and the price of the sign are shown according to HUD requirements. [Component](specs/visual-direction/spec.md#requirement-game-scene-and-overhead-hud) · [Diary](specs/narrative-humor/spec.md)

## Camera, environment and animation

- Sloping from above near 45–55 degrees, perspective, without the requirement of exact isometry. The protagonist occupies a small part of the scene, not half the screen.
- The camera follows and allows inspection, and the control of the camera does not become an order to the hero.
- When you move, the camera goes to eye level. Sleep shows closing eyelids and smooth color spots. [Z Inhabitation requirements](specs/hero-possession/spec.md)
- The roofs and walls that cover the hero are hidden or lowered; physical permeability does not change.
- The field and the forest use the same form language: large simplified crowns, grass stains and stones. A separate new reference training area has not yet been created.
- Mixamo animations adapt to the caricature proportions and household weapons in Blender. The pose reflects the real state: confidence, fear, fatigue, joy, defeat. Do not add complex procedural facial expressions as a hidden requirement of MVP.
- Comic is a prop and a movement without bloody realism. Swing and contact must be clear; the impact is short and local.
- The treatment, lightning and the finding should be visible, but not turn the screen into a light show, and their exact effects will have to be created and tested.

## HUD

The scene reaches the edges of the game area. On the top left, the character's compact frame with a painted portrait, a level and a current action. On the top right, there's a circular mini-map with buttons on the edges. The name of the place is given two lines of constant height. Under the map, you can see up to two current errands, ready to take the first one. At the bottom of the screen, there's a tape, a prana, a trust and two signs. The diary opens from the tape, a map from the radar, a hero card from the portrait.

The visual motif is the travel log of the office that gave the hero the pass. The mini-map shows the signs, the destination is indicated next to it. The diary records use straight lines with time and a short summary. The cream paper remains at the map and the detailed notes. The stamp makes sense when the errand is ready for delivery or handed over. The sun and lightning read like simple prints. Health is red, prana is muted turquoise. Each signal has a signature or a distinctive shape.

Text and icons are assembled in the interface. Flat casts, thin lines and rare texture of paper support a matte world. Metal rim highlights the portrait, radar and buttons around the map. On facades, names are placed on wooden tablets with a colored field and brass edging. PT Serif Bold is used in interface headers and on signs. A long inscription is adjusted to the width of the plate.

The Do Good, Do Bad, Send to the Arena and Occupy buttons are in the intervention block. During the induction, the block retains size and both lanes. The action buttons are off, and the induction button shows the exit pictogram. On the bottom right, four pulses surround a slightly larger reddish button with the same pictogram. The clues open over the entire pulse panel. The hero chooses the action. No text voice, manual attack, SD, skills, and direct selection of the MVPs are not included in the old concept.

Principles of layout and navigation are taken from official materials. [WoW Dragonflight – HUD and World Review](https://worldofwarcraft.blizzard.com/en-gb/news/23841481/world-of-warcraft-dragonflight-hud-and-ui-revamp) · [Final Fantasy XIV – HUD, War Signals and Magazine](https://na.finalfantasyxiv.com/game_manual/view/) · [Xenoblade Chronicles 3 - the way](https://www.nintendo.com/au/news-and-articles/10-spoiler-free-tips-for-xenoblade-chronicles-3-beginners/)

## Production restrictions

**All Meshy basic body tasks: no clothes, shoes, hats, weapons, backpacks and accessories.** Neutral bodies are prepared separately; [first front and side references of the base tel](references/visual/base-bodies/README.md) are prepared; coordination of geometry, proportions and postures in Blender is yet to be done. You can not pass the attached clothed sheets for ready-made production references for a single mix.

Blender is used for cleaning, fitting and preparation of replaceable parts. The two basic profiles serve as benchmarks. For each, ten torsos, ten pairs of hands, ten pair of legs, ten heads, ten hairstyles and ten faces are prepared. Variants of the torso and limbs differ in proportions within the boundaries of landing. Heads differ in skull and jaw, faces - nose, eyebrows, eyes and other features. Hairstyles are read by silhouette. Starting clothes, roller coaster and lid are checked at both bases and at the extreme assemblies. [Verification of compatibility](specs/character-equipment/spec.md)

In the series, the face of the `0` and the hairstyle of the `2` retain the approved images. The other faces differ in the shape of the nose, eyelids, eyebrows, mouth or cheeks, and the hairstyles are read in the contour in the front and in three quarters. The skin and hair palette retains the features, texture and fit. [Appearance Catalog](specs/character-equipment/spec.md)

## Priority of decisions and unapproved details

1. Written requirements and current server state.
2. Cartoon references of the city and the dungeon for the world and the camera. The HUD is set by the current specification.
3. Heroes as landmarks of forms and materials.

Early epic promo art, more realistic forest/tavern/dungeon, dark HUD and the midway Unity style are replaced by the current style and Godot.

The names "Red" and "Bestolk," levels, health, gold, damage numbers, the number of visible objects and the 8 slots of the backpack in the picture are demonstration data. Actual capacity is determined by balance, and the UI adapts. Food in the painted backpack does not introduce a starvation system. Pictures do not assert an exact map, collisions, corporate logo, font, HEX codes or all joke lyrics. There is no requirement for literal reproduction of generation errors, poses and mismatches.

## Acceptance

To test the movement, see one continuous passage of both profiles, the hero starts, crosses an open area off the road, bypasses an obstacle, turns and stops at the target, assess the grip of the step to the ground, turn the body and transition to the rack from the game camera.

Compare the real Godot web frames of the city and the dungeon with references for style, scale, readability, palette, composition and humor. Check both bodies, change of clothes, roller-coaster and lid, full set of character-equipment poses, hidden walls, route availability and HUD status. Visual validation complements the performance measurement, but is not replaced by it. These PNGs are generated concepts, not evidence of a ready-made implementation.

### HUD acceptance

| The scene. | What to check on the game assembly |
|---|---|
| Forest and fork | At first glance, you can see where the hero is going, what happened last, and if the sign is available, and when you change the route, the signature of the destination changes, the road remains visible on the ground. |
| Dungeons and combat | You see the target, the health, the warning and the help of the satellites. The replica and the HUD leave the combat and the prey readable. After winning or escaping, the signature disappears. The information that the hero knows is left on the map. |
| City, errands and things | The current goal and readiness for surrender are read: history, group and pet information, full or empty backpack, properties and strength of things, blacksmith range and sound settings are available. |
| Sign and session | Check the cost, lack of prana, waiting for a decision, general break, re-click, pause and return after the communication is broken. The labels at the buttons correspond to the result of the server. Check the restriction of only negative sign. |
| Diary. | In compact form, you can see the entire recordings, check the long replica, the unmatched filter on the first page, the loading error, the old event without time, the fresh entry and the old one being refined while reading. |
| Size and management | Check wide and low desktop, narrow portrait, 2D mode, zoom in, keyboard and touch. Check long names, visible focus, return focus, no horizontal scrolling, and open partition signs. |

## First references of base bodies

The [male and female bodies are v1](references/visual/base-bodies/README.md). These sheets complement four style concepts. They are not proven projections of a single mesh; the compatibility of skeleton, clothing and angles remains a production challenge.

## Starting clothes and equipment - v1

[Five individual sheets and production notes](references/visual/starter-equipment/README.md): shirt, pants, shoes, roller-pin and shield cover. For fabric, two landing options are shown; compatibility is tested on base bodies in Blender. References are not a substitute for fitting and checking animations.
