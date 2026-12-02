# Surfaces, biomes and flooded cellar - design

## Context
- Raster textures: `paving-grain.png`, `meadow.png`, `water-grain.png`, all 256×256 (`godot/assets/environment/`). Houses are built from color boxes (`_box()` in `godot/town.gd`), Meshy models carry their own materials.
- Earth: `ground.gdshader` mixes the textures of `meadow` and `earth` with uniform colors of road, sand and dirt and texture of transitions.
- Cellar: entrance, walls, tile and steps - four models (`godot/place_details.gd:5-8`), room `cellar_cistern` - the lowest point. The water plane of the surface enters the interior.
- Style: large rounded shapes, matte materials with the effect of hand painting, palette cream-brown-turquoise (`openspec/changes/hero-remote-mvp/visual-guide.md`).

## Goals / Non-Goals
Goals:
- Guild, houses, interiors and land look hand-written, in one palette;
- Biomes differ at first sight and do not tile.
- The cellar is a deliberately flooded place, not a defect.

Non-Goals:
- new building models and village reconstruction (materials only);
- textures with a resolution above 512 and maps of normals (first check whether the relief is readable without them);
- snow, desert and new biomes;
- Replacement of the city's paving stones - it's accepted.

## Decisions

### 1. Surface Package – 18 Texture 512×512
All of them are seamless tiles, WebP, in three atlases of 2048×2048: architecture, earth, dungeon.

| Materials | Where | Source | Task |
|---|---|---|---|
| `plaster_ochre` | house walls, guild wing | ImageGen | warm ochre, lime plaster, broad strokes, light streams |
| `plaster_cream` | wall-wall | ImageGen | cream-plaster, fine cracks |
| `plaster_sage` | wall-wall | ImageGen | gray-green plaster, dampness from below |
| `timber` | beams, frames, fences | ImageGen | chestnut logs with axe marks, matte |
| `shingle_terracotta` | rooftop | ImageGen | terracotta tiles are overlaid, multi-colored |
| `shingle_slate` | guild-roofs | ImageGen | slate shingles, blue-gray |
| `guild_stone` | guild-wall | ImageGen | large sandstone blocks with hewn edges, moss in seams |
| `guild_wood` | guild-room | ImageGen | squirrel |
| `floorboards` | flooring | ImageGen | slacked boards, bitches, scratches |
| `interior_plaster` | interior-wall | ImageGen | whitewash, soot at the ceiling |
| `meadow` | grassland | ImageGen | juicy stylized grass with flowers, brush strokes |
| `forest_floor` | forest | ImageGen | leafy, moss, needles |
| `cobble` | village | eat | The paving stones are accepted, not changing. |
| `dirt` | roads | code | squash |
| `sand` | coast | ImageGen | soft-grained |
| `mud` | humidity | code | slug-pool |
| `quarry_stone` | quarry | code | dust-stone |
| `wet_brick` | cellar-wall | code | darkbrick with wet shine and pickles |
| `cellar_floor` | cellar | code | silt-stone |

All textures and six reworks, in [imagegen-textures.md](references/imagegen-textures.md). Sergey makes the drawings; eight materials marked "code" remain a reserve in case the drawings do not go through the style. First, ten types of reworks are generated (including the arena and three interiors for other changes) - from which Sergey confirms the direction, then the textures in batches. The `tools/build_surface_textures.py` tool leads to the seam (shift by half-tyle with dissolution), to a single set of materials, collects and contrasts.

### 2. How do you overlap?
Architecture is a triplanar mapping in the world's axes, scaled to material: `town.gd` boxes don't have sweeps, Meshy models do different. Meshy models get materials by the name of the material in the file; the performer lists names. Houses are plastered in one of three shades (seed villages), beam and frames, building-type shingles. Earth is `ground.gdshader` cell-type instead of uniform colors; the texture of transitions remains.

In the web scene, three procedural atlases are imported as arrays of 256×256 layers. Each layer has its own mip levels. The fine pattern consists of non-directional noise, the joints of masonry and boards are drawn in a separate layer. The sand and the ground use separate textures.

### 3. The expressiveness of biomes
- Its texture on the biome: meadow, forest, road, coast, quarry and mountains; the city - pavers.
- Large variation: low-frequency noise changes brightness and hue to ±12% so that the tile is not readable.
- The spread of details on the biome (the density of grass, flowers, bushes and stones is already there) and three items from existing assets: the coast - fin and shells, the forest - roots and mushrooms, the quarry - heaps of rubble and traces of carts.

### 4. Flooded cellar
- Walls - `wet_brick`, floor - `cellar_floor`; roughness 0,3, to have a wet shine.
- Drawings: dark stripe on the walls to the height of 0,6 m with divorces - decal sticker around the perimeter.
- Drop: each room has six points (seed room), each drop drop drops with intervals of 2–6 seconds and the ring diverges; the sound of the drop is quiet, local.
- Meadows: 2–4 per room by seed, a plane with a water shader, reflect torches.
- Standing water 6 cm in the two lower rooms (`cellar_cistern` and `cellar_hollows`): a plane with a slow ripple, the hero has a slapping sound.
- The water plane of the surface is hidden in the dungeon scene so as not to cut the interior.

### 5. Acceptance
Before and after, the same points of view in a live client: the facade and the guild hall, three houses, a tavern, a market, a meadow, a forest, a quarry, a coast, three cellar rooms. Texture passes if the game camera material is recognized without a signature and is not woven in the 10×10 square m.

### 6. Budget budget
The package adds no more than 2,5 MB to web-assembly; three atlases in memory; frame time increases by no more than 0,5 ms (triplanar and noise variations). If the budget is exceeded, the first to leave atlases to 1024.

## Risks / Trade-offs
- ImageGen drawings from different parties differ in style: a single preamble, a test based on the sketch 64×64 and editing the palette with the instrument.
- Triplanar is more expensive than usual sweep: only for architecture, the land remains in the sweep.
- A wet cellar can become too dark: torches in rooms are added one at a time.

## Default-accepted (controversial)
- 512×512 and three atlases of 2048; no normal maps.
- Ten textures through ImageGen, eight procedurally.
- Three new biome objects from existing assets, no new models.
- Water is standing only in the lower two rooms of the cellar.
