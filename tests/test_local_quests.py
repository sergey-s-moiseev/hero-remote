import json
import unittest

from hero_remote.npc_brain import HOUR_TICKS
from hero_remote.campaign import MARKET_NPCS, NPCS, Campaign, Travel
from hero_remote.campaign_map import POSITIONS, next_hop, travel_path
from hero_remote.local_quests import CIVIC_QUESTS, LOCAL_QUESTS, NPC_COMMISSIONS, REPEATABLE_QUESTS
from hero_remote.store import dump_campaign, load_campaign
from hero_remote.world import TICK_SECONDS


class LocalQuestsTest(unittest.TestCase):
    def test_every_named_npc_can_offer_and_reward_a_level_matched_commission(self):
        templates = {}
        for key, quest in REPEATABLE_QUESTS.items():
            templates.setdefault(quest.giver, []).append(key)
        self.assertEqual(set(templates), NPCS.keys() - MARKET_NPCS.keys())
        for giver, keys in templates.items():
            with self.subTest(giver=giver):
                self.assertGreaterEqual(len(keys), 2)
                campaign = Campaign(42)
                campaign.world.tick = 4 * HOUR_TICKS  # 09:00
                campaign.world.hero.level = 10
                previous = keys[0]
                campaign.commission_history = [previous, *(options[0] for actor, options in templates.items()
                                                           if actor != giver)]
                self.assertTrue(campaign._post_local_commission())
                offer, = campaign._quest_log()
                key = offer["template"]
                definition = REPEATABLE_QUESTS[key]
                office = NPCS[giver][1]
                self.assertIn(key, keys)
                self.assertNotEqual(key, previous)
                self.assertEqual((definition.office, offer["level"]), (office, 10))
                self.assertEqual(campaign.world.events[-1].actor_id, giver)
                campaign.location = office
                campaign.local_goal = key
                self.assertTrue(campaign._local_work(0))
                self.assertEqual(campaign.world.events[-1].actor_id, giver)
                for step in definition.evidence or (None,):
                    destination = campaign._local_destination()
                    self.assertNotEqual(next_hop(campaign.location, destination), campaign.location)
                    self.assertEqual(destination, step.place if step else definition.destination)
                    campaign.location = destination
                    self.assertTrue(campaign._local_work(1))
                self.assertEqual(campaign.local_quests[key], "objective_complete")
                campaign.location = office
                self.assertTrue(campaign._local_work(2))
                reward = campaign.world.events[-1]
                self.assertEqual((reward.actor_id, reward.details["giver"], reward.details["quest_id"]),
                                 ("hero", giver, offer["quest_id"]))
                self.assertEqual(campaign.local_quests[key], "rewarded")

    def test_harbor_manifest_goes_from_the_office_to_the_pier_and_back(self):
        campaign = Campaign(42)
        campaign.world.tick = 4 * HOUR_TICKS  # 09:00
        campaign.world.hero.level = 12
        campaign.location = "trade_port"
        key = "salt_manifest"
        campaign._record_local_clue(key)
        campaign.local_goal = key
        self.assertTrue(campaign._local_work(0))
        self.assertEqual(campaign._local_destination(), "sea_pier")
        campaign.location = "sea_pier"
        self.assertTrue(campaign._local_work(1))
        spoken = campaign.world.events[-1]
        self.assertEqual(spoken.kind, "dock_manifest")
        self.assertEqual(campaign._dialogue_line(spoken)["npc"], "dockworker")
        campaign = load_campaign(json.loads(json.dumps(dump_campaign(campaign))))
        self.assertEqual(campaign._local_destination(), "trade_port")
        campaign.location = "trade_port"
        self.assertTrue(campaign._local_work(2))
        self.assertTrue(campaign._local_work(3))
        self.assertEqual(campaign.local_quests[key], "rewarded")
        self.assertEqual(campaign.world.events[-1].details["giver"], "harbor_master")

    def test_high_level_civic_offer_replaces_old_board_job_and_survives_leveling(self):
        campaign = Campaign(42)
        campaign.world.tick = 4 * HOUR_TICKS  # 09:00
        campaign.completed_quests = 1
        campaign.location = "town_hall"
        campaign.world.hero.level = 28
        campaign._record_local_clue("market_weights")
        campaign.local_goal = "market_weights"
        self.assertTrue(campaign._local_work(0))
        key = campaign.local_goal
        self.assertNotEqual(key, "market_weights")
        self.assertNotIn("market_weights", campaign.local_quests)
        quest, = campaign._quest_log()
        self.assertEqual(quest["level"], 28)
        self.assertGreaterEqual(len(CIVIC_QUESTS[key].evidence), 2)
        self.assertEqual(campaign.local_quests[key], "accepted")

        restored = load_campaign(json.loads(json.dumps(dump_campaign(campaign))))
        restored.world.hero.level = 32
        for step in CIVIC_QUESTS[key].evidence:
            restored.location = step.place
            self.assertTrue(restored._local_work(1))
        restored.location = "town_hall"
        self.assertTrue(restored._local_work(2))
        self.assertEqual(restored.quest_history[-1].level, 28)
        self.assertEqual(restored.world.events[-1].details["xp"], quest["xp"])

    def test_discovery_skips_a_low_level_quest(self):
        campaign = Campaign()
        campaign.completed_quests = 1
        campaign.world.hero.level = 7
        campaign.location = "quarry_upper"
        campaign._discover_local_evidence()
        self.assertNotIn("quarry_log", campaign.local_quests)

    def test_board_quest_visits_two_locations_and_keeps_its_id_and_evidence(self):
        campaign = Campaign(42)
        campaign.world.hero.level = 3
        campaign.location = "town_hall"
        key = "ferry_manifest"
        campaign._record_local_clue(key)
        campaign.local_goal = key
        quest_id = campaign._quest_log()[0]["quest_id"]

        self.assertTrue(campaign._local_work(0))
        self.assertEqual(campaign._local_destination(), "market")
        campaign.location = "market"
        self.assertTrue(campaign._local_work(1))
        self.assertEqual(campaign.local_quests[key], "accepted")
        self.assertEqual(campaign._local_destination(), "ferry")

        campaign = load_campaign(json.loads(json.dumps(dump_campaign(campaign))))
        quest, = campaign._quest_log()
        self.assertEqual(quest["quest_id"], quest_id)
        self.assertEqual(quest["source"], "board")
        self.assertEqual(len(quest["evidence"]), 1)
        self.assertEqual(campaign._local_destination(), "ferry")
        campaign.location = "ferry"
        self.assertTrue(campaign._local_work(2))
        self.assertEqual(campaign.local_quests[key], "objective_complete")
        campaign.location = "town_hall"
        self.assertTrue(campaign._local_work(3))
        self.assertEqual(campaign.local_quests[key], "rewarded")
        self.assertEqual(campaign.quest_history[-1].quest_id, quest_id)
        events = [event for event in campaign.world.events if event.details.get("target") == key]
        self.assertTrue(all(event.details["quest_id"] == quest_id for event in events))

    def test_quarry_discovery_before_acceptance_can_be_reported_once(self):
        campaign = Campaign(42)
        campaign.world.hero.level = 3
        campaign.completed_quests = 1
        campaign._record_local_clue("quarry_log")
        self.assertEqual(campaign._quest_log()[0]["source"], "encounter")
        campaign.travel = Travel("quarry", "quarry_upper", 0, 0)
        campaign._arrive()
        self.assertEqual(campaign.local_quests["quarry_log"], "objective_complete")
        self.assertEqual(campaign._local_destination(), "quarry_office")

        campaign = load_campaign(json.loads(json.dumps(dump_campaign(campaign))))
        campaign._discover_local_evidence()
        quest, = campaign._quest_log()
        self.assertEqual(quest["source"], "discovery")
        self.assertEqual(len(quest["evidence"]), 1)
        campaign.location = "quarry_office"
        self.assertTrue(campaign._local_work(1))
        events = [event.kind for event in campaign.world.events if event.details.get("target") == "quarry_log"]
        self.assertEqual(events, ["local_quest_clue", "local_quest_evidence",
                                  "local_quest_objective", "local_quest_reward"])

    def test_ford_encounter_requires_survey_and_report_before_the_shortcut(self):
        campaign = Campaign(42)
        campaign.world.hero.level = 3
        key = "ford_sign"
        campaign.location = "ferry"
        campaign._record_local_clue(key)
        campaign.local_goal = key
        self.assertTrue(campaign._local_work(0))
        self.assertEqual(campaign.local_quests[key], "accepted")
        self.assertEqual(campaign._quest_log()[0]["source"], "encounter")
        self.assertFalse(campaign.snapshot()["known_map"]["opened_routes"])

        campaign.location = "ford"
        self.assertTrue(campaign._local_work(1))
        self.assertEqual(campaign.local_quests[key], "objective_complete")
        self.assertFalse(campaign.snapshot()["known_map"]["opened_routes"])
        campaign.location = "ferry"
        self.assertTrue(campaign._local_work(2))
        self.assertTrue(campaign.snapshot()["known_map"]["opened_routes"])

    def test_autonomous_hero_completes_both_local_quests_after_restoring_a_plan(self):
        campaign = Campaign(42)
        restored = False
        for tick in range(1, 6000):
            campaign.advance(tick * TICK_SECONDS)
            if not restored and campaign.travel and campaign.travel.journey and campaign.local_goal:
                goal = campaign.local_goal
                destination = campaign.snapshot()["goal_destination"]
                campaign = load_campaign(json.loads(json.dumps(dump_campaign(campaign))))
                campaign.world.set_paused(False, tick * TICK_SECONDS)
                self.assertEqual(campaign.local_goal, goal)
                self.assertEqual(campaign.snapshot()["goal_destination"], destination)
                restored = True
            if restored and all(campaign.local_quests.get(key) == "rewarded" for key in LOCAL_QUESTS):
                break

        self.assertTrue(restored)
        self.assertEqual({key: campaign.local_quests[key] for key in LOCAL_QUESTS},
                         dict.fromkeys(LOCAL_QUESTS, "rewarded"))
        rewards = [event for event in campaign.world.events
                   if event.kind == "local_quest_reward" and event.details["target"] in LOCAL_QUESTS]
        self.assertTrue(all(event.actor_id == "hero" for event in rewards))
        self.assertCountEqual([(event.details["giver"], event.details["target"]) for event in rewards],
                              [(quest.giver, key) for key, quest in LOCAL_QUESTS.items()])

    def test_autonomous_local_work_rotates_after_restoring_an_outing(self):
        campaign = Campaign(42)
        restored = False
        rewards = []
        coast = {"ferryman", "quarry_master", "harbor_master", "dockworker"}
        for tick in range(1, 60000):
            campaign.advance(tick * TICK_SECONDS)
            goal = campaign.local_goal
            if (not restored and goal in NPC_COMMISSIONS and campaign.travel
                    and campaign.local_quests[goal] == "objective_complete"):
                quest_id = campaign._local_quest_id(goal)
                campaign = load_campaign(json.loads(json.dumps(dump_campaign(campaign))))
                campaign.world.set_paused(False, tick * TICK_SECONDS)
                self.assertEqual(campaign.snapshot()["goal_destination"], NPC_COMMISSIONS[goal].office)
                self.assertEqual(campaign._local_quest_id(goal), quest_id)
                restored = True
            if campaign.commission_cursor > len(rewards):
                reward = next(event for event in reversed(campaign.world.events)
                              if event.kind == "local_quest_reward" and event.details["target"] in REPEATABLE_QUESTS)
                rewards.append(reward)
            if len(rewards) >= 9 and coast.issubset({event.details["giver"] for event in rewards}):
                break
        self.assertTrue(restored)
        self.assertGreaterEqual(len(rewards), 9)
        self.assertGreaterEqual(len({event.details["giver"] for event in rewards}), 7)
        self.assertTrue(coast.issubset({event.details["giver"] for event in rewards}))
        self.assertEqual(len({event.details["quest_id"] for event in rewards}), len(rewards))

    def test_old_board_save_keeps_the_commission_id_and_moves_on_to_another_giver(self):
        campaign = Campaign(42)
        campaign.world.tick = 4 * HOUR_TICKS  # 09:00
        key = "market_weights"
        campaign.world.hero.level = 10
        campaign.location = "town_hall"
        campaign._record_local_clue(key, level=9)
        campaign.local_quests[key] = "objective_complete"
        campaign.local_goal = key
        payload = dump_campaign(campaign)
        del payload["commission_cursor"], payload["commission_history"]
        payload["civic_cursor"] = 17
        campaign = load_campaign(json.loads(json.dumps(payload)))
        self.assertEqual(campaign._local_quest_id(key), "market_weights:17")
        self.assertTrue(campaign._local_work(0))
        self.assertTrue(campaign._post_local_commission())
        offered = next(quest for quest in campaign._quest_log() if quest["status"] == "available")
        self.assertEqual(offered["level"], 10)
        self.assertEqual(NPC_COMMISSIONS[offered["template"]].giver, "ferryman")

    def test_shortcut_opens_after_turn_in_and_survives_loading_during_crossing(self):
        campaign = Campaign()
        ferry, ford = LOCAL_QUESTS["ford_sign"].unlock
        self.assertFalse(campaign.snapshot()["known_map"]["opened_routes"])
        campaign.location = ferry
        campaign.local_quests["ford_sign"] = "rewarded"
        campaign._move(ford)
        self.assertEqual(campaign.travel.destination, ford)
        restored = load_campaign(json.loads(json.dumps(dump_campaign(campaign))))
        path = restored.snapshot()["travel"]["path"]
        self.assertEqual(path, travel_path(ferry, ford))
        self.assertEqual(path[-1], POSITIONS[ford])
        self.assertEqual(restored.snapshot()["known_map"]["opened_routes"][0]["path"], path)
