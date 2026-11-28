"""Verify that exported encounter weapons retain the right hand grip."""
import json
from pathlib import Path
from struct import unpack_from
import unittest

ASSETS = Path(__file__).resolve().parents[1] / "godot" / "assets" / "encounters"


class EncounterEquipmentTest(unittest.TestCase):
    def test_swords_and_hammers_mount_across_the_hand(self):
        for grip_name, actors in (
            ("SwordGrip", ("dungeon", "bastion_captain", "fortress_castellan")),
            ("HammerGrip", ("boss", "forge_sentinel", "dwarf_guard", "overseer")),
            ("StaffGrip", ("warden", "furnace_keeper")),
        ):
            for actor in actors:
                with self.subTest(actor=actor):
                    asset = (ASSETS / f"{actor}.glb").read_bytes()
                    length, = unpack_from("<I", asset, 12)
                    nodes = json.loads(asset[20:20 + length])["nodes"]
                    arm = next(node for node in nodes if node["name"] == "ArmR")
                    grip = next(nodes[index] for index in arm["children"] if nodes[index]["name"] == grip_name)
                    position = grip["translation"]
                    self.assertAlmostEqual(position[0], -.057, delta=.02)
                    self.assertAlmostEqual(position[1], -.345, delta=.02)
                    self.assertTrue(any("mesh" in nodes[index] for index in grip["children"]))
                    x, _, z, _ = grip["rotation"]
                    along_arm = abs(1 - 2 * (x*x + z*z))
                    self.assertLess(along_arm, .95 if grip_name == "StaffGrip" else .35)
