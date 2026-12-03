import unittest
from unittest.mock import patch

from hero_remote.npc_brain import HOUR_TICKS
from hero_remote.campaign import ADVENTURERS, Campaign, Quest
from hero_remote.decisions import decision_options
from hero_remote.inventory import count, remove
from hero_remote.solo_adventures import independent_campaign
from hero_remote.store import dump_campaign, load_campaign


def choose_action(observation, action):
    decision = next(option for option in decision_options(observation) if option.action_id == action)
    return decision, "student", None


class BehaviorTest(unittest.TestCase):
    def setUp(self):
        self.campaign = Campaign(42)

    def test_ferryman_issues_a_level_matched_commission_locally(self):
        campaign = self.campaign
        campaign.world.tick = 4 * HOUR_TICKS  # 09:00
        campaign.world.hero.level = 9
        campaign._remember_commission("market_weights")
        self.assertTrue(campaign._post_local_commission())
        event = campaign.world.events[-1]
        self.assertIn(event.details["target"], {"ferry_depth", "ferry_rope"})
        self.assertEqual(event.details["level"], 9)
        self.assertEqual(event.actor_id, "ferryman")

    def test_registrar_commissions_for_each_recipient_at_their_own_level(self):
        member = "party_klim"
        self.campaign.adventurer_stock[member]["level"] = 12
        solo = independent_campaign(self.campaign, member, ADVENTURERS[member])
        self.campaign.world.hero.level = 20
        for campaign, recipient in ((self.campaign, "hero"), (solo, member)):
            with self.subTest(recipient=recipient):
                campaign.completed_quests, campaign.guild_rank = 3, 2
                campaign.location = "guild_reception"
                campaign.quest = Quest(1, "archive", "available", 3)
                campaign.quest_cursor = 1
                campaign._guild_quest()
                self.assertEqual(campaign.quest.level, campaign.world.hero.level)
                self.assertTrue(campaign._quest_eligible(campaign.quest.template, campaign.quest.level))
                self.assertEqual(campaign.world.events[-1].actor_id, "guild_registrar")
                self.assertEqual(campaign.world.events[-1].details["recipient"], recipient)

    def test_guild_acceptance_uses_the_issued_level_and_includes_both_boundaries(self):
        campaign = self.campaign
        campaign.world.hero.level, campaign.guild_rank = 12, 2
        for index, (level, eligible) in enumerate(((None, False), (8, False), (9, True), (15, True), (16, False))):
            with self.subTest(level=level):
                campaign.quest = Quest(index, "archive", "available", level)
                campaign._accept_quest(campaign.quest)
                self.assertEqual(campaign.quest.status, "accepted" if eligible else "available")
        events = [event for event in campaign.world.events if event.kind == "quest_accepted"]
        self.assertEqual([event.details["level"] for event in events], [9, 15])

    def test_quest_deferral_keeps_an_alternative_available(self):
        campaign = self.campaign
        campaign.location = "guild_reception"
        campaign._guild_quest()
        first = campaign.quest.template
        with patch.object(campaign, "_learning_choose",
                          side_effect=lambda observation, *_args, **_kwargs: choose_action(observation, "defer_quest")):
            campaign._guild_quest()
        self.assertIsNone(campaign.quest)
        self.assertIn(f"deferred:{first}", campaign.occupancies)
        campaign._guild_quest()
        self.assertNotEqual(campaign.quest.template, first)
        campaign._guild_quest()
        self.assertEqual(campaign.quest.status, "accepted")

    def test_recruit_one_and_use_each_candidates_own_decision(self):
        campaign = self.campaign
        campaign.location = "guild_board"
        campaign.quest = Quest(3, "archive", "accepted")
        campaign.world.hero.trips = 2
        applicants = []

        def scripted(_campaign, observation, *_args, **_kwargs):
            if observation.situation == "join_party":
                applicants.append(observation)
                action = "decline_party" if len(applicants) == 1 else "join_party"
            else:
                action = "recruit_one"
            return choose_action(observation, action)

        with patch.object(Campaign, "_learning_choose", scripted):
            self.assertTrue(campaign._check_party())
        first, second = applicants
        self.assertNotEqual(first.actor_id, second.actor_id)
        self.assertEqual(second.traits, campaign.minds[second.actor_id].traits)
        self.assertEqual(campaign.party, [second.actor_id])

    def test_local_trade_buys_one_potion_in_the_same_call(self):
        campaign = self.campaign
        campaign.location = "tavern"
        campaign.npc_jobs["innkeeper"] = "work"
        campaign.world.hero.potions = 0
        remove(campaign.backpack, "potion")
        self.assertTrue(campaign._trade())
        self.assertEqual(count(campaign.backpack, "potion"), 1)
        self.assertEqual(campaign.world.hero.potions, 1)
        self.assertFalse(campaign._trade())

    def test_surface_route_uses_a_valid_alternate_without_waiting(self):
        campaign = self.campaign
        campaign.location = "field"
        campaign._behavior_now = 1
        road_ticks = None

        def choose_road(observation, *_args, **_kwargs):
            nonlocal road_ticks
            shortcut, road = (observation.facts["routes"][action] for action in observation.actions)
            self.assertLess(shortcut["ticks"], road["ticks"])
            self.assertGreater(shortcut["exposed_percent"], road["exposed_percent"])
            road_ticks = road["ticks"]
            return choose_action(observation, "familiar_route")

        with (patch.object(campaign, "_learning_ready", return_value=True),
              patch.object(campaign, "_learning_choose", side_effect=choose_road)):
            self.assertTrue(campaign._travel_towards("creek"))
        self.assertEqual(campaign.travel.destination, "creek")
        self.assertEqual(campaign.travel.end_tick - campaign.travel.start_tick, road_ticks)
        self.assertEqual(campaign.world.events[-2].details["source"], "student")

    def test_cold_surface_route_starts_without_waiting(self):
        campaign = self.campaign
        campaign.location = "field"
        self.assertTrue(campaign._travel_towards("creek"))
        self.assertEqual(campaign.travel.destination, "creek")

    def test_obvious_surface_route_and_ordinary_fork_are_local(self):
        campaign = self.campaign
        campaign.location = "charcoal_camp"
        self.assertTrue(campaign._travel_towards("trade_port"))
        campaign.travel = None
        campaign.location = "tavern"
        campaign._choose_route("market", "square", "trip-0")
        self.assertIn(campaign.travel.destination, {"market", "square"})

    def test_cold_prayer_begins_when_prana_is_low(self):
        campaign = self.campaign
        campaign.location = "temple"
        campaign.world.prana = 20
        campaign.advance(.25)
        self.assertGreater(campaign.world.prana, 20)

    def test_student_can_skip_an_optional_prayer(self):
        campaign = self.campaign
        campaign.location = "temple"
        campaign.world.prana = 20
        with (patch.object(campaign, "_learning_ready", return_value=True),
              patch.object(campaign, "_learning_choose", side_effect=lambda observation, *_args, **_kwargs:
                           choose_action(observation, "skip_prayer"))):
            campaign.advance(.25)
        self.assertIn("prayer_skipped", campaign.occupancies)
        self.assertEqual(campaign.world.prana, 20)

    def test_tavern_break_charges_once_across_save_and_resume(self):
        campaign = self.campaign
        campaign.world.tick = 4 * HOUR_TICKS  # 09:00
        campaign.location = "tavern"
        campaign.completed_quests = 1
        campaign.world.hero.trips = campaign.next_pastime_trip
        with patch.object(campaign, "_learning_choose",
                          side_effect=lambda observation, *_args, **_kwargs: choose_action(observation, "tavern_drink")):
            self.assertTrue(campaign._consider_pastime())
        self.assertEqual(campaign.world.hero.gold, 18)
        self.assertEqual(campaign.snapshot()["conversation"]["npc"], "tavern_server")
        restored = load_campaign(dump_campaign(campaign))
        self.assertTrue(restored._run_pastime(2))
        self.assertEqual(restored.world.hero.gold, 18)
        self.assertEqual(sum(event.kind == "tavern_drink" for event in restored.world.events), 1)

    def test_hunt_starts_combat_by_the_creek(self):
        campaign = self.campaign
        campaign.location = "creek"
        campaign.pastime = {"action": "hunt_creek", "target": "creek", "until": 0}
        campaign.advance(.25)
        self.assertTrue(campaign.world.combat.enemy_id.startswith("rat"))
        self.assertIn("creek", {enemy["location"] for enemy in campaign.snapshot()["encounters"]})

    def test_guild_chat_uses_a_free_tablemate(self):
        campaign = self.campaign
        campaign.location = "guild_board"
        campaign.party = ["party_klim"]
        campaign.learning.enabled = False
        campaign.pastime = {"action": "guild_chat", "target": "guild_board", "until": 0}
        self.assertTrue(campaign._run_pastime(1))
        snapshot = campaign.snapshot()
        self.assertEqual(snapshot["pastime"]["speaker_id"], "party_vara")
        self.assertEqual(snapshot["conversation"]["speaker"], "Варя")
        self.assertEqual(snapshot["pastime"]["until"] - snapshot["tick"], 24)
