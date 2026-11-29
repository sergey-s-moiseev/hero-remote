from concurrent.futures import Future
import unittest

from hero_remote.campaign import ADVENTURERS, Campaign, Quest
from hero_remote.decisions import Decision, decision_options
from hero_remote.inventory import count, remove
from hero_remote.routing import RouteResult
from hero_remote.solo_adventures import independent_campaign
from hero_remote.store import dump_campaign, load_campaign


class BehaviorProvider:
    def __init__(self):
        self.calls = []

    def try_submit(self, world_id, observation, deadline):
        future = Future()
        future.set_running_or_notify_cancel()
        self.calls.append((observation, future))
        return future

    def reply(self, action, provider="jev"):
        observation, future = self.calls[-1]
        choice = next((option for option in decision_options(observation) if option.action_id == action),
                      Decision(action, "invalid"))
        future.set_result(RouteResult(choice, provider, (), "ok"))


class BehaviorTest(unittest.TestCase):
    def setUp(self):
        self.campaign = Campaign(42)
        self.provider = BehaviorProvider()
        self.campaign.attach_behavior_provider(self.provider, "test")
        self.campaign._behavior_now = 1

    def test_ferryman_chooses_from_her_own_level_matched_commissions(self):
        campaign = self.campaign
        campaign.world.hero.level = 9
        campaign._remember_commission("market_weights")
        self.assertFalse(campaign._post_local_commission())
        observation, _ = self.provider.calls[-1]
        self.assertEqual(observation.actor_id, "ferryman")
        contracts = observation.facts["contracts"]
        self.assertEqual({(item["target"], item["level"]) for item in contracts.values()},
                         {("ferry_depth", 9), ("ferry_rope", 9)})
        action = observation.actions[-1]
        self.provider.reply(action)
        self.assertTrue(campaign._post_local_commission())
        self.assertEqual(campaign.world.events[-1].details["target"], contracts[action]["target"])
        self.assertEqual(campaign.world.events[-1].actor_id, "ferryman")

    def test_registrar_commissions_for_each_recipient_at_their_own_level(self):
        member = "party_klim"
        self.campaign.adventurer_stock[member]["level"] = 12
        solo = independent_campaign(self.campaign, member, ADVENTURERS[member])
        self.campaign.world.hero.level = 20
        for campaign, recipient in ((self.campaign, "hero"), (solo, member)):
            campaign.completed_quests, campaign.guild_rank = 3, 2
            campaign.location = "guild_reception"
            campaign._behavior_now = 1
            # An old offer outside the permitted window must be replaced before acceptance.
            campaign.quest = Quest(1, "archive", "available", 3)
            campaign.quest_cursor = 1
            campaign._guild_quest()
            observation, _ = self.provider.calls[-1]
            self.assertEqual(observation.actor_id, "guild_registrar")
            self.assertEqual(observation.facts["recipient"], recipient)
            level = campaign.world.hero.level
            self.assertEqual(observation.facts["recipient_level"], level)
            contracts = observation.facts["contracts"]
            self.assertTrue(all(contract["level"] == level for contract in contracts.values()))
            if recipient == member:
                self.assertFalse(any(contract["group_required"] for contract in contracts.values()))
            action = observation.actions[-1]
            self.provider.reply(action, provider="deepseek")
            campaign._guild_quest()
            self.assertEqual(campaign.quest.template, contracts[action]["target"])
            self.assertEqual(campaign.quest.level, level)
            self.assertEqual(campaign.world.events[-2].details["source"], "deepseek")
            self.assertEqual(campaign.world.events[-1].details["recipient"], recipient)

    def test_guild_acceptance_uses_the_issued_level_and_includes_both_boundaries(self):
        campaign = self.campaign
        campaign.world.hero.level, campaign.guild_rank = 12, 2
        for index, (level, eligible) in enumerate(((None, False), (8, False), (9, True), (15, True), (16, False))):
            with self.subTest(level=level):
                campaign.quest = Quest(index, "archive", "available", level)
                campaign._accept_quest(campaign.quest)
                if eligible:
                    observation, _ = self.provider.calls[-1]
                    self.assertEqual(observation.facts["level"], level)
                    self.provider.reply("accept_quest")
                    campaign._accept_quest(campaign.quest)
                self.assertEqual(campaign.quest.status, "accepted" if eligible else "available")
        self.assertEqual(len(self.provider.calls), 2)

    def test_quest_deferral_keeps_an_alternative_available(self):
        campaign = self.campaign
        campaign.location = "guild_reception"
        campaign._guild_quest()
        first = campaign.quest.template
        campaign._guild_quest()
        self.assertEqual(campaign.quest.status, "available")
        self.provider.reply("defer_quest")
        campaign._guild_quest()
        self.assertIsNone(campaign.quest)
        campaign._guild_quest()
        self.assertNotEqual(campaign.quest.template, first)
        campaign._guild_quest()
        self.assertEqual(campaign.quest.status, "accepted")
        self.assertEqual(len(self.provider.calls), 1)

    def test_recruit_one_and_use_each_candidates_own_decision(self):
        campaign = self.campaign
        campaign.location = "guild_board"
        campaign.quest = Quest(3, "archive", "accepted")
        campaign.world.hero.trips = 2
        self.assertTrue(campaign._check_party())
        self.provider.reply("recruit_one")
        self.assertTrue(campaign._check_party())
        first = self.provider.calls[-1][0]
        self.provider.reply("decline_party")
        self.assertTrue(campaign._check_party())
        second = self.provider.calls[-1][0]
        self.assertNotEqual(first.actor_id, second.actor_id)
        self.assertEqual(second.traits, campaign.minds[second.actor_id].traits)
        self.provider.reply("join_party")
        self.assertTrue(campaign._check_party())
        self.assertEqual(campaign.party, [second.actor_id])
        self.assertEqual(len(self.provider.calls), 3)

    def test_late_trade_choice_uses_local_purchase_once(self):
        campaign = self.campaign
        campaign.location = "tavern"
        campaign.world.hero.potions = 0
        remove(campaign.backpack, "potion")
        self.assertTrue(campaign._trade())
        self.assertEqual(count(campaign.backpack, "potion"), 0)
        self.provider.reply("keep_gold")
        campaign._behavior_now = 4
        self.assertTrue(campaign._trade())
        self.assertEqual(count(campaign.backpack, "potion"), 1)
        self.assertEqual(campaign.world.hero.potions, 1)
        self.assertFalse(campaign._trade())

    def test_surface_route_uses_jev_only_for_a_valid_tradeoff(self):
        campaign = self.campaign
        campaign.location = "field"
        self.assertTrue(campaign._travel_towards("creek"))
        self.assertIsNone(campaign.travel)
        self.assertTrue(campaign._travel_towards("creek"))
        self.assertEqual(len(self.provider.calls), 1)
        observation, _ = self.provider.calls[0]
        shortcut, road = (observation.facts["routes"][action] for action in observation.actions)
        self.assertLess(shortcut["ticks"], road["ticks"])
        self.assertGreater(shortcut["exposed_percent"], road["exposed_percent"])
        self.provider.reply("familiar_route")
        self.assertTrue(campaign._travel_towards("creek"))
        self.assertEqual(campaign.travel.destination, "creek")
        self.assertEqual(campaign.travel.end_tick - campaign.travel.start_tick, road["ticks"])
        decision = campaign.world.events[-2]
        self.assertEqual(decision.details["source"], "jev")

    def test_surface_route_recovers_from_deadline_or_invalid_reply(self):
        for failure in ("deadline", "invalid"):
            with self.subTest(failure=failure):
                campaign = Campaign(42)
                provider = BehaviorProvider()
                campaign.attach_behavior_provider(provider, failure)
                campaign.location = "field"
                campaign._behavior_now = 1
                self.assertTrue(campaign._travel_towards("creek"))
                if failure == "invalid":
                    provider.reply("teleport")
                else:
                    campaign._behavior_now = 4
                self.assertTrue(campaign._travel_towards("creek"))
                self.assertEqual(campaign.travel.destination, "creek")
                self.assertEqual(len(provider.calls), 1)
                self.assertEqual(campaign.world.events[-2].details["source"], "local")

    def test_obvious_surface_route_and_ordinary_fork_are_local(self):
        campaign = self.campaign
        campaign.location = "charcoal_camp"
        self.assertTrue(campaign._travel_towards("trade_port"))
        self.assertEqual(campaign.travel.destination, "trade_port")
        campaign.travel = None
        campaign.location = "tavern"
        campaign._choose_route("market", "square", "trip-0")
        self.assertIn(campaign.travel.destination, {"market", "square"})
        self.assertEqual(self.provider.calls, [])

    def test_jev_can_skip_prayer_for_this_trip(self):
        campaign = self.campaign
        campaign.location = "temple"
        campaign.world.prana = 20
        campaign.advance(.25)
        self.assertEqual(campaign.world.prana, 20)
        self.provider.reply("skip_prayer")
        campaign.advance(.50)
        self.assertIn("prayer_skipped", campaign.occupancies)
        self.assertEqual(campaign.world.prana, 20)

    def test_tavern_break_charges_once_across_save_and_resume(self):
        campaign = self.campaign
        campaign.location = "tavern"
        campaign.completed_quests = 1
        campaign.world.hero.trips = campaign.next_pastime_trip
        self.assertTrue(campaign._consider_pastime())
        self.provider.reply("tavern_drink")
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
        campaign.pastime = {"action": "guild_chat", "target": "guild_board", "until": 0}
        self.assertTrue(campaign._run_pastime(1))
        snapshot = campaign.snapshot()
        self.assertEqual(snapshot["pastime"]["speaker_id"], "party_vara")
        self.assertEqual(snapshot["conversation"]["speaker"], "Варя")
        self.assertEqual(snapshot["pastime"]["until"] - snapshot["tick"], 24)
