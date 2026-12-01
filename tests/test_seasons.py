import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from hero_remote.campaign import ADVENTURERS, Campaign
from hero_remote.inventory import gear_price
from hero_remote.local_quests import FESTIVAL_QUESTS
from hero_remote.npc_brain import HOUR_TICKS
from hero_remote.seasons import FESTIVALS, SEASON_TICKS, event_points, fair_stock, festival_at, festival_snapshot
from hero_remote.session import SessionStore, _owner_key
from hero_remote.shared_world import public_actor
from hero_remote.world import ELITE_SKILLS, Event


class SeasonTests(unittest.TestCase):
    def test_festivals_end_before_the_next_season_and_repeat_annually(self):
        for index, festival in enumerate(FESTIVALS):
            start = index * SEASON_TICKS
            self.assertEqual(festival_at(start), festival)
            self.assertEqual(festival_at(start + festival.duration - 1), festival)
            self.assertIsNone(festival_at(start + festival.duration))
            card = festival_snapshot(start)
            quest = FESTIVAL_QUESTS[f"festival_{festival.id}"]
            self.assertEqual((card["quest"]["title"], card["quest"]["level"]), (quest.title, quest.level))
            self.assertTrue(all(card[field] for field in ("story", "benefit", "place")))
        self.assertEqual(festival_at(4 * SEASON_TICKS), FESTIVALS[0])

    def test_harvest_treat_and_offer_end_then_return_next_year(self):
        campaign = Campaign(7)
        key = "festival_harvest"
        campaign.world.hero.level = FESTIVAL_QUESTS[key].level
        campaign.location = "market"
        campaign._visit_festival()
        self.assertEqual(campaign.world.status_effects.pop("food").effect_id, "full")
        campaign._visit_festival()
        self.assertNotIn("food", campaign.world.status_effects)
        self.assertEqual(sum(event.kind == "festival_visit" for event in campaign.world.events), 1)

        campaign._festival_quests()
        self.assertEqual(campaign.local_quests[key], "available")
        self.assertEqual(campaign._local_quest_id(key), f"{key}:0")
        campaign.world.tick = FESTIVALS[0].duration
        campaign._advance_season()
        campaign._festival_quests()
        self.assertNotIn(key, campaign.local_quests)
        self.assertTrue(any(event.kind == "festival_ended" and event.details["festival"] == "harvest"
                            and event.details["visitors"] == 1 for event in campaign.world.events))
        campaign.world.tick = 4 * SEASON_TICKS
        campaign._festival_quests()
        self.assertEqual(campaign._local_quest_id(key), f"{key}:4")

    def test_fair_posts_rare_lot_with_seasonal_reserve(self):
        campaign = Campaign(7)
        campaign.world.tick = SEASON_TICKS + 4 * HOUR_TICKS
        campaign._advance_market_auction()
        lot, = campaign.market_auction.lots + campaign.market_auction.pending
        self.assertIn(lot.stack.item, fair_stock())
        self.assertEqual(lot.reserve, (gear_price(lot.stack) * 11 + 9) // 10)
        self.assertEqual(campaign._festival_reserve(11, SEASON_TICKS + FESTIVALS[1].duration), 11)

    def test_training_and_suppressed_rewards_score_nothing_and_solo_is_normalized(self):
        elite = next(iter(ELITE_SKILLS))
        victory = Event(1, 0, "victory", "hero", {"enemy": f"{elite}-0"})
        self.assertEqual(event_points(victory), 2)
        self.assertEqual(event_points(victory, adventurer=True), 1)
        for details in ({"enemy": "training-0"}, {"enemy": f"{elite}-0", "rewards_suppressed": True}):
            self.assertEqual(event_points(Event(1, 0, "victory", "hero", details)), 0)

    def test_honor_prize_survives_shared_host_handoff_without_a_duplicate_on_reload(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "game.sqlite"
            store = SessionStore(path, clock=lambda: 0.)
            try:
                first = store.create("Первый герой", "male", 7)
                second = store.create("Вторая героиня", "female", 14)
                second_key = _owner_key(second)
                campaign = store._get(second_key).campaign
                hero_id = public_actor(second_key)
                for kind, details in (("local_quest_reward", {}), ("arena_finished", {"outcome": "victory"}),
                                      ("item_discovered", {"rarity": "blue"})):
                    campaign.world.record(kind, "hero", **details)
                solo_id = next(iter(ADVENTURERS))
                solo = Campaign(42, solo_adventurer=True)
                store._realm.host.solo_worlds[solo_id] = solo
                store._realm.bind_solos()
                solo.world.record("victory", "hero", enemy="rat-0")
                store.delete_hero(_owner_key(first))
                self.assertEqual(campaign.honor_board.points, {hero_id: 10, solo_id: 1})

                prize = 5 * campaign.world.hero.level
                gold = campaign.world.hero.gold
                store._realm.phase.tick = SEASON_TICKS
                campaign._advance_season()
                self.assertEqual(campaign.world.hero.gold, gold + prize)
                self.assertEqual(campaign.honor_board.points, {})
            finally:
                store.close()

            store = SessionStore(path, clock=lambda: 0.)
            try:
                campaign = store._get(second_key).campaign
                campaign._advance_season()
                self.assertEqual(campaign.world.hero.gold, gold + prize)
                self.assertEqual(campaign.honor_board.previous["rows"][0]["id"], hero_id)
                self.assertEqual(campaign.honor_board.previous["prize"], prize)
                self.assertEqual(campaign.honor_board.points, {})
                participant = store.honor_participant(second, hero_id, previous=True)
                self.assertTrue(participant["archived"])
                self.assertEqual((participant["place"], participant["points"]), (1, 10))
                self.assertEqual(participant["profile"]["look"]["gender"], "female")
                self.assertEqual(set(participant["profile"]["look"]), {"gender", "appearance", "equipment", "details"})
                from hero_remote.seasons import honor_snapshot

                self.assertNotIn("profile", honor_snapshot(campaign, ADVENTURERS, SEASON_TICKS)["previous"]["rows"][0])
                live = store.honor_participant(second, solo_id, previous=False)
                self.assertFalse(live["archived"])
                self.assertEqual(live["name"], ADVENTURERS[solo_id].name)
                self.assertEqual(len(live["profile"]["aptitudes"]), 4)
                self.assertIsNone(store.honor_participant(second, "missing", previous=False))
            finally:
                store.close()
