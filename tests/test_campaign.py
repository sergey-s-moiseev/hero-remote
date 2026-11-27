"""Регрессии сквозного прохождения на уровне симуляции."""
import unittest

from hero_remote.campaign import Campaign
from hero_remote.campaign_map import DUNGEON, EDGES, dungeon_plan
from hero_remote.inventory import Stack, add, count
from hero_remote.world import TICK_SECONDS


class CampaignTest(unittest.TestCase):
    def test_autonomous_first_quest_and_boss(self):
        campaign = Campaign(42)
        for tick in range(1, 36001):
            campaign.advance(tick * TICK_SECONDS)
        world = campaign.world
        events = world.events
        first_reward = next(event for event in events if event.kind == "quest_reward")
        self.assertEqual(first_reward.details["quest_id"], 1)
        self.assertTrue(world.hero.specialization)
        boss_rewards = [e.details["gold"] for e in events
                        if e.kind == "victory" and e.details["enemy"] == "boss"]
        self.assertEqual(boss_rewards[0], 50)
        self.assertIn(0, boss_rewards[1:])
        self.assertEqual(boss_rewards.count(50), 1)
        self.assertTrue(campaign.minds["boss"].important)
        self.assertGreater(campaign.delve_id, 1)
        sources = {e.details["source"] for e in events if e.kind == "decision"}
        self.assertTrue({"provider", "plan"}.issubset(sources))
        self.assertEqual(count(campaign.backpack, "potion"), world.hero.potions)
        surface_edges = {frozenset(edge) for edge in EDGES}
        plan = dungeon_plan()
        for event in events:
            if event.kind == "delve_started":
                plan = dungeon_plan(campaign.seed, event.details["delve_id"])
            elif event.kind == "arrived":
                edge = frozenset((event.details["origin"], event.details["destination"]))
                valid = {frozenset(path) for path in plan.paths} if edge <= DUNGEON else surface_edges
                self.assertIn(edge, valid)

    def test_snapshot_keeps_unknown_dungeon_rooms_and_entities_hidden(self):
        campaign = Campaign(42)
        snapshot = campaign.snapshot()
        self.assertIsNone(snapshot["combat"])
        dungeon = [node["id"] for node in snapshot["known_map"]["nodes"]
                   if node["zone"] == "dungeon"]
        self.assertEqual(dungeon, ["dungeon_entry"])

    def test_autonomous_routes_can_take_or_bypass_the_guard_room(self):
        for seed, branch in ((0, ("maintenance", "boss_room")),
                             (1, ("antechamber", "boss_room"))):
            with self.subTest(seed=seed):
                campaign = Campaign(seed)
                for tick in range(1, 26501):
                    campaign.advance(tick * TICK_SECONDS)
                legs = {(event.details["origin"], event.details["destination"])
                        for event in campaign.world.events if event.kind == "arrived"}
                self.assertIn(branch, legs)
                if seed == 0:
                    self.assertIn(("tavern", "market"), legs)
                    self.assertIn(("field", "creek"), legs)
                    self.assertIn(("field", "quarry"), legs)
                    self.assertIn(("exit_passage", "records_vault"), legs)
                    self.assertNotIn(("antechamber", "boss_room"), legs)

    def test_refund_on_lightning_applies_once(self):
        campaign = Campaign(1)
        campaign.location = "tavern_upper"
        world = campaign.world
        world.hero.hp = 40
        # A paid rest can leave the hero with no gold. Lightning is then the only effect.
        world.hero.gold = 5
        campaign.advance(0.25)
        self.assertEqual(world.hero.gold, 0)
        event = campaign.intervene("negative", "same-sign", 0.25)
        self.assertEqual(event, campaign.intervene("negative", "same-sign", 0.25))
        self.assertEqual(world.hero.gold, 5)
        self.assertEqual(world.prana, 75)
        self.assertEqual(campaign.rest_until, 0)
        campaign.advance(0.5)
        self.assertIsNone(world.pending_sign)
        self.assertEqual(len([e for e in world.events if e.kind == "rest_interrupted"]), 1)

    def test_full_backpack_rejects_extra_items(self):
        backpack = [Stack("junk", 5) for _ in range(8)]
        self.assertFalse(add(backpack, "junk"))
        self.assertFalse(add(backpack, "potion"))
        self.assertEqual(count(backpack, "junk"), 40)
