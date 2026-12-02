# Surfaces, biomes and flooded cellar

## Why
The guild, houses and most surfaces look poor: there are only three raster textures for the entire environment. 256 pixels - grass, paving stones and water (`godot/assets/environment/`); The walls of buildings, guilds and interiors are flat colors. The land of biomes - flat shades with small grains (`ground.gdshader` colours `track`, `sand`, `mud`). The mini-dunge "Old Cellar" is underwater. Sergei listed it. 2026-11-30 : the textures of the guild, houses and most surfaces are ugly and poor (except paving stones), the texture of biomes are expressionless, and the cellar once under water - make it flooded: streams on the walls and puddles on the floor.

Status: Speck. Approved by Sergey as 2026-11-30; no implementation started. Customizable budgets.

## What Changes
- Handwritten surfaces: 18 512×512 textures without stitches for plaster, logs, roofs, guild stone, panels, floors, grass and forest litter. Tasks for ImageGen for all textures and seven reworks are written in advance ([imagegen-textures.md](references/imagegen-textures.md)); eight simple materials remain procedural reserve.
- Textures are superimposed on houses, guilds, interiors and land; for architecture, a triplanar display to do without editing sweeps.
- Biomes get their textures instead of flat colors, a large variation in brightness versus tileness, and more scattered details; three new items on the coast, in the forest and in the quarry.
- The cellar becomes flooded: wet brick, a strip of streams on the walls, drops at six points in each room, puddles on the floor and standing water in the two lower rooms; the surface of the water no longer cuts the interior.

## Impact
Expanding. `visual-direction`. Related to [weather](../weather/proposal.md) (Wet surfaces use the same materials) and [gear-constructor](../gear-constructor/proposal.md) (The total palette of wood, iron and brass). Touching. `godot/town.gd`, `godot/place_details.gd`, `godot/terrain_view.gd`, `godot/assets/environment/ground.gdshader` new `godot/assets/surfaces/` and `tools/build_surface_textures.py`. The server doesn't change.
