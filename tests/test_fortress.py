import json
import unittest

from hero_remote.campaign import Campaign, Quest
from hero_remote.campaign_map import FORTRESS_FLOORS, FORTRESS_PORTALS, fortress_plan
from hero_remote.local_quests import FORTRESS_QUESTS, HUNT_PACK_SIZE
from hero_remote.status_effects import FORTRESS_KEY_EFFECT
from hero_remote.store import dump_campaign, load_campaign
from hero_remote.world import TICK_SECONDS


class FortressTest(unittest.TestCase):
    def test_entry_requires_all_parts_and_the_correct_level(self):
        campaign = Campaign()
        hero = campaign.world.hero
        campaign.location = "fortress_gate"
        for level, parts, allowed in ((10, 5, False), (11, 4, False), (11, 5, True),
                                      (25, 5, True), (26, 5, False)):
            with self.subTest(level=level, parts=parts):
                hero.level = level
                campaign.local_quests = dict.fromkeys(tuple(FORTRESS_QUESTS)[:parts], "rewarded")
                campaign._move("fortress_entry")
                self.assertEqual(campaign.travel is not None, allowed)
                campaign.travel = None

        hero.level = 11
        campaign.location = "dungeon_entry"
        self.assertFalse(campaign._quest_eligible("archive"))
        campaign._move("dungeon_landing")
        self.assertIsNone(campaign.travel)
        campaign.location = "dungeon_landing"
        campaign._move("dungeon_entry")
        self.assertEqual(campaign.travel.destination, "dungeon_entry")

    def test_three_floors_generate_connected_plans_with_separate_stairs(self):
        first = fortress_plan(42, 1)
        self.assertNotEqual(first.paths, fortress_plan(42, 2).paths)
        for delve_id in range(1, 12):
            plan = fortress_plan(42, delve_id)
            for entry, *rooms in FORTRESS_FLOORS:
                self.assertEqual(len(rooms), 9)
                reached, pending = {entry}, [entry]
                while pending:
                    room = pending.pop()
                    for neighbor in set(plan.neighbors[room]).intersection(rooms) - reached:
                        reached.add(neighbor)
                        pending.append(neighbor)
                self.assertEqual(reached, {entry, *rooms})
            for a, b in FORTRESS_PORTALS[1:]:
                self.assertIn(b, plan.neighbors[a])
                self.assertIn(a, plan.neighbors[b])
                self.assertNotIn((a, b), plan.paths)

    def test_outleveled_room_gives_no_loot_xp_or_contract_pay(self):
        campaign = Campaign()
        hero = campaign.world.hero
        hero.level = 11
        campaign.location = "archive"
        campaign._start_combat("sporeling", 0)
        saved = json.loads(json.dumps(dump_campaign(campaign)))
        saved["world"]["combat"].pop("reward_level_cap")
        campaign = load_campaign(saved)
        world = campaign.world
        world.set_paused(False, 0)
        xp, gold = world.hero.xp, world.hero.gold
        fight = world.combat
        world.actors[fight.enemy_id].hp = 1
        fight.choices.update(hero="attack", **{fight.enemy_id: "defend"})
        start = len(world.events)
        world._resolve_round(0)
        for event in world.events[start:]:
            campaign._apply_combat_event(event, fight.enemy_id)
        self.assertFalse(campaign.loot)
        campaign.location = "pantry"
        chest = {"state": "closed"}
        campaign._open_chest(chest, 0)
        self.assertEqual(chest["state"], "open")
        self.assertFalse(campaign.loot)
        campaign._reward_quest(Quest(1, "archive", "objective_complete"))
        self.assertEqual((world.hero.xp, world.hero.gold), (xp, gold))

    def test_active_key_contract_recruits_instead_of_fighting_solo(self):
        campaign = Campaign()
        campaign.world.hero.level = 11
        campaign.local_goal = "fortress_bow"
        campaign.local_quests[campaign.local_goal] = "accepted"
        campaign.location = "watch_oak"
        self.assertTrue(campaign._local_work(0))
        self.assertIsNone(campaign.world.combat)
        self.assertEqual(campaign.travel.destination, "west_post")

    def test_autonomous_hero_assembles_key_and_clears_fortress_across_save(self):
        campaign = Campaign(42)
        hero = campaign.world.hero
        hero.level, hero.hp, hero.max_hp = 11, 100, 100
        resumed = False
        hunt_saved = False
        for tick in range(1, 55000):
            campaign.advance(tick * TICK_SECONDS)
            if not hunt_saved and sum(campaign.fortress_hunt_kills.values()) == 1:
                campaign = load_campaign(json.loads(json.dumps(dump_campaign(campaign))))
                campaign.world.set_paused(False, tick * TICK_SECONDS)
                self.assertEqual(sum(campaign.fortress_hunt_kills.values()), 1)
                hunt_saved = True
            if not resumed and campaign.travel and campaign.travel.destination == "fortress_foundry_entry":
                before = campaign.snapshot()
                campaign = load_campaign(json.loads(json.dumps(dump_campaign(campaign))))
                after = campaign.snapshot()
                self.assertEqual(after["travel"], before["travel"])
                self.assertEqual(after["known_map"], before["known_map"])
                self.assertEqual(after["fortress"]["cleared"], 1)
                campaign.world.set_paused(False, tick * TICK_SECONDS)
                resumed = True
            if campaign.fortress_progress == 3 and campaign.location in ("square", "guild_gate"):
                break

        self.assertTrue(resumed)
        self.assertTrue(hunt_saved)
        self.assertEqual(campaign.fortress_progress, 3)
        events = campaign.world.events
        parts = [event for event in events if event.kind == "local_quest_reward"
                 and event.details["target"] in FORTRESS_QUESTS]
        self.assertCountEqual([event.details["target"] for event in parts], FORTRESS_QUESTS.keys())
        self.assertEqual(len({event.actor_id for event in parts}), 5)
        first_delve = next(event for event in events if event.kind == "delve_started")
        self.assertEqual(first_delve.details["site"], "fortress")
        self.assertLess(parts[-1].seq, first_delve.seq)
        elapsed = (parts[-1].tick - next(e.tick for e in events if e.kind == "local_quest_accepted")) * TICK_SECONDS
        self.assertTrue(3600 <= elapsed <= 5400, elapsed)
        self.assertEqual(sum(campaign.fortress_hunt_kills.values()),
                         sum(len(quest.hunt_route) for quest in FORTRESS_QUESTS.values()) * HUNT_PACK_SIZE)
        effect = campaign.world.status_effects[FORTRESS_KEY_EFFECT]
        self.assertIsNone(effect.expires_tick)
        self.assertEqual(next(e.tick for e in events if e.kind == "status_applied"
                              and e.details["effect_id"] == FORTRESS_KEY_EFFECT), parts[-1].tick)
        self.assertEqual([event.details["floor"] for event in events if event.kind == "fortress_floor_cleared"],
                         [1, 2, 3])
        self.assertFalse(any(event.kind == "route_blocked" for event in events))
