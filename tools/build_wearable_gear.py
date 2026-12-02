"""Rebuild all Blender headwear and capes."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

import build_cape_gear
import build_headwear


if __name__ == "__main__":
    build_headwear.main()
    build_cape_gear.main()
