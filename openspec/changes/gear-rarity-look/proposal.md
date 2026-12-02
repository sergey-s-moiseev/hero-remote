# The thing looks like its quality.

## Why
Today, the quality of the thing is only visible in the color of the signature in the interface: on the character "Junk" and "Legendary" of the same family look the same if the rank matches. Sergey wants the equipment to differ visually: gray and white - smaller and fainter, with belted textures; the higher the rarity, the cleaner and clearer the textures; epic - light special effects, the legendary - weak glow and special effects.

Status: Speck. Approved by Sergey as 2026-11-30; no implementation started. Numbers are customizable.

## What Changes
- One table of the view for six qualities: scale, saturation, brightness, wear, glow, effect.
- "Junk" and "Ordinary" are smaller in hand and faded, with scuffs; "Unusual" - as it is now; with "Rare" the textures are cleaner and sharper; "Epic" - light sparks; "Legendary" - faint glow and sparks in orbit.
- One common wear mask and one shader instead of new textures for each quality.
- The rule applies to all characters, to the thing in the hand at the time of finding and to the thing-prize of the arena; in the interface of the cards “Epic” and “Legendary” there is a glow of the frame.

## Impact
Expanding. `visual-direction`. Depends on [gear-constructor](../gear-constructor/proposal.md) (models with common materials and anchors) and [combat-presentation](../combat-presentation/proposal.md) (Atlas of effects, switch "Less movement"). Touching. `godot/equipment_visuals.gd`, `godot/assets/hero_avatar.gd` new `godot/assets/gear/gear_rarity.gdshader`, `godot/assets/gear/wear_mask.png`, `tools/build_gear_assets.py`, `hero_remote/static/play.css`. The server does not change: the quality of the thing is already in the picture.
