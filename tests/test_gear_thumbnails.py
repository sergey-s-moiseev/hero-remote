from pathlib import Path
import unittest

from hero_remote.inventory import GEAR, describe_item, gear_thumbnail
from hero_remote.narrative import journal_items


class GearThumbnailsTests(unittest.TestCase):
    def test_catalog_thumbnails_are_shipped(self):
        art = Path(__file__).resolve().parents[1] / "hero_remote/static/art/items"
        thumbnails = {gear_thumbnail(item) for item in GEAR}
        self.assertNotIn(None, thumbnails)
        for path in sorted(thumbnails):
            data = (art / (path + ".webp")).read_bytes()
            self.assertEqual((data[:4], data[8:12]), (b"RIFF", b"WEBP"), path)

    def test_gear_card_and_saved_journal_event_share_the_same_thumbnail(self):
        for item, thumbnail in (
            ("ladle.trinket.archive.5", "recipes/ladle-trinket"),
            ("bell.focus.port.5", "recipes/bell-focus"),
            ("war_hammer.2.1", "legacy/war-hammer"),
            ("guard_outfit", "guard-outfit"),
        ):
            with self.subTest(item=item):
                self.assertEqual(describe_item(item, "green", visual=True)["thumbnail"], thumbnail)
                [entry] = journal_items({"kind": "equipped", "details": {"item": item, "rarity": "green"}})
                self.assertEqual(entry["thumbnail"], thumbnail)
