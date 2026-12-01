#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
mkdir -p .bench/godot/profile
catalog=".bench/hero-pair-preview-build"
for model in male male-slim male-fuller male-hair female female-slim female-fuller female-hair; do
    if [ ! -f "$catalog/models/$model.glb" ] || [ ! -f "$catalog/appearance_catalog.json" ] ||
        [ tools/hero_pair_preview/build.py -nt "$catalog/models/$model.glb" ]; then
        mkdir -p "$catalog/models"
        blender --background --python-exit-code 3 --python tools/hero_pair_preview/build.py -- "$catalog/models"
        break
    fi
done
mkdir -p godot/hero_catalog
printf '*\n' > godot/hero_catalog/.gitignore
cp -p "$catalog"/models/*.glb godot/hero_catalog/
godot --headless --path godot --log-file "$PWD/.bench/godot-catalog-import.log" --editor --import --quit
godot --headless --path godot --script res://view.gd --check-only
godot --headless --path godot --log-file "$PWD/.bench/godot-export.log" --export-release Web ../.bench/godot/index.html
profile_project=".bench/godot-profile-project"
mkdir -p "$profile_project"
rsync -a --delete godot/ "$profile_project/"
# Release templates require the startup scene to be stored in project.binary.
sed 's@^run/main_scene=.*@run/main_scene="res://profile_web.tscn"@' godot/project.godot > "$profile_project/project.godot"
godot --headless --path "$profile_project" --log-file "$PWD/.bench/godot-profile-export.log" --export-release "Web Profile" "$PWD/.bench/godot/profile/index.html"
sed 's/"focusCanvas":true/"focusCanvas":false/' .bench/godot/profile/index.html > .bench/godot/profile/index.tmp
mv .bench/godot/profile/index.tmp .bench/godot/profile/index.html
gzip -kf .bench/godot/index.wasm
gzip -kf .bench/godot/profile/index.wasm
cp "$catalog/appearance_catalog.json" .bench/godot/creator-catalog.json
