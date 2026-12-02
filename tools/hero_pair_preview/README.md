# The Wayward fitting

The assembly uses the original [Meshy](../../openspec/changes/hero-remote-mvp/references/visual/hero-pair/meshy/) grids and anchors the approved hero-hero proportions. Blender fits the starting suit to each physique, assigns materials and exports the skeleton with rest, walking and gesture. Godot shows the options side by side, in the same light and scale.

For each profile, the assembly exports nine facial morphs over the `0` reference face and nine interchangeable hair mixes. The `1` hairstyle opens the head, the `2` hairstyle is set by the reference. Four skin tones and four hair colors are applied to materials in Godot. The inspection traverses the 1480 unique combinations per profile and checks three physiques and three animations.

To build, you need Blender and web templates from the same version of Godot as the main project.

```sh
./tools/build_hero_pair_preview.sh
```

The web package appears in `.bench/godot/hero-pair/`. The fitting room uses a separate `/art/hero-pair-preview/index.html` address on the stand.

The staff editor connects the 3D catalog after exporting the main scene by the `./tools/export_web.sh` team. Option cards are rendered from the same build:

```sh
godot --path .bench/hero-pair-preview-build --resolution 1024x512 \
  --script "$PWD/tools/hero_pair_preview/render_creator_cards.gd" -- \
  "$PWD/hero_remote/static/art/creator/catalog"
```
