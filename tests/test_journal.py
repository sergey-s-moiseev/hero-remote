"""Обрезка журнала событий мира героя."""
import unittest
from unittest import mock

from hero_remote import campaign as campaign_module
from hero_remote.campaign import Campaign, _trim_events
from hero_remote.journal import episode_ref, journal_event, party_episode, recent_feed, recent_party_interactions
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
    def test_party_history_lists_only_three_assemblies_and_opens_their_episodes(self):
        world = Campaign(42).world
        assemblies = []
        for _ in range(4):
            assembly = world.record("party_formed", "hero", members=["Лада"])
            for _ in range(40):
                world.record("npc_routine", "clerk", job="work")
            end = world.record("party_disbanded", "hero")
            assemblies.append(assembly.seq)
            self.assertEqual([event["seq"] for event in party_episode(world.events, assembly.seq - 1)],
                             [end.seq, assembly.seq])
        world.record("hire_declined", "party_miron")
        world.record("adventurer_trade", "hero", partner="Лада")
        self.assertEqual([event["seq"] for event in recent_party_interactions(world.events)], assemblies[::-1][:3])

    def test_arena_match_rounds_share_an_episode_and_feed_indicates_result(self):
        world = Campaign(42).world
        for kind in ("arena_called", "arena_transferred", "arena_round", "arena_round", "arena_finished"):
            world.record(kind, "hero", match_id="first")
        world.record("arena_called", "hero", match_id="second")
        world.record("arena_cancelled", "hero", match_id="second")
        episodes = [episode_ref(world.events, index) for index in range(len(world.events))]
        self.assertEqual([entry["id"] for entry in episodes], ["arena:first"] * 5 + ["arena:second"] * 2)
        self.assertEqual({entry["category"] for entry in episodes}, {"battle"})
        self.assertTrue(episodes[2]["detail"])
        self.assertEqual([row["kind"] for row in recent_feed(world.events)], ["arena_cancelled", "arena_finished"])

    def test_service_reply_takes_precedence_over_the_same_speakers_arrival_remark(self):
        world = Campaign(42).world
        arrival = world.record("arrived", "hero", origin="square", destination="tavern",
                               _reaction={"actor": "innkeeper", "location": "tavern", "line": "Помню тебя."})
        journal = NarrativeJournal()
        self.assertEqual(journal.entry(journal_event(world.events, 0), "world")["speech"]["line"], "Помню тебя.")
        world.tick += 2
        world.record("tavern_chat", "hero", speech={"npc": "tavern_server", "location": "tavern",
                                                   "speaker": "Мира", "line": "Садись."})
        self.assertIsNotNone(journal.entry(journal_event(world.events, 0), "world")["speech"])
        world.record("room_ready", "hero", speech={"npc": "innkeeper", "location": "tavern",
                                                  "speaker": "Агата", "line": "Ключ в замке."})
        self.assertIsNone(journal.entry(journal_event(world.events, 0), "world")["speech"])
        self.assertEqual(journal.entry(journal_event(world.events, 2), "world")["speech"]["line"], "Ключ в замке.")
        self.assertIn("_reaction", arrival.details)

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

    def test_quest_episode_spans_route_and_multiple_trips(self):
        campaign = Campaign(42)
        world = campaign.world
        key = "charcoal_sacks:4"
        world.record("local_quest_accepted", "charcoal_burner", quest_id=key, target="charcoal_sacks")
        world.record("travel_started", "hero", origin="charcoal_camp", destination="trade_port", quest_id=key,
                     purpose="Забирает мешки")
        world.record("trip_finished", "hero", trips=1)
        world.record("local_quest_evidence", "hero", quest_id=key, target="charcoal_sacks", finding="Мешки найдены")
        world.record("adventurer_solo_victory", "party_miron", enemy="fungus", location="quarry")
        world.record("local_quest_reward", "charcoal_burner", quest_id=key, target="charcoal_sacks", xp=20, gold=8)
        rows = [journal_event(world.events, index) for index in range(len(world.events))]
        quest = [row for row in rows if row["episode"]["id"] == f"quest:{key}"]
        self.assertEqual([row["kind"] for row in quest], [
            "local_quest_accepted", "travel_started", "local_quest_evidence", "local_quest_reward",
        ])
        self.assertIn("Забирает мешки", quest[1]["route_text"])
        self.assertEqual(rows[-2]["episode"]["scope"], "world")
        self.assertEqual([row["kind"] for row in recent_feed(world.events)], ["local_quest_reward"])

    def test_battle_feed_shows_one_outcome_and_collected_loot(self):
        campaign = Campaign(42)
        world = campaign.world
        world.record("encounter_started", "fungus-1", encounter_id=7, level=2)
        world.record("round_resolved", "hero", encounter_id=7, round_id=1)
        world.record("round_resolved", "hero", encounter_id=7, round_id=2)
        world.record("victory", "hero", enemy="fungus-1", xp=5, gold=0)
        world.record("loot", "hero", item="junk", quantity=2)
        world.record("loot", "hero", item="junk")
        self.assertEqual({episode_ref(world.events, index)["id"] for index in range(len(world.events))}, {"battle:7"})
        summary, = recent_feed(world.events)
        self.assertEqual(summary["kind"], "victory")
        self.assertEqual(summary["loot_summary"], [{"item": "junk", "rarity": None, "quantity": 3}])

    def test_smith_repairs_and_sales_share_one_visit_across_pages(self):
        campaign = Campaign(42)
        world = campaign.world
        for _ in range(2):
            world.record("travel_started", "hero", origin="market", destination="smithy")
            world.record("arrived", "hero", origin="market", destination="smithy")
            world.record("gear_repaired", "hero", items=[], cost=0, restored=0)
            world.record("smith_trade", "hero", action="sell_gear", items=[], price=0, gold=0)
            world.record("travel_started", "hero", origin="smithy", destination="market")
        rows = [journal_event(world.events, index) for index in (2, 3, 7, 8)]
        keys = [row["episode"]["id"] for row in rows]
        self.assertEqual(keys, ["smith:1", "smith:1", "smith:6", "smith:6"])
        self.assertEqual([row["kind"] for row in recent_feed(world.events)], ["smith_trade", "smith_trade"])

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
