import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from hero_remote.campaign import ADVENTURERS, NPCS, Campaign
from hero_remote.narrative import NarrativeJournal
from hero_remote.session import SessionStore
from hero_remote.speech import VOICES
from hero_remote.world import TICK_SECONDS


class DialogueTest(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.now = 100
        self.campaign = Campaign(42)
        self.campaign.location = "guild_reception"
        self.event = self.campaign.world.record("quest_available", "hero")
        self.store = SessionStore(Path(directory.name) / "worlds.sqlite", clock=lambda: self.now,
                                  create=lambda seed: self.campaign)
        self.addCleanup(self.store.close)
        self.owner = self.store.create("Лада", "female")
        self.beat("one")

    def beat(self, tab, **kwargs):
        return self.store.heartbeat(self.owner, tab, int(self.now * 4), True, **kwargs)

    def test_hero_waits_for_the_last_playing_tab(self):
        for elapsed in range(1, 13):
            self.now = 100 + elapsed
            for tab in ("one", "two"):
                snapshot = self.beat(tab, dialogue_seq=self.event.seq)
                self.assertEqual(snapshot["conversation"]["seq"], self.event.seq)
        self.assertEqual(tuple(self.campaign.world.events), (self.event,))

        self.now += .25
        self.beat("one", dialogue_finished_seq=self.event.seq)
        self.now += .25
        self.assertEqual(self.beat("two", dialogue_finished_seq=self.event.seq)["conversation"]["seq"],
                         self.event.seq)
        self.now += .25
        self.store.step_all()
        self.assertGreater(len(self.campaign.world.events), 1)

    def test_text_only_dialogue_expires_and_unrelated_finish_is_ignored(self):
        self.now += 2
        self.assertEqual(self.beat("one", dialogue_finished_seq=self.event.seq + 1)["conversation"]["seq"],
                         self.event.seq)
        for _ in range(4):
            self.now += 2
            self.beat("one")
        self.assertGreater(len(self.campaign.world.events), 1)

    def test_finished_voice_releases_hero_before_reading_timeout(self):
        self.now += 1
        self.beat("one", dialogue_seq=self.event.seq)
        self.now += 1
        self.beat("one", dialogue_finished_seq=self.event.seq)
        self.now += .25
        self.store.step_all()
        self.assertGreater(len(self.campaign.world.events), 1)

    def test_spoken_line_appears_separately_from_action(self):
        conversation = self.campaign.snapshot()["conversation"]
        journal = NarrativeJournal()
        self.assertFalse(journal.use_dialogue(conversation, "world", "Вымышленная реплика."))
        self.assertTrue(journal.use_dialogue(conversation, "world", conversation["line"]))
        entry = journal.entry(self.event, "world")
        self.assertEqual(entry["speech"], {"speaker": conversation["speaker"], "line": conversation["line"]})
        self.assertNotIn(conversation["line"], entry["text"])

    def test_smith_speaks_once_per_visit_and_stalled_audio_expires(self):
        campaign = self.campaign
        campaign.location = "smithy"
        world = campaign.world
        first = world.record("smith_trade", "hero", action="sell_gear")
        first.details["speech"] = campaign._dialogue_line(first)
        self.assertIsNotNone(first.details["speech"])
        campaign.playing_dialogues = {first.seq}
        world.tick += int(8 / TICK_SECONDS)
        self.assertIsNone(campaign._conversation())
        second = world.record("gear_repaired", "hero")
        second.details["speech"] = campaign._dialogue_line(second)
        self.assertIsNone(second.details["speech"])
        world.record("arrived", "hero", origin="market", destination="smithy")
        next_visit = world.record("gear_repaired", "hero")
        self.assertIsNotNone(campaign._dialogue_line(next_visit))

    def test_voice_profiles_cover_the_cast_and_use_five_speakers(self):
        self.assertEqual(set(VOICES), set(NPCS) | set(ADVENTURERS))
        self.assertEqual(len({profile[0] for profile in VOICES.values()}), 5)

    def test_journal_includes_level_and_actual_item_rarity(self):
        journal = NarrativeJournal()
        for kind, details, expected in (
            ("loot", {"rarity": "blue"}, "blue"),
            ("smith_trade", {"action": "upgrade_weapon", "gold": 5, "rarity": "purple"}, "purple"),
            ("gear_broken", {}, None),
        ):
            with self.subTest(kind=kind):
                event = self.campaign.world.record(kind, "hero", item="short_sword.1.4", **details)
                item, = journal.entry(event, "world")["items"]
                self.assertGreater(item["level"], 0)
                self.assertEqual(item["rarity"], expected)
