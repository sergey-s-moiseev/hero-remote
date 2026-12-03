#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
mkdir -p .bench/godot/profile
catalog=".bench/hero-pair-preview-build"
light_catalog=".bench/hero-pair-light-build"
build_catalog() {
    target=$1
    shift
    for model in male male-slim male-fuller male-hair female female-slim female-fuller female-hair; do
        if [ ! -f "$target/models/$model.glb" ] || [ ! -f "$target/appearance_catalog.json" ] ||
            [ tools/hero_pair_preview/build.py -nt "$target/models/$model.glb" ]; then
            mkdir -p "$target/models"
            blender --background --python-exit-code 3 --python tools/hero_pair_preview/build.py -- "$target/models" "$@"
            break
        fi
    done
}
build_catalog "$catalog"
build_catalog "$light_catalog" --light
mkdir -p godot/hero_catalog
printf '*\n' > godot/hero_catalog/.gitignore
cp -p "$catalog"/models/*.glb godot/hero_catalog/
godot --headless --path godot --log-file "$PWD/.bench/godot-catalog-import.log" --editor --import --quit
godot --headless --path godot --script res://view.gd --check-only
web_project=".bench/godot-web-project"
mkdir -p "$web_project" .bench/godot/gear .bench/godot/packs
rsync -a --delete godot/ "$web_project/"
mkdir -p "$web_project/hero_catalog_light"
cp -p "$light_catalog"/models/*.glb "$web_project/hero_catalog_light/"
godot --headless --path "$web_project" --log-file "$PWD/.bench/godot-web-import.log" --editor --import --quit
chunks=$(python3 tools/prepare_web_packs.py "$web_project")
godot --headless --path "$web_project" --log-file "$PWD/.bench/godot-export.log" --export-release Web "$PWD/.bench/godot/index.html"
for chunk in $chunks; do
    name=${chunk##*/}
    godot --headless --path "$web_project" --log-file "$PWD/.bench/godot-pack-$name.log" \
        --export-pack "$name" "$PWD/.bench/godot/$chunk.pck"
done
profile_project=".bench/godot-profile-project"
mkdir -p "$profile_project"
rsync -a --delete "$web_project/" "$profile_project/"
# Release templates require the startup scene to be stored in project.binary.
sed 's@^run/main_scene=.*@run/main_scene="res://profile_web.tscn"@' godot/project.godot > "$profile_project/project.godot"
godot --headless --path "$profile_project" --log-file "$PWD/.bench/godot-profile-export.log" --export-release "Web Profile" "$PWD/.bench/godot/profile/index.html"
sed 's/"focusCanvas":true/"focusCanvas":false/' .bench/godot/profile/index.html > .bench/godot/profile/index.tmp
mv .bench/godot/profile/index.tmp .bench/godot/profile/index.html
gzip -kf .bench/godot/index.wasm
cmp .bench/godot/index.wasm .bench/godot/profile/index.wasm
rm -f .bench/godot/profile/index.wasm .bench/godot/profile/index.wasm.gz
rm -f .bench/godot/index.pck.gz .bench/godot/profile/index.pck.gz
cp "$catalog/appearance_catalog.json" .bench/godot/creator-catalog.json
