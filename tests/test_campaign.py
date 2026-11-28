"""Регрессии сквозного прохождения на уровне симуляции."""
import unittest

from hero_remote.campaign import Campaign, Quest
from hero_remote.campaign_map import EDGES, FORTRESS_PORTALS, UNDERGROUND, dungeon_plan, fortress_plan
from hero_remote.decisions import Traits
from hero_remote.inventory import Stack, add, count
from hero_remote.world import DAYLIGHT_TICKS, TICK_SECONDS


class CampaignTest(unittest.TestCase):
    def test_wounded_hero_can_start_regular_and_boss_fights_above_fifteen_percent(self):
        for location in ("field", "boss_room"):
            for hp in (15, 16):
                with self.subTest(location=location, hp=hp):
                    campaign = Campaign(42)
                    campaign.location = location
                    if location == "boss_room":
                        campaign.party = ["party_klim"]
                        campaign.minds["hero"].traits = Traits(bravery=100)
                    world = campaign.world
                    world.hero.hp = hp
                    world.start_healing_cooldown()

                    campaign.advance(TICK_SECONDS)

                    self.assertEqual(world.combat is not None, hp == 16)
                    self.assertEqual(campaign.retreating, hp == 15)

    def test_autonomous_first_quest_and_boss(self):
        campaign = Campaign(42)
        for tick in range(1, 52001):
            campaign.advance(tick * TICK_SECONDS)
        world = campaign.world
        events = world.events
        first_reward = next(event for event in events if event.kind == "quest_reward")
        self.assertEqual(first_reward.details["quest_id"], 1)
        self.assertTrue(world.hero.specialization)
        boss_rewards = [e.details["gold"] + sum(share["gold"] for share in e.details.get("shares", {}).values())
                        for e in events
                        if e.kind == "victory" and e.details["enemy"] == "boss"]
        self.assertEqual(boss_rewards[0], 50)
        self.assertIn(0, boss_rewards[1:])
        self.assertEqual(boss_rewards.count(50), 1)
        self.assertTrue(campaign.minds["boss"].important)
        self.assertGreater(campaign.delve_id, 1)
        sources = {e.details["source"] for e in events if e.kind == "decision"}
        self.assertTrue({"provider", "plan"}.issubset(sources))
        self.assertEqual(count(campaign.backpack, "potion"), world.hero.potions)
        surface_edges = {frozenset(edge) for edge in (*EDGES, *FORTRESS_PORTALS)}
        plan = dungeon_plan()
        for event in events:
            if event.kind == "delve_started":
                generator = fortress_plan if event.details.get("site") == "fortress" else dungeon_plan
                plan = generator(campaign.seed, event.details["delve_id"])
            elif event.kind == "arrived":
                edge = frozenset((event.details["origin"], event.details["destination"]))
                valid = surface_edges | ({frozenset(path) for path in plan.paths} if edge <= UNDERGROUND else set())
                self.assertIn(edge, valid)

    def test_snapshot_keeps_unknown_dungeon_rooms_and_entities_hidden(self):
        campaign = Campaign(42)
        snapshot = campaign.snapshot()
        self.assertIsNone(snapshot["combat"])
        dungeon = [node["id"] for node in snapshot["known_map"]["nodes"]
                   if node["zone"] == "dungeon"]
        self.assertEqual(dungeon, ["dungeon_entry"])

    def test_autonomous_routes_can_take_or_bypass_the_guard_room(self):
        for seed, branch in ((5, ("maintenance", "boss_room")),
                             (42, ("antechamber", "boss_room"))):
            with self.subTest(seed=seed):
                campaign = Campaign(seed)
                for tick in range(1, 45001):
                    campaign.advance(tick * TICK_SECONDS)
                    if campaign.location == "boss_room":
                        break
                legs = {(event.details["origin"], event.details["destination"])
                        for event in campaign.world.events if event.kind == "arrived"}
                self.assertIn(branch, legs)
                if branch[0] == "maintenance":
                    self.assertIn(("tavern", "market"), legs)
                    self.assertIn(("crossroads", "creek"), legs)
                    self.assertIn(("crossroads", "quarry"), legs)
                    self.assertIn(("exit_passage", "records_vault"), legs)
                    self.assertNotIn(("antechamber", "boss_room"), legs)

    def test_refund_on_lightning_applies_once(self):
        campaign = Campaign(1)
        campaign.location = "tavern_upper"
        world = campaign.world
        world.tick = DAYLIGHT_TICKS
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

    def test_safe_finishing_hit_takes_priority_over_fleeing(self):
        campaign = Campaign(42)
        campaign.location = "forest"
        world = campaign.world
        world.hero.hp = 45
        campaign._start_combat("fungus", 0)
        world.actors[world.combat.enemy_id].hp = 2
        campaign._combat_choices(0)
        self.assertIn(world.combat.choices["hero"], ("attack", "strike", "magic"))

    def test_group_leaves_for_its_contract_without_visiting_training(self):
        campaign = Campaign(42)
        campaign.location = "guild_gate"
        campaign.quest = Quest(2, "forest", "accepted")
        campaign.world.hero.guild_training = 1
        campaign.party = ["party_klim"]
        campaign._guild()
        self.assertEqual(campaign.travel.destination, "crossroads")
        campaign._arrive()
        campaign._outside(0)
        self.assertIsNone(campaign.world.combat)
        self.assertIn(campaign.travel.destination, ("forest", "creek"))

    def test_new_class_ability_gets_one_solo_practice_trip_between_contracts(self):
        campaign = Campaign(42)
        campaign.location = "guild_gate"
        campaign.quest = Quest(1, "field", "rewarded")
        hero = campaign.world.hero
        hero.guild_training = 1
        hero.specialization = "class_mage"
        campaign._queue_practice()
        self.assertEqual(campaign.practice_ability, "magic")
        self.assertTrue(campaign._practice_new_ability())
        self.assertEqual(campaign.travel.destination, "field")
        for tick in range(1, 260):
            campaign.advance(tick * TICK_SECONDS)
        practices = [event.details["action"] for event in campaign.world.events if event.kind == "ability_practiced"]
        self.assertEqual(practices, ["magic"])
        campaign._queue_practice()
        self.assertIsNone(campaign.practice_ability)

    def test_full_backpack_rejects_extra_items(self):
        backpack = [Stack("junk", 5) for _ in range(8)]
        self.assertFalse(add(backpack, "junk"))
        self.assertFalse(add(backpack, "potion"))
        self.assertEqual(count(backpack, "junk"), 40)
