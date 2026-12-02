# Three interface edits: NPC signature, goods and fog in dang

## Why
Three comments by Sergey from 2026-11-30:

1. In the talking head frame, the NPC type is written next to the name, and the adventurer class is written in the small print at the bottom, and you need the same type: the NPC type is in the small print at the bottom.
2. The blacksmith and the market items appear with an icon in the corner (`#smith-stock` in the row of HUD icons).This is uncomfortable and unnecessary: the player is looking at the stage and the replica, not in the corner.
3. The dungeon is waist-deep, the scene is one, and you can see the surface in the universe behind the walls, and you need an impenetrable fog, at least in the universe.

Status: Speck. Approved by Sergey as a 2026-11-30 direction; implementation has not started.

## What Changes
- Remark frame: NPC has a name without a type; type has a small string under the name, where the adventurer has a class and a level.
- The offer of a blacksmith or ammunition dealer opens in a separate block next to the event tape. The block has a replica of the seller and a list of goods. The decision to buy is made by the hero.
- Fog: in the dungeons, fog turns on in depth; in the universe, thick, with a surveillance camera light; only darkness remains outside of sight.

## Impact
Expanding. `web-platform` (frame replica and trade offer) and `visual-direction` (dungeon fog) Depends on [gear-constructor](../gear-constructor/proposal.md) for example, the verses of the verse (the verses before the verse) are the same. Touching. `hero_remote/static/index.html`, `play.js`, `play.css`, `godot/surface_atmosphere.gd`, `godot/view.gd`, `godot/place_details.gd`. The server does not change: the goods are already in the picture.`smith_stock` , ammunition.
