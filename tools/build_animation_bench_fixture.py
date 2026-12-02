#!/usr/bin/env python3
"""Freeze the square and 25 real character looks for both animation presets."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from hero_remote.campaign import Campaign, MARKET_NPCS


def look(row):
    return {key: row[key] for key in ("gender", "appearance", "equipment", "equipment_details")}


def main():
    state = Campaign(42).snapshot()
    actors = [{"id": "hero", "role": "hero", **look({**state, "gender": "male"})}]
    actors.extend({"id": row["id"], "role": "party", **look(row)} for row in state["guild_adventurers"][:4])
    actors.extend({"id": row["id"], "role": "npc", **look(row["look"])}
                  for row in state["npcs"] if row["id"] not in MARKET_NPCS)
    assert len(actors) == 25
    fixture = {
        "known_map": state["known_map"],
        "weather": state["weather"],
        "actors": actors,
    }
    output = ROOT / "godot/assets/animation_bench.json"
    output.write_text(json.dumps(fixture, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
