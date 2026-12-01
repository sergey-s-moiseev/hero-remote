import tempfile
import unittest
from pathlib import Path

from hero_remote.digest import ABSENCE_SECONDS, build_digest
from hero_remote.session import SessionStore, _owner_key
from hero_remote.world import Event


def event(seq, kind, *, seconds=None, **details):
    milliseconds = None if seconds is None else seconds * 1000
    return Event(seq, seq, kind, "hero", details, milliseconds)


def beacon(seq, target="beacon_oil", *, seconds, completed=False):
    return event(seq, "beacon_progress", seconds=seconds, target=target, completed=completed,
                 participant_name="Тая", finding="Осколки лежали снаружи, под чашей маяка.")


class AbsenceDigestTests(unittest.TestCase):
    def test_threshold_and_confirmed_events_inside_the_window(self):
        start, end = 1000, 1000 + ABSENCE_SECONDS
        rows = [beacon(1, seconds=start), beacon(2, seconds=start + 1),
                event(3, "victory", seconds=start + 5, enemy="rat", xp=7),
                event(4, "defeat", seconds=start + 6, lost_gold=5),
                beacon(5, "beacon_light", seconds=end + 1, completed=True), event(6, "defeat", lost_gold=2)]
        self.assertIsNone(build_digest(rows, start, end - 1))
        self.assertIsNone(build_digest(rows[:3], start, end))
        digest = build_digest(rows, start, end)
        self.assertEqual([row["seq"] for row in digest["rows"]], [2, 4, 3])
        self.assertEqual(digest["title"], "Вести Оракулова за 6 часов")
        self.assertIn("Тая", digest["rows"][0]["note"])
        self.assertTrue(all(row["title"] not in row["note"] and "!" not in row["note"] for row in digest["rows"]))

    def test_the_ending_consolidates_beacon_progress_and_prioritizes_a_legendary_item(self):
        start = 50
        rows = [beacon(1, seconds=51), beacon(2, "beacon_surveyor", seconds=55),
                beacon(3, "beacon_cause", seconds=57), beacon(4, "beacon_light", seconds=60, completed=True),
                event(5, "loot", seconds=61, item="rolling_pin", rarity="gold"),
                event(6, "victory", seconds=62, enemy="rat", xp=7),
                event(7, "local_quest_reward", seconds=63, target="beacon_light", quest_id="beacon_light", gold=1, xp=3)]
        first = build_digest(rows, start, start + ABSENCE_SECONDS)
        second = build_digest(rows, start, start + ABSENCE_SECONDS)
        self.assertEqual(first, second)
        self.assertEqual([row["seq"] for row in first["rows"]], [4, 5, 6])
        self.assertIn("доску", first["rows"][0]["note"])
        self.assertNotIn("image", first["rows"][0])
        self.assertEqual(first["rows"][0]["thumbnail"], "/art/digest/beacon.webp")
        self.assertEqual(first["rows"][1]["item"]["rarity"], "gold")
        self.assertGreater(first["rows"][1]["item"]["damage"], 0)
        self.assertTrue(first["rows"][1]["action"])

    def test_postcard_is_attached_only_when_the_event_leads(self):
        start = 50
        rows = [event(1, "victory", seconds=51, enemy="rat", xp=7),
                event(2, "weather_changed", seconds=52, weather="storm"),
                event(3, "possession_impulse", seconds=54, postcard={"location": "mountain_pass"},
                      _postcard_image="saved image data")]
        digest = build_digest(rows, start, start + ABSENCE_SECONDS)
        self.assertEqual(digest["rows"][0]["image"], "/api/world/postcard/3")
        self.assertIn("Каменный перевал", digest["rows"][0]["title"])
        rows.append(beacon(4, seconds=55))
        digest = build_digest(rows, start, start + ABSENCE_SECONDS)
        self.assertTrue(all("image" not in row for row in digest["rows"]))

    def test_last_seen_and_the_opening_digest_survive_restart(self):
        wall = [1000.0]
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "worlds.sqlite3"
            store = SessionStore(path, clock=lambda: 0.0, wall_clock=lambda: wall[0])
            owner = store.create("Веда", "female", 19)
            session = store._get(_owner_key(owner))
            wall[0] += ABSENCE_SECONDS + 60
            world = session.campaign.world
            world.record("beacon_progress", "party_taya", target="beacon_oil", completed=False,
                         participant_name="Тая", finding="Масло стоит в нише.")
            world.record("defeat", "hero", lost_gold=5)
            world.record("victory", "hero", enemy="rat", xp=2)
            session.dirty = True
            store.close()

            store = SessionStore(path, clock=lambda: 0.0, wall_clock=lambda: wall[0])
            recap = store.read(owner)["digest"]
            self.assertEqual(recap["rows"][0]["icon"], "lantern")
            self.assertNotIn("digest", store.heartbeat(owner, "hidden", 1, False))
            self.assertEqual(store.heartbeat(owner, "visible", 1, True)["digest"], recap)
            self.assertNotIn("digest", store.read(owner))
            store.close()

            store = SessionStore(path, clock=lambda: 0.0, wall_clock=lambda: wall[0])
            self.assertNotIn("digest", store.read(owner))
            store.close()
