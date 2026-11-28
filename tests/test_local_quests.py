import json
import unittest

from hero_remote.campaign import Campaign
from hero_remote.campaign_map import POSITIONS, travel_path
from hero_remote.local_quests import CIVIC_QUESTS, LOCAL_QUESTS
from hero_remote.store import dump_campaign, load_campaign
from hero_remote.world import TICK_SECONDS


class LocalQuestsTest(unittest.TestCase):
    def test_autonomous_hero_completes_both_local_quests_after_restoring_a_plan(self):
        campaign = Campaign(42)
        restored = False
        for tick in range(1, 6000):
            campaign.advance(tick * TICK_SECONDS)
            if not restored and campaign.travel and campaign.local_goal and campaign.location == "crossroads":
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
        self.assertCountEqual([(event.actor_id, event.details["target"]) for event in rewards],
                              [(quest.giver, key) for key, quest in LOCAL_QUESTS.items()])

    def test_civic_board_rotates_after_a_saved_outing_and_keeps_offering_work(self):
        campaign = Campaign(42)
        restored = False
        for tick in range(1, 45000):
            campaign.advance(tick * TICK_SECONDS)
            if (not restored and campaign.local_goal == "ferry_manifest" and campaign.travel
                    and campaign.local_quests["ferry_manifest"] == "objective_complete"):
                campaign = load_campaign(json.loads(json.dumps(dump_campaign(campaign))))
                campaign.world.set_paused(False, tick * TICK_SECONDS)
                self.assertEqual(campaign.snapshot()["goal_destination"], "town_hall")
                restored = True
            if campaign.civic_cursor == 4:
                break
        self.assertTrue(restored)
        rewards = [event.details["target"] for event in campaign.world.events
                   if event.kind == "local_quest_reward" and event.details["target"] in CIVIC_QUESTS]
        self.assertEqual(rewards, ["market_weights", "ferry_manifest", "quarry_markers", "market_weights"])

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
