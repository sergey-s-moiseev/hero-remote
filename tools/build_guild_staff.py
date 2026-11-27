"""blender --background --python-exit-code 2 --python tools/build_guild_staff.py"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_world_characters import civil

civil("guild_registrar", "male", "plum", "linen", "caramel", "silver_hair", 1.02)
civil("guild_instructor", "female", "sage", "copper", "skin", "ginger", 1.09)
civil("guild_ranker", "male", "ink", "ink_trim", "skin", "silver_hair", 1.11)
