import json
import unittest

from hero_remote.campaign import Campaign, Quest
from hero_remote.store import dump_campaign, load_campaign
from hero_remote.world import HEALING_COOLDOWN_TICKS, TICK_SECONDS


class TavernTest(unittest.TestCase):
    def test_paid_rest_starts_upstairs_and_recovers_health(self):
        campaign = Campaign()
        campaign.location = "tavern"
        hero = campaign.world.hero
        hero.hp = 40
        campaign.advance(TICK_SECONDS)
        snapshot = campaign.snapshot()
        self.assertIsNone(snapshot["travel"])
        conversation = snapshot["conversation"]
        self.assertEqual(conversation["npc"], "innkeeper")
        self.assertEqual(conversation["location"], "tavern")
        campaign = load_campaign(json.loads(json.dumps(dump_campaign(campaign))))
        campaign.world.set_paused(False, TICK_SECONDS)
        hero = campaign.world.hero
        campaign.finished_dialogue = conversation["seq"]
        campaign.advance(2 * TICK_SECONDS)
        travel = campaign.snapshot()["travel"]
        self.assertEqual(travel["destination"], "tavern_upper")
        self.assertEqual(travel["heights"][0], 0)
        self.assertGreater(travel["heights"][-1], 2)
        self.assertEqual(hero.gold, 20)
        for tick in range(3, travel["end_tick"] + 2):
            campaign.advance(tick * TICK_SECONDS)
        self.assertEqual(campaign.location, "tavern_upper")
        self.assertEqual(hero.gold, 15)
        snapshot = campaign.snapshot()
        self.assertIsNone(snapshot["conversation"])
        innkeeper = next(npc for npc in snapshot["npcs"] if npc["id"] == "innkeeper")
        self.assertEqual(innkeeper["location"], "tavern")
        for tick in range(campaign.world.tick + 1, campaign.rest_until + 1):
            campaign.advance(tick * TICK_SECONDS)
        self.assertEqual(hero.hp, 55)
        self.assertEqual(campaign.world.events[-1].details["healed"], 15)

    def test_paid_rest_at_almost_full_health_only_restores_missing_hp(self):
        campaign = Campaign()
        campaign.location = "tavern_upper"
        campaign.world.hero.hp = 95
        campaign.rest_until = campaign.world.tick = 1
        campaign.rest_paid = 5
        campaign._check_rest()
        self.assertEqual(campaign.world.hero.hp, 100)
        self.assertEqual(campaign.world.events[-1].details["healed"], 5)

    def test_legacy_temple_rest_turns_into_prayer_at_full_prana(self):
        campaign = Campaign()
        campaign.location = "temple"
        campaign.world.hero.hp = 30
        campaign.world.hero.max_hp = 105
        campaign.rest_until = 200
        restored = load_campaign(dump_campaign(campaign))
        self.assertEqual(restored.rest_until, 0)
        restored.world.set_paused(False, 0)
        restored.advance(TICK_SECONDS)
        self.assertEqual(restored.world.hero.hp, 40)
        self.assertEqual(restored.world.prana, 100)
        self.assertEqual(restored.world.events[-1].kind, "prayer")
        restored.advance(2 * TICK_SECONDS)
        self.assertEqual(restored.world.hero.hp, 40)

    def test_prayer_and_paid_rest_share_a_cooldown_across_save_and_pause(self):
        campaign = Campaign()
        campaign.location = "temple"
        world = campaign.world
        world.hero.hp = 40
        campaign._pray()
        self.assertEqual(world.hero.hp, 50)
        restored = load_campaign(dump_campaign(campaign))
        world = restored.world
        world.advance(600)
        self.assertEqual(world.tick, 0)
        self.assertEqual(world.healing_ready_tick, HEALING_COOLDOWN_TICKS)
        restored.location = "tavern_upper"
        self.assertFalse(restored._rest())
        self.assertFalse(world.drink_potion(world.hero))
        self.assertEqual(world.hero.potions, 1)
        self.assertEqual(world.hero.gold, 20)
        world.set_paused(False, 600)
        world.tick = world.healing_ready_tick - 1
        self.assertFalse(restored._rest())
        world.advance(600 + TICK_SECONDS)
        self.assertTrue(restored._rest())
        self.assertEqual(world.hero.gold, 15)

    def test_common_room_can_offer_contract_or_scuffle(self):
        outcomes = set()
        for seed in range(24):
            campaign = Campaign(seed)
            campaign.location = "tavern"
            hp = campaign.world.hero.hp
            if campaign._tavern_story():
                event = campaign.world.events[-1]
                outcomes.add(event.kind)
                self.assertEqual(event.details["location"], "tavern")
                if event.kind == "tavern_scuffle":
                    self.assertLess(campaign.world.hero.hp, hp)
                elif event.kind == "quest_accepted":
                    self.assertEqual(campaign.quest.status, "accepted")
                self.assertFalse(campaign._tavern_story())
        self.assertEqual(outcomes, {"quest_accepted", "tavern_scuffle"})


    def test_tavern_contract_waits_for_current_contract_and_survives_save(self):
        for seed in range(24):
            campaign = Campaign(seed)
            campaign.location = "tavern"
            campaign.world.hero.level = 5
            campaign.guild_rank = 2
            campaign.quest = Quest(1, "boss_room", "accepted", 5)
            campaign.quest_cursor = 1
            campaign._tavern_story()
            if campaign.tavern_quest:
                break
        self.assertIsNotNone(campaign.tavern_quest)
        saved = load_campaign(json.loads(json.dumps(dump_campaign(campaign))))
        self.assertEqual(saved.quest.template, "boss_room")
        pending = saved.tavern_quest
        saved.quest.status = "rewarded"
        saved._guild_quest()
        self.assertEqual(saved.quest, pending)
        self.assertIsNone(saved.tavern_quest)
