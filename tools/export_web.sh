#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
mkdir -p .bench/godot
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
godot --headless --path godot --log-file "$PWD/.bench/godot-profile-export.log" --export-pack "Web Profile" ../.bench/godot/profile.pck
python3 - <<'PY'
from pathlib import Path

output = Path(".bench/godot")
source = (output / "index.html").read_text()
start = "engine.startGame({"
if source.count(start) != 1:
    raise SystemExit("Godot Web bootstrap changed. Check the equipment preview entry point.")
source = source.replace(start, start + """
			mainPack: 'profile.pck',
			args: ['res://equipment_preview.tscn'],
			focusCanvas: false,""")
(output / "profile.html").write_text(source)
PY
gzip -kf .bench/godot/index.wasm
cp "$catalog/appearance_catalog.json" .bench/godot/creator-catalog.json
