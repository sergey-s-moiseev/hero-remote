"""Обрезка журнала событий мира героя."""
import unittest
from unittest import mock

from hero_remote import campaign as campaign_module
from hero_remote.campaign import Campaign, _trim_events
from hero_remote.narrative import NarrativeJournal
from hero_remote.store import dump_campaign, load_campaign
from hero_remote.world import TICK_SECONDS


def _run_scenario(limit, ticks):
    campaign = Campaign(42)
    with mock.patch.object(campaign_module, "HISTORY_LIMIT", limit):
        for tick in range(1, ticks + 1):
            campaign.advance(tick * TICK_SECONDS)
    return campaign


def _campaign_with_sign():
    campaign = Campaign(7)
    campaign.minds["hero"].trust = 50
    world = campaign.world
    world.tick = 0
    for index in range(5):
        world.record("travel_started", "hero", destination=f"place_{index}")
    world.tick = 100
    sign = world.record("sign", "hero", request_id="r1", kind_of_sign="positive",
                        effect="boon_xp", location="square")
    world.record("sign_interpreted", "hero", sign_seq=sign.seq, interpretation_id="approval")
    victory = world.record("victory", "hero", enemy="rat-1", xp=1, gold=1)
    return campaign, sign, victory


class JournalTrimTest(unittest.TestCase):
    def test_routine_events_do_not_displace_meaningful_road_entries(self):
        campaign = Campaign(42)
        world = campaign.world
        quiet = (
            world.record("travel_started", "hero", destination="crossroads"),
            world.record("arrived", "hero", destination="crossroads"),
            world.record("npc_routine", "clerk", job="work"),
        )
        stop = world.record("journey_stop", "hero", location="smithy", reason="ремонт")
        journal = NarrativeJournal()
        for event in quiet:
            self.assertIsNone(journal.entry(event, "world")["text"])
        self.assertIn("ремонт", journal.entry(stop, "world")["text"])

    def test_trimmed_journal_behaves_like_full_journal(self):
        trimmed = _run_scenario(60, 1200)
        full = _run_scenario(1_000_000, 1200)
        self.assertGreater(trimmed.world.event_offset, 0)
        self.assertLessEqual(len(trimmed.world.events), 60)
        self.assertEqual(trimmed.snapshot(), full.snapshot())
        self.assertEqual(trimmed.minds["hero"].trust, full.minds["hero"].trust)

    def test_pending_sign_survives_trimming(self):
        campaign, sign, _ = _campaign_with_sign()
        world = campaign.world
        world.pending_sign = sign
        _trim_events(world, 3)
        self.assertIs(world.pending_sign, sign)
        self.assertIn(sign, world.events)
        self.assertEqual(world.events[0].seq, sign.seq)

    def test_reflection_finds_sign_after_trimming(self):
        campaign, sign, victory = _campaign_with_sign()
        _trim_events(campaign.world, 5)
        self.assertGreater(campaign.world.event_offset, 0)
        campaign._reflect_on_adventure(victory)
        self.assertEqual(campaign.reflected_sign, sign.seq)
        self.assertNotEqual(campaign.minds["hero"].trust, 50)

    def test_reflection_stops_when_sign_trimmed_away(self):
        campaign, _, victory = _campaign_with_sign()
        _trim_events(campaign.world, 2)
        campaign._reflect_on_adventure(victory)
        self.assertEqual(campaign.reflected_sign, 0)


class JournalStateSerializationTest(unittest.TestCase):
    def test_practice_and_boss_state_roundtrip_and_legacy_migration(self):
        campaign = Campaign(9)
        campaign.world.record("ability_practiced", "hero", action="flame_wave")
        campaign.world.record("encounter_started", "boss", encounter_id=1, level=5)
        campaign.practiced_abilities.add("flame_wave")
        campaign.boss_attempted = True
        data = dump_campaign(campaign)

        restored = load_campaign(data)
        self.assertEqual(restored.practiced_abilities, {"flame_wave"})
        self.assertTrue(restored.boss_attempted)

        del data["practiced_abilities"]
        del data["boss_attempted"]
        legacy = load_campaign(data)
        self.assertEqual(legacy.practiced_abilities, {"flame_wave"})
        self.assertTrue(legacy.boss_attempted)


if __name__ == "__main__":
    unittest.main()
