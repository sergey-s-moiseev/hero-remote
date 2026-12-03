# The thing looks like its quality - the task

## 1. Materials
- [ ] 1.1 `tools/build_gear_assets.py`: wear mask `wear_mask.png` 128×128 (scraps, scratches, spots), ≤ 16 KB.
- [ ] 1.2 `godot/assets/gear/gear_rarity.gdshader`: total texture of the material → saturation, brightness, wear on the mask, shifting of the mips, glowing with the color of quality.
- [ ] 1.3 `godot/equipment_visuals.gd`: table `RARITY_LOOK` and application on the quality of things; scale for hand and accessories, without scale for clothing; Assembly before landing (design.md, solutions 1, 2, 5).

## 2. Effects.
- [ ] 2.1 "Epic": spark from the atlas of effects at anchor anchor mounting times in 2–4 c; Legendary: halo-quadron and three sparks in orbit; glow of material (solution 3). After changing the combat-presentation.
- [ ] 2.2 Respect for the Less Motion Switch: static halo only.

## 3. Application
- [ ] 3.1 All media: hero, adventurers, NPC, enemies; thing in hand at the time of finding; thing-prize of the arena (solution 4).
- [ ] 3.2 `play.css`: glow of the frame of the cards "Epic" and "Legendary", the flicker of "Legendary" with the account "Less movement"; 2D mode - the same styles.

## 4. Acceptance
- [ ] 4.1 On the stand next to the hero, five things of one silhouette of qualities from "Ordinary" to "Legendary" and one "Junk": the difference is read from the game camera day and night; grip and landing did not go; the thing at the time of finding and the prize of the arena look the same; interface frames are shown; "Less Motion" in both positions. Attach footage.
- [ ] 4.2 Frame Measurement: A squad of six characters in Legendary is no more than +0,5 ms to the former look.
- [ ] 4.3 `openspec validate gear-rarity-look --strict`, full unittest, lean-review by diff.

Exit criteria: Strict check passes; unittest passes; 4.1 frames and 4.2 measurement are attached.
