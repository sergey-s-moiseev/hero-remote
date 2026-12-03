"""Generate export presets and runtime manifests for optional Godot Web assets."""

import json
from pathlib import Path
import re
import sys


GEAR_BYTES = 6 * 1024 * 1024
ENCOUNTER_BYTES = 2 * 1024 * 1024
CORE_GEAR = {"arrow", "bolt", "sling_stone"}
LEGACY_AVATARS = ["assets/avatar_meshy.glb", "assets/avatar_meshy_female.glb"]
CORE_ENCOUNTERS = {"cat", "dog", "chicken", "training", "chest"}
TOWN_ROOMS = (
    "tavern", "town_hall", "temple", "house_1", "house_2", "house_3",
    "house_4", "smithy", "hospital", "ferry", "quarry_office",
)


def chunks(project, directory, excluded, limit, label):
    grouped = []
    chunk_size = 0
    for source in sorted((project / directory).glob("*.glb")):
        if source.stem in excluded:
            continue
        imported = re.search(r'^path="res://([^"]+)"', source.with_suffix(".glb.import").read_text(), re.M)
        if imported is None:
            raise ValueError(f"Missing imported scene for {source}")
        size = (project / imported[1]).stat().st_size
        if not grouped or chunk_size + size > limit:
            grouped.append([])
            chunk_size = 0
        grouped[-1].append(source.relative_to(project).as_posix())
        chunk_size += size
    return {f"{label}-{i}": paths for i, paths in enumerate(grouped, start=1)}


def world_packs(project):
    packs = {}
    for room in TOWN_ROOMS:
        packs[f"room-{room.replace('_', '-')}"] = [f"assets/interiors/{room}.glb"]
    packs["room-tavern"] += [
        f"assets/interiors/tavern_{part}.glb" for part in ("pantry", "stairs", "upper")
    ] + [f"assets/tavern/{part}.glb" for part in (
        "bar-counter", "hearth", "long-bar", "round-table", "stool", "tankard", "taproom-module",
    )]
    packs.update(chunks(project, "assets/encounters", CORE_ENCOUNTERS, ENCOUNTER_BYTES, "encounter"))
    for profile in ("male", "female"):
        for build in ("", "-slim", "-fuller"):
            packs[f"hero-{profile}{build}"] = [
                f"hero_catalog/{profile}{build}.glb",
                f"hero_catalog/{profile}-hair.glb",
            ]
    return packs


def exclude(project, paths):
    # The longest source stem owns each embedded texture. For example, sling_stone
    # is a core projectile with a different mesh and paint from the optional sling.
    models = {project / path for path in paths}
    textures = set()
    for folder in {model.parent for model in models}:
        sources = sorted(folder.glob("*.glb"), key=lambda source: -len(source.stem))
        for texture in folder.iterdir():
            if texture.suffix.lower() not in (".png", ".jpg"):
                continue
            owner = next((source for source in sources if texture.stem.startswith(source.stem + "_")), None)
            if owner in models:
                textures.add(texture)
    return sorted(path.relative_to(project).as_posix() for path in models | textures)


def manifest(project, name, packs, key):
    data = {key(path): pack for pack, paths in packs.items() for path in paths}
    (project / f"web-{name}.json").write_text(json.dumps(data, separators=(",", ":")) + "\n")


def prepare(project):
    gear = chunks(project, "assets/gear", CORE_GEAR, GEAR_BYTES, "gear")
    world = world_packs(project)
    manifest(project, "gear", gear, lambda path: Path(path).stem)
    manifest(project, "world", world, lambda path: "res://" + path)
    common = exclude(project, (path for paths in gear.values() for path in paths))
    optional = exclude(project, [*LEGACY_AVATARS, *(path for paths in world.values() for path in paths)])
    config = project / "export_presets.cfg"
    core, profile = config.read_text().split("[preset.1]", maxsplit=1)

    def append_excludes(preset, paths):
        return re.sub(r'^exclude_filter="([^"]*)"$',
                      lambda match: 'exclude_filter="' + ",".join(filter(None, [match[1], *paths])) + '"',
                      preset, flags=re.M)

    presets = append_excludes(core, common + optional + ["assets/tavern/floor-deck.glb"])
    presets += "[preset.1]" + append_excludes(profile, common + ["hero_catalog_light/*"])
    for preset_id, (name, paths) in enumerate((gear | world).items(), start=2):
        for path in paths:
            if not (project / path).is_file():
                raise FileNotFoundError(path)
        files = ", ".join(f'"res://{path}"' for path in paths)
        presets += f'''
[preset.{preset_id}]
name="{name}"
platform="Web"
runnable=false
export_filter="resources"
export_files=PackedStringArray({files})
include_filter=""
exclude_filter=""
export_path=""

[preset.{preset_id}.options]
variant/thread_support=false
'''
        print(f"{'gear' if name in gear else 'packs'}/{name}")
    config.write_text(presets)


if __name__ == "__main__":
    prepare(Path(sys.argv[1]))
