# Tasks for ImageGen: surface textures and types of alterations

Serge generates (the agent has no access to the image generator) Each task is a ready-made text for insertion, put the results in `.bench/surfaces-imagegen/raw/<name>.png`; then the tool stitches the seams, brings the palette and collects atlases.

## 1. Common preamble for all textures

Added to the beginning of each task:

~~~text
Seamless tileable hand-painted stylized game texture for a chunky cartoon parody 3D RPG,
matte surface, broad visible brush strokes, soft flat lighting with no directional shadows
and no baked highlights, even detail across the whole image, perfectly repeating on all
four edges, top-down flat view, square, no objects, no text, no watermark, no photo noise,
no perspective, no vignette, no large gradient. Muted warm palette: cream, honey ochre,
chestnut brown, dark iron, muted turquoise.
~~~

The general ending (what to avoid):

~~~text
Avoid photorealism, avoid small noisy detail, avoid a single centered feature, avoid
strong contrast. The texture must look good when tiled 4x4.
~~~

## 2. Eighteen Textures

| Materials | Mission (after the preamble) |
|---|---|
| `plaster_ochre` | Lime plaster wall in warm honey ochre, broad uneven strokes, a few soft stains and faint drips, slightly lighter at the top. |
| `plaster_cream` | Lime plaster wall in cream, gentle strokes, thin hairline cracks scattered sparsely. |
| `plaster_sage` | Lime plaster wall in pale sage grey, soft uneven patches, faint damp darkening toward the lower part. |
| `timber` | Chestnut wood beams seen from the side, long grain strokes, a few adze marks and knots, matte, honey brown. |
| `shingle_terracotta` | Overlapping rounded clay roof shingles in terracotta, each shingle slightly different in tone, hand-painted edges, a few mossy ones. |
| `shingle_slate` | Overlapping flat slate roof shingles in blue-grey, varied tones, painted chipped edges. |
| `guild_stone` | Large sandstone blocks of an adventurer guild wall, chiselled edges, deep mortar joints, a little moss in the joints, warm sand tone. |
| `guild_wood` | Dark oak interior wood panelling, vertical planks with a thin carved line between panels, subtle grain, matte. |
| `floorboards` | Worn wooden floorboards seen from above, long planks, knots, scratches, a few darker boards, chestnut brown. |
| `interior_plaster` | Whitewashed interior wall, soft brush texture, faint smoke darkening near the top edge, tiny cracks. |
| `meadow` | Lush stylized meadow grass seen from above, broad brush strokes of several greens, small white and yellow flowers scattered evenly. |
| `forest_floor` | Forest floor seen from above, fallen leaves in ochre and rust, patches of moss, pine needles, a few tiny mushrooms. |
| `cobble` | Cobblestone pavement seen from above, rounded worn stones of varied warm grey tones, sand in the joints. |
| `dirt` | Packed earth road seen from above, warm brown, small pebbles, faint cart ruts running in one direction. |
| `sand` | Pale sea sand seen from above, fine ripple marks, a few small shells and bits of seaweed. |
| `mud` | Wet dark mud seen from above, glossy puddle highlights, footprints and deep boot prints. |
| `quarry_stone` | Crushed light stone of a quarry seen from above, angular pale rubble, dust, a few larger blocks. |
| `wet_brick` | Dark brick wall of a flooded cellar, wet sheen, white salt stains, water streaks running down, moss between bricks. |
| `cellar_floor` | Worn stone slab floor of a cellar seen from above, uneven slabs, dark silt in the joints, puddle marks. |

Format: square 1024×1024, then the tool leads to 512×512. If the generator does not make seamless edges - it is not scary: stitching takes over the tool; the main thing - a smooth detail throughout the picture.

The wet-brick pilot from 2026-12-01 is made with built-in ImageGen and prepared for play in [cellar-wet-brick.webp](../../../../godot/assets/environment/cellar-wet-brick.webp). The game uses the texture of WebP 512×512.

~~~text
Use case: stylized-concept. Asset type: seamless albedo tile for a flooded cellar wall in a chunky, stylized cartoon medieval RPG. Square orthographic flat elevation, tileable on all four edges. Dark warm slate and umber bricks in four regular staggered courses, worn rounded hand-painted contours, deep near-black gray-brown recessed mortar, sparse muted olive moss in joints, restrained pale gray salt residue and short vertical water streaks. Broad painterly brushwork, clean materials at 256px, no highlights or lighting baked into texture. Consistent detail and brightness, no centered design, no perspective, no prop, no figures, no text, no vignette. Designed to repeat in a 4x4 grid. Even flat light, make the stones read from a game camera.
~~~

### Game textures of biomes v84

Built-in ImageGen. WebP 512×512 materials are in `godot/assets/environment/painted-*.webp`. In the game, they mix with the ground of the roads and save the transitions to the forest, rashes and shore.

~~~text
Use case: stylized-concept. Seamless square albedo tile for an isometric cartoon medieval RPG terrain material. Flat overhead orthographic 2D painted top view, even flat neutral light, bold broad brushwork, deliberate hand-painted texture and clean silhouettes that read when viewed from several meters. Perfectly repeat all four edges. No perspective, text, objects above ground, cast shadows, highlights, gradients or vignette.
~~~

- Weathered alpine meadow with broad irregular moss-green and olive grasses, a few tiny clusters of cream daisies and yellow buttercups, earth peeking between blades. The whole image is uniformly detailed, with small flowers and grass blades scattered naturally. Saturated natural greens and olive undertones. No dirt paths or flower meadow focal point.
- Forest. Rust and bronze oak leaves, short pine needles and olive moss over cool dark loam. Broad recognizable clusters of autumn leaf litter, warm sienna contrasted with dried yellow leaves, occasional twigs, no green grass blades, no mushrooms or tree trunks. Fairly high color separation among leaves and soil.
- Light angular blocks of broken sandstone and chalk lay embedded within dusty grey-beige ground. Different sizes of broad pale angular facets make rubble immediately identifiable from an isometric camera. Some warm ochre sediment between stones, medium-contrast outlines, no wall, no stacked pile, no perspective.
- Coast. Pale warm buff sea sand with broad, shallow irregular stylized ripple contours washed by tides, scattered tiny chalk shell flecks, fine sienna flecks and a few restrained rust specks. No water, rocks, lines of foam, footprints, vignette or horizon.

## 3. Types of alteration - ten pictures "as it should become"

These are not textures, but the benchmarks of the result: we check them after on the stand, and the style is like the approved illustrations of the guild and tavern (`openspec/changes/hero-remote-mvp/references/visual/`). Put them in `openspec/changes/surfaces-and-biomes/references/visual/`.

General preamble for species:

~~~text
Stylized hand-painted concept art for a chunky cartoon parody 3D RPG village, matte
materials, broad shapes, warm cream, ochre and chestnut palette with muted turquoise
accents, soft late-afternoon light, elevated three-quarter view like a game camera,
no characters in the foreground, no text.
~~~

| species | Mission (after the preamble) |
|---|---|
| `preview_guild` | The adventurer guild: a large building of warm sandstone blocks with a slate roof and a heavy oak door with a turquoise banner; inside glimpse of dark wood panelling. |
| `preview_street` | A village street with three small houses of ochre, cream and sage plaster with chestnut timber frames and terracotta shingle roofs, cobblestone road, a well on the square. |
| `preview_tavern` | The tavern interior: worn floorboards, whitewashed walls with smoke darkening, heavy oak tables, a honey-coloured bar counter. |
| `preview_meadow_forest` | The edge of a meadow and a forest: lush painted grass with flowers turning into leaf litter and moss, rounded trees, a dirt road with cart ruts. |
| `preview_coast_quarry` | The coast and the quarry side by side: pale rippled sand with driftwood, and a slope of angular pale crushed stone with dust. |
| `preview_cellar` | A flooded cellar room: dark wet brick walls with white salt stains and water streaks, worn stone slabs with puddles reflecting a torch, ankle-deep water on the floor, drips from the ceiling. |
| `preview_arena` | The village arena "Rush Circle" north of the guild beyond the road towards grey mountains: a round sand ring with a low wooden rail fence, four tall banner poles with turquoise and ochre guild flags, two wooden benches, a judge's table with a brass bell, a gate with a small sign. |
| `preview_tavern_hall` | The tavern hall of 12 by 8 meters: a long oak bar counter with six stools along the left wall, six round tables with four stools each across the floor, a stone hearth, a doorway into a small kitchen, an open staircase of two flights with a landing going up. |
| `preview_tavern_upstairs` | The floor upstairs of the tavern under a low roof: a corridor with a railing over the stairs, a small private room with one bed, a shared room with three beds, a tiny storage room; doors shown as open arches. |
| `preview_cottage` | A village cottage interior of 7 by 6 meters: a common room with a table, benches, a small hearth and a shelf, and a separate bedroom behind a plastered partition wall with an open doorway, one bed and a chest. |

Format: 1536×1024 or close, album.

## 4. Order.

1. First, ten types: Sergey confirms the direction before spending generation on textures.
2. Then the textures are in batches of six; after each batch, the tool checks the sketch of 64×64 - the material must be recognized.
3. Unleashed style – Regenerate with the same task, adding `match the approved concept art style` at the end.
