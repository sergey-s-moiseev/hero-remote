#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
mkdir -p .bench/godot
godot --headless --path godot --log-file "$PWD/.bench/godot-export.log" --export-release Web ../.bench/godot/index.html
gzip -kf .bench/godot/index.wasm
