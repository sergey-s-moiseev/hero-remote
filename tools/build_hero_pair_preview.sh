#!/bin/sh
set -eu
cd "$(dirname "$0")/.."

source_dir="$PWD/tools/hero_pair_preview"
project="$PWD/.bench/hero-pair-preview-build"
release="$PWD/.bench/godot/hero-pair"
mkdir -p "$project" "$release"
cp -R "$source_dir/project/." "$project/"
blender --background --python-exit-code 3 --python "$source_dir/build.py" -- "$project/models"
godot --headless --log-file "$project/import.log" --path "$project" --editor --import --quit
godot --headless --log-file "$project/verify.log" --path "$project" --script "$source_dir/verify.gd"
godot --headless --log-file "$project/export.log" --path "$project" --export-release Web "$release/index.html"
