import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from hero_remote.campaign import _trim_events
from hero_remote.digest import ABSENCE_SECONDS, build_digest, edit_digest
from hero_remote.session import SessionStore, _owner_key
from hero_remote.local_quests import BEACON_STORY
from hero_remote.world import Event


def event(seq, kind, *, seconds=None, actor="hero", **details):
    return Event(seq, seq, kind, actor, details, None if seconds is None else int(seconds * 1000))


def text(parts):
    return "".join(part if isinstance(part, str) else text(part["extra"]) if "extra" in part
                   else part["label"] or "" for part in parts)


class DigestTest(unittest.TestCase):
    def test_editor_keeps_numbers_and_clickable_names(self):
        rows = [event(1, "prayer", seconds=12, location="temple"),
                event(2, "quest_reward", seconds=13)]
        issue = build_digest(rows, 10, 10 + ABSENCE_SECONDS, name="Ыя", gender="female")

        def rewrite(state):
            paragraph, = state["paragraphs"]
            self.assertEqual(paragraph["markers"], {"[0]": "имя человека в именительном падеже",
                                                   "[1]": "число раз в храме", "[2]": "число поручение"})
            return ["[0] успела помолиться [1] и сдать [2]."]

        edited = edit_digest(issue, "female", rewrite)
        self.assertEqual(text(edited["lead"]), "Ыя успела помолиться 1 раз в храме и сдать 1 поручение.")
        self.assertIs(edited["lead"][1], issue["lead"][1])
        for candidate in ("[0] и [1].", "[0] сделала [1] и [2]. Ещё 99 побед.", "[0] сдала [2] и помолилась [1]."):
            self.assertIs(edit_digest(issue, "female", lambda _: [candidate]), issue)

    def test_town_news_refers_to_the_same_hero_as_the_lead(self):
        now = 10 + ABSENCE_SECONDS
        traveler = "traveler-yya"
        rows = [event(1, "beacon_progress", seconds=12, actor=traveler,
                      target=next(iter(BEACON_STORY)), participant_name="Ыя", completed=True)]
        issue = build_digest(rows, 10, now, name="Ыя", gender="female", hero_actor_id=traveler)
        town, = issue["stories"]
        self.assertEqual(town["kind"], "town")
        actor, = (part for part in town["parts"] if isinstance(part, dict))
        self.assertEqual(actor, issue["lead"][1])

    def test_absence_window_and_confirmed_counter_facts(self):
        rows = [
            event(1, "prayer", seconds=10, location="temple"),
            event(2, "prayer", seconds=11, location="temple"),
            event(3, "prayer", seconds=12, location="forest"),
            event(4, "prayer", seconds=13, location="temple"),
            event(5, "prayer", seconds=ABSENCE_SECONDS + 11, location="forest"),
            event(6, "tavern_drink", seconds=14),
            event(7, "tavern_chat", seconds=15, speaker_id="party_neveya"),
            event(8, "victory", seconds=16, enemy="training-1", level=1),
            event(9, "victory", seconds=17, enemy="rat-2", level=7, max_hp=80, attack=13),
            event(10, "defeat"),
        ]
        self.assertIsNone(build_digest(rows, 10, ABSENCE_SECONDS + 9))
        summary = build_digest(rows, 10, ABSENCE_SECONDS + 10, name="Ыя", gender="female")
        self.assertEqual(summary["duration"], "6 часов")
        self.assertIn("Ыя молилась вам 2 раза в храме и 1 раз вне храма", text(summary["lead"]))
        battle, social = summary["stories"]
        self.assertIn("выпила 1 кружку", text(social["parts"]))
        self.assertIn("Выиграла 1 бой", text(battle["parts"]))
        enemy, = (part for part in battle["parts"] if isinstance(part, dict))
        self.assertEqual((enemy["id"], enemy["level"], enemy["hp"], enemy["attack"]), ("rat", 7, 80, 13))

    def test_years_of_events_stay_a_short_issue_with_item_and_festival_references(self):
        rows = [event(n, "prayer", seconds=123 + n, location="temple") for n in range(1, 14_001)]
        rows.extend([
            event(14_001, "equipped", seconds=125, item="rolling_pin", rarity="gold"),
            event(14_002, "tonic_used", seconds=126, item="clear_head"),
            event(14_003, "festival_started", seconds=127, title="Праздник урожая", festival="harvest", location="market"),
            event(14_004, "festival_ended", seconds=128, title="Праздник урожая", festival="harvest", visitors=6),
        ])
        now = 123 + (3 * 365 + 4) * 86_400
        summary = build_digest(rows, 123, now)
        self.assertEqual(summary["duration"], "3 года 4 дня")
        self.assertIn("14\u202f000 раз", text(summary["lead"]))
        self.assertLessEqual(len(summary["stories"]), 3)
        self.assertLess(sum(len(text(story["parts"])) for story in summary["stories"]), 399)
        parts = [part for story in summary["stories"] for part in story["parts"]]
        refs = [ref for part in parts if isinstance(part, dict) for ref in part.get("extra", [part])
                if isinstance(ref, dict)]
        self.assertEqual([part["kind"] for part in refs], ["item", "item", "festival"])
        self.assertGreater(refs[0]["item"]["damage"], 0)
        self.assertEqual(refs[0]["item"]["rarity"], "gold")
        self.assertTrue(refs[1]["item"]["description"])
        self.assertEqual(refs[2]["visitors"], 6)

    def test_trimmed_counters_survive_restart_and_are_consumed_by_a_visible_tab(self):
        wall = [1000.0]
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "worlds.sqlite3"
            with closing(SessionStore(path, clock=lambda: 0.0, wall_clock=lambda: wall[0])) as store:
                owner = store.create("Веда", "female", 19)
                session = store._get(_owner_key(owner))
                wall[0] += ABSENCE_SECONDS + 60
                world = session.campaign.world
                for _ in range(7):
                    world.record("prayer", "hero", location="temple")
                world.record("delve_finished", "hero", site="old_cellar")
                _trim_events(world, limit=2)
                session.dirty = True
                self.assertEqual(session.absence.counts, {"temple": 6})

            with closing(SessionStore(path, clock=lambda: 0.0, wall_clock=lambda: wall[0])) as store:
                recap = store.read(owner)["digest"]
                self.assertIn("7 раз в храме", text(recap["lead"]))
                self.assertEqual(recap["lead"][1]["label"], "Веда")
                self.assertNotIn("digest", store.heartbeat(owner, "hidden", 1, False))
                self.assertEqual(store.heartbeat(owner, "visible", 1, True)["digest"], recap)
                self.assertNotIn("digest", store.read(owner))

            with closing(SessionStore(path, clock=lambda: 0.0, wall_clock=lambda: wall[0])) as store:
                self.assertNotIn("digest", store.read(owner))
