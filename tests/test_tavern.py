import json
import unittest
from dataclasses import replace

from hero_remote.campaign import Campaign, Quest
from hero_remote.campaign_map import ARRIVALS, POSITIONS, tavern_stair_route
from hero_remote.npc_brain import HOUR_TICKS
from hero_remote.store import dump_campaign, load_campaign
from hero_remote.terrain import TAVERN_LAYOUT
from hero_remote.world import DAY_CYCLE_TICKS, DAYLIGHT_TICKS, HEALING_COOLDOWN_TICKS, TICK_SECONDS


class TavernTest(unittest.TestCase):
    def test_aventurers_go_to_the_tavern_and_pay_for_a_bed_at_night(self):
        campaign = Campaign()
        campaign.world.tick = DAYLIGHT_TICKS
        for tick in range(1, 450):
            campaign.advance(tick * TICK_SECONDS)
        booked = [event.details for solo in campaign.solo_worlds.values() for event in solo.world.events
                  if event.kind == "rest_started"]
        self.assertTrue(booked)
        self.assertTrue(all(entry["cost"] == 5 and entry["bed"] in range(5) for entry in booked))

    def test_private_stairs_follow_the_landing_and_bedroom_door_in_both_directions(self):
        path, heights = tavern_stair_route("tavern")
        tx, tz = POSITIONS["tavern"]
        landmarks = tuple((round(x - tx, 4), height, round(z - tz, 4)) for (x, z), height in zip(path, heights))
        for key in ("stair_foot", "stair_top", "bed_door", "bed_approach"):
            self.assertIn(TAVERN_LAYOUT[key], landmarks)
        self.assertEqual(path[0], ARRIVALS["tavern"])
        self.assertEqual(path[-1], ARRIVALS["tavern_upper"])
        self.assertEqual(tavern_stair_route("tavern_upper"), (path[::-1], heights[::-1]))

        campaign = Campaign()
        campaign.location = "tavern"
        campaign._move("tavern_upper")
        campaign.travel = replace(campaign.travel, approach=((0, 0), (1, 1)))
        travel = campaign.snapshot()["travel"]
        self.assertEqual((travel["path"], travel["heights"]), (path, heights))

    def test_paid_rest_starts_upstairs_and_recovers_health(self):
        campaign = Campaign()
        campaign.location = "tavern"
        campaign.world.tick = DAYLIGHT_TICKS
        campaign.npc_jobs["innkeeper"] = "work"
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
        for tick in range(3, travel["end_tick"] - DAYLIGHT_TICKS + 2):
            campaign.advance(tick * TICK_SECONDS)
        self.assertEqual(campaign.location, "tavern_upper")
        self.assertEqual(hero.gold, 15)
        snapshot = campaign.snapshot()
        self.assertIsNone(snapshot["conversation"])
        innkeeper = next(npc for npc in snapshot["npcs"] if npc["id"] == "innkeeper")
        self.assertEqual((innkeeper["routine"], innkeeper["location"]), ("work", "tavern"))
        for tick in range(campaign.world.tick + 1, campaign.rest_until + 1):
            campaign.advance(tick * TICK_SECONDS)
        self.assertEqual(hero.hp, 58)
        self.assertEqual(campaign.world.events[-1].details["healed"], 15)

    def test_daytime_recovery_uses_potion_hospital_and_prayer(self):
        campaign = Campaign()
        campaign.world.tick = 4 * HOUR_TICKS  # 09:00
        campaign.location = "tavern"
        hero = campaign.world.hero
        hero.hp = 40
        self.assertFalse(campaign.snapshot()["is_night"])
        self.assertTrue(campaign._rest())
        self.assertEqual(hero.potions, 0)
        self.assertEqual(campaign.world.events[-1].kind, "potion_used")
        self.assertEqual(campaign.rest_until, 0)

        hero.hp = 55
        campaign.world.tick = campaign.world.healing_ready_tick
        self.assertTrue(campaign._rest())
        self.assertEqual(campaign.travel.destination, "hospital")
        self.assertEqual(hero.gold, 20)
        campaign.travel = None
        campaign.location = "hospital"
        self.assertTrue(campaign._rest())
        self.assertEqual(campaign.world.events[-1].kind, "hospital_treatment")

        hero.gold = 0
        campaign.world.tick = campaign.world.healing_ready_tick
        self.assertTrue(campaign._rest())
        self.assertIsNotNone(campaign.travel)
        campaign.travel = None
        campaign.location = "temple"
        health = hero.hp
        campaign.advance(TICK_SECONDS)
        self.assertEqual(hero.hp, health + 10)

    def test_late_night_rejects_a_rest_that_would_cross_dawn(self):
        campaign = Campaign()
        campaign.location = "tavern_upper"
        world = campaign.world
        world.hero.hp = 65
        world.tick = DAY_CYCLE_TICKS - 1
        self.assertTrue(campaign.snapshot()["is_night"])
        self.assertTrue(campaign._rest())
        self.assertEqual(campaign.rest_until, 0)
        self.assertEqual(world.hero.gold, 20)
        self.assertEqual(campaign.travel.destination, "tavern")
        world.tick += 1
        self.assertFalse(campaign.snapshot()["is_night"])

    def test_broke_hero_hunts_and_sells_the_trophy(self):
        campaign = Campaign(2)
        campaign.world.hero.hp = 70
        campaign.world.hero.gold = 0
        for tick in range(1, 400):
            campaign.advance(tick * TICK_SECONDS)
            if campaign.world.hero.gold:
                break
        relevant = [event for event in campaign.world.events if event.kind in ("hunt_started", "auction_sold")]
        self.assertEqual([event.kind for event in relevant], ["hunt_started", "auction_sold"])
        self.assertEqual(relevant[0].details["reason"], "empty_purse")
        self.assertGreater(campaign.world.hero.gold, 0)

    def test_daytime_hero_can_restock_during_healing_cooldown(self):
        campaign = Campaign()
        campaign.location = "tavern"
        campaign.npc_jobs["innkeeper"] = "work"
        campaign.backpack.clear()
        world = campaign.world
        world.hero.potions = 0
        world.hero.hp = 15
        world.start_healing_cooldown()
        campaign.advance(TICK_SECONDS)
        self.assertEqual(world.hero.potions, 1)
        self.assertEqual(world.events[-1].details["action"], "buy_potion")
        self.assertEqual(campaign.rest_until, 0)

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
        world.tick = DAYLIGHT_TICKS
        world.hero.hp = 40
        campaign._pray()
        self.assertEqual(world.hero.hp, 50)
        restored = load_campaign(dump_campaign(campaign))
        world = restored.world
        world.advance(600)
        self.assertEqual(world.tick, DAYLIGHT_TICKS)
        self.assertEqual(world.healing_ready_tick, DAYLIGHT_TICKS + HEALING_COOLDOWN_TICKS)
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
