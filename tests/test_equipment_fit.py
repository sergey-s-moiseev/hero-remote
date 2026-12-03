import asyncio
import base64
import json
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from hero_remote import equipment_fit
from hero_remote.equipment import FAMILIES_BY_SLOT, RECIPE_CATALOG, RECIPE_PAIRS
from hero_remote.game_server import create_app
from test_server import asgi_request

SHIELD = {"offset": [0.02, 0, 0], "rotate": [0, 0, 0], "scale": [1, 1, 1]}
FIXED = {"rolling_pin", "fine_rolling_pin", "ironbound_rolling_pin", "pot_lid",
         "starter_outfit", "fine_outfit", "guard_outfit"}


def document(entries):
    return {"version": 1, "entries": entries}


class EquipmentFitTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "equipment_fit.json"
        environment = patch.dict(os.environ, {"HERO_REMOTE_FIT_FILE": str(self.path)})
        environment.start()
        self.addCleanup(environment.stop)

    def test_missing_file_means_no_corrections(self):
        self.assertEqual(equipment_fit.load(), equipment_fit.empty())
        self.assertEqual(equipment_fit.revision(), "")
        self.assertTrue(equipment_fit.writable())

    def test_save_drops_unchanged_targets_and_reload_matches(self):
        saved = equipment_fit.save(document({
            "female/off_hand/kite_shield": SHIELD,
            "male/hand.R": {"offset": [0.00001, 0, 0]},
            "female/body": {"size": 1, "torso": [1, 1], "upper_arm": [1, 1], "forearm": [1, 1],
                            "thigh": [1, 1], "shin": [1, 1]},
            "male/2/outfit/guard": {"scale": [1.04, 1.04, 1.04]},
            "female/main_hand/rolling_pin/ironbound_rolling_pin": {"rotate": [0, 15, 0]},
        }), "")
        self.assertEqual(set(saved["entries"]), {"female/off_hand/kite_shield", "male/2/outfit/guard",
                                                 "female/main_hand/rolling_pin/ironbound_rolling_pin"})
        self.assertEqual(saved["entries"]["female/off_hand/kite_shield"], SHIELD)
        self.assertEqual(equipment_fit.load(), saved)
        self.assertEqual(json.loads(self.path.read_text(encoding="utf-8")), saved)
        self.assertTrue(equipment_fit.revision())

    def test_malformed_documents_are_rejected_and_keep_the_saved_file(self):
        equipment_fit.save(document({"female/off_hand/kite_shield": SHIELD}), "")
        before = self.path.read_bytes()
        for entries in (
                {"female/off_hand/kite_shield/extra/part": SHIELD},
                {"male/main_hand/sword/stowed": SHIELD},
                {"male/hand.R": {"scale": [1, 1, 1]}},
                {"female/body": {"neck": [1, 1]}},
                {"female/off_hand/kite_shield": {"offset": [0, 2, 0]}},
                {"female/off_hand/kite_shield": {"offset": "0"}},
                {"female/3/outfit/guard": SHIELD},
        ):
            with self.subTest(entries=entries), self.assertRaises(ValueError):
                equipment_fit.save(document(entries), "")
        with self.assertRaises(ValueError):
            equipment_fit.save({"version": 2, "entries": {}}, "")
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(list(self.path.parent.iterdir()), [self.path])

    def test_stale_or_read_only_file_is_reported_instead_of_overwritten(self):
        equipment_fit.save(document({"female/hand.R": {"offset": [0.01, 0, 0]}}), "")
        revision = equipment_fit.revision()
        equipment_fit.save(document({"female/hand.L": {"offset": [0.01, 0, 0]}}), revision)
        with self.assertRaises(equipment_fit.FitStale):
            equipment_fit.save(document({}), revision)
        self.assertIn("female/hand.L", equipment_fit.load()["entries"])
        os.chmod(self.path.parent, 0o500)
        self.addCleanup(os.chmod, self.path.parent, 0o700)
        if os.geteuid() == 0:
            self.skipTest("root writes anywhere")
        self.assertFalse(equipment_fit.writable())
        with self.assertRaises(equipment_fit.FitReadOnly):
            equipment_fit.save(document({}), equipment_fit.revision())

    def test_catalog_covers_every_family_starter_gear_and_props(self):
        catalog = equipment_fit.catalog()
        self.assertEqual(set(catalog), set(FAMILIES_BY_SLOT) | {"head", "back"})
        without_visual = set()
        for slot, families in FAMILIES_BY_SLOT.items():
            listed = {family["id"]: family for family in catalog[slot]}
            self.assertTrue(set(families) <= set(listed), slot)
            for family_id in families:
                family = listed[family_id]
                self.assertEqual([item["level"] for item in family["items"]], [1, 2, 3, 4, 5])
                self.assertEqual({item["visual"]["shape"] for item in family["items"]}, {family["shape"]})
            without_visual.update(item["id"] for family in catalog[slot] for item in family["items"]
                                  if item["visual"] is None)
        self.assertEqual(without_visual, FIXED)
        lantern = next(family for family in catalog["off_hand"] if family["id"] == "npc_lantern")
        self.assertEqual(lantern["items"][0]["visual"]["shape"], "lantern")

    def test_recipe_catalog_groups_pairs_by_base_and_covers_five_ranks(self):
        ranks_by_pair = {}
        for slot, groups in equipment_fit.catalog().items():
            for group in groups:
                if not group.get("recipes"):
                    continue
                for item in group["items"]:
                    recipe = RECIPE_CATALOG[item["id"]]
                    pair = f"{recipe.base}.{recipe.conversion}"
                    origin = "guild" if recipe.set_id else "smith"
                    self.assertEqual((recipe.slot, recipe.base, recipe.origin), (slot, group["shape"], origin))
                    self.assertEqual((item["name"], item["level"]), (recipe.name, recipe.level))
                    self.assertEqual(item["visual"], recipe.visual())
                    ranks_by_pair.setdefault(pair, []).append(recipe.level)
        self.assertEqual(ranks_by_pair, {pair: [5] if row.get("set") else [1, 2, 3, 4, 5]
                                        for pair, row in RECIPE_PAIRS.items()})

    def test_recipe_and_base_corrections_round_trip_alongside_previous_keys(self):
        entries = {
            "male/off_hand/door": SHIELD,
            "male/off_hand/door/door_guard": SHIELD,
            "female/off_hand/door/stowed": SHIELD,
            "female/off_hand/door/door_guard/stowed": SHIELD,
            "female/off_hand/kite_shield": SHIELD,
            "male/2/outfit/apron_padded": SHIELD,
        }
        self.assertEqual(equipment_fit.save(document(entries), ""), document(entries))
        self.assertEqual(equipment_fit.load(), document(entries))


class FitEndpointTests(unittest.TestCase):
    def setUp(self):
        with patch.dict(os.environ, {"HERO_REMOTE_ADMIN_PASSWORD": "secret"}):
            self.app = create_app()
        self.app.state.speech = None
        self.credentials = ("authorization", "Basic " + base64.b64encode(b"admin:secret").decode())
        self.endpoint = next(route.endpoint for route in self.app.routes if route.path == "/api/view")

    def call(self, method, path, body=None, auth=True):
        headers = [self.credentials] if auth else []
        return asgi_request(self.app, method, path, body=body, headers=headers)

    def view(self):
        return asyncio.run(self.endpoint(SimpleNamespace(app=self.app)))

    def test_fit_endpoints_require_admin_and_guard_the_file(self):
        with tempfile.TemporaryDirectory() as directory, \
                patch.dict(os.environ, {"HERO_REMOTE_FIT_FILE": directory + "/fit.json"}):
            grip = document({"female/hand.R": {"offset": [0.01, 0, 0]}})
            self.assertEqual(self.call("PUT", "/api/admin/fit", {"revision": "", "fit": grip}, auth=False)[0], 401)
            self.assertEqual(self.call("GET", "/api/admin/fit", auth=False)[0], 401)
            self.assertEqual(self.call("PUT", "/api/admin/fit", {"revision": "", "fit": document({"nope": SHIELD})})[0], 422)
            status, _, body = self.call("PUT", "/api/admin/fit", {"revision": "", "fit": grip})
            self.assertEqual(status, 200)
            self.assertEqual(json.loads(body)["fit"]["entries"]["female/hand.R"]["offset"], [0.01, 0, 0])
            status, _, body = self.call("GET", "/api/admin/fit")
            self.assertEqual((status, json.loads(body)["writable"]), (200, True))
            self.assertEqual(self.view()["fit"]["entries"]["female/hand.R"]["offset"], [0.01, 0, 0])
            # A tab loaded before the first save must not overwrite it.
            self.assertEqual(self.call("PUT", "/api/admin/fit", {"revision": "", "fit": document({})})[0], 409)
            self.assertIn("female/hand.R", self.view()["fit"]["entries"])
            Path(directory, "fit.json").write_text("{not json", encoding="utf-8")
            self.assertEqual(self.call("GET", "/api/admin/fit")[0], 409)
            with self.assertLogs("hero_remote.game_server", level="ERROR"):
                self.assertEqual(self.view()["fit"], equipment_fit.empty())

    def test_catalog_lists_families_by_slot(self):
        status, _, body = self.call("GET", "/api/admin/fit/catalog")
        self.assertEqual(status, 200)
        self.assertEqual(set(json.loads(body)), set(FAMILIES_BY_SLOT) | {"head", "back"})


if __name__ == "__main__":
    unittest.main()
