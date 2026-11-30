#!/bin/sh
set -eu
cd "$(dirname "$0")/.."

catalog=".bench/hero-pair-preview-build/models"
catalog_import="godot/hero_catalog"
output=".bench/animation-bake"
clip_set="tools/animation_clips.tsv"
if [ "${1:-}" = --combat ]; then
    shift
    output=".bench/animation-bake-combat"
    mkdir -p "$output"
    {
        cat "$clip_set"
        tail -n +2 tools/combat_animation_clips.tsv
    } > "$output/clip_set.tsv"
    clip_set="$output/clip_set.tsv"
fi
mkdir -p "$catalog_import"
printf '*\n' > "$catalog_import/.gitignore"
for profile in male female male-slim male-fuller female-slim female-fuller; do
    if [ -f "$catalog_import/$profile.glb" ]; then
        continue
    fi
    if [ ! -f "$catalog/$profile.glb" ]; then
        mkdir -p "$catalog"
        blender --background --python-exit-code 2 --python tools/hero_pair_preview/build.py -- "$catalog"
    fi
    cp -p "$catalog/$profile.glb" "$catalog_import/$profile.glb"
done

blender --background --python-exit-code 2 --python tools/bake_animation.py -- \
    --body "$catalog_import/male.glb" --clips .bench/mixamo-library/clips \
    --clip-set "$clip_set" --out "$output" "$@"
godot --headless --path godot --log-file "$PWD/.bench/godot-animation-import.log" --editor --import --quit
# Keep the candidate in .bench until the selected clips have passed review.
godot --headless --path godot --script ../tools/pack_animation_library.gd -- \
    --in "$PWD/$output" --out "$PWD/$output/animation_library.res"
godot --headless --path godot --script ../tools/check_animation_library.gd -- \
    --in "$PWD/$output" --library "$PWD/$output/animation_library.res"
