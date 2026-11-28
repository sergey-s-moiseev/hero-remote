import unittest

from hero_remote.campaign import ADVENTURERS, Campaign, Quest
from hero_remote.solo_adventures import independent_campaign
from hero_remote.store import dump_campaign, load_campaign
from hero_remote.world import DAY_CYCLE_TICKS, DAYLIGHT_TICKS, TICK_SECONDS, World


class NightTest(unittest.TestCase):
    def test_night_round_strengthens_enemy_and_tires_hero_and_companion(self):
        def round_damage(tick):
            world = World()
            world.tick = tick
            ally = "party_lada"
            enemy = world.start_combat("forest", stats=(45, 8), companions=(ally,))
            world.combat.round_id = 3
            world.combat.choices = {"hero": "attack", enemy: "attack"}
            world.combat.assistance[ally] = "assist_hunt"
            world._resolve_round(0)
            details = world.events[-1].details
            return details["damage"][enemy], details["damage"]["hero"], details["companion_damage"][ally]

        self.assertEqual(round_damage(DAYLIGHT_TICKS - 1), (12, 4, 3))
        self.assertEqual(round_damage(DAYLIGHT_TICKS), (9, 8, 6))
        self.assertEqual(round_damage(DAY_CYCLE_TICKS), (12, 4, 3))

    def test_solo_mercenary_uses_the_same_night_as_the_hero_after_reload(self):
        campaign = Campaign()
        member = "party_lada"
        solo = independent_campaign(campaign, member, ADVENTURERS[member])
        solo.world.tick = 15
        campaign.world.tick = DAYLIGHT_TICKS
        restored = load_campaign(dump_campaign(campaign))
        solo = restored.solo_worlds[member]

        self.assertEqual(solo.world.night_ticks_left, restored.world.night_ticks_left)
        self.assertEqual(restored.snapshot()["status_effects"][-1]["name"], "Усталость")
        self.assertEqual(restored._adventurer(member)["fatigue"]["expires_tick"], DAY_CYCLE_TICKS)
        self.assertEqual(solo.snapshot()["status_effects"][-1]["id"], "night_fatigue")
        restored.world.tick = DAY_CYCLE_TICKS
        self.assertFalse(solo.world.night_ticks_left)
        self.assertIsNone(restored._adventurer(member)["fatigue"])

    def test_fatigue_recovers_at_most_fifteen_percent_over_a_full_night(self):
        world = World()
        world.hero.hp, world.hero.max_hp = 40, 110
        world.tick = DAYLIGHT_TICKS - 1
        world.recover_at_night(world.hero)
        self.assertEqual(world.hero.hp, 40)
        for world.tick in range(DAYLIGHT_TICKS, DAY_CYCLE_TICKS):
            world.recover_at_night(world.hero)
        self.assertEqual(world.hero.hp, 56)
        world.tick = DAY_CYCLE_TICKS
        world.recover_at_night(world.hero)
        self.assertEqual(world.hero.hp, 56)

    def test_night_recovery_includes_idle_and_hired_mercenaries(self):
        campaign = Campaign()
        campaign.location = "tavern"
        campaign.world.tick = DAYLIGHT_TICKS + 62
        campaign.world.hero.hp = 95
        for member in ("party_lada", "party_klim"):
            solo = independent_campaign(campaign, member, ADVENTURERS[member])
            solo.world.hero.hp = 95
        campaign.party.append("party_lada")
        campaign.advance(TICK_SECONDS)
        self.assertEqual(campaign.world.hero.hp, 96)
        self.assertEqual(campaign.solo_worlds["party_lada"].world.hero.hp, 96)
        self.assertEqual(campaign.solo_worlds["party_klim"].world.hero.hp, 96)

    def test_night_recovery_skips_open_ground_travel_and_combat(self):
        for situation in ("open_ground", "travel", "combat"):
            with self.subTest(situation=situation):
                campaign = Campaign()
                campaign.location = "field" if situation == "open_ground" else "tavern"
                world = campaign.world
                world.tick = DAYLIGHT_TICKS + 62
                world.hero.hp = 95
                if situation == "travel":
                    campaign._move("square")
                if situation == "combat":
                    campaign._start_combat("training", 0)
                campaign.advance(TICK_SECONDS)
                self.assertEqual(world.hero.hp, 95)

    def test_dusk_sends_outdoor_hero_home_without_starting_another_fight(self):
        campaign = Campaign()
        campaign.location = "field"
        campaign.quest = Quest(1, "field", "accepted")
        campaign.world.tick = DAYLIGHT_TICKS - 1

        campaign.advance(TICK_SECONDS)

        self.assertEqual(campaign.travel.destination, "square")
        self.assertIsNone(campaign.world.combat)
        self.assertEqual(campaign.quest.status, "accepted")

    def test_hero_and_solo_mercenary_turn_in_at_night_when_giver_is_at_work(self):
        for independent in (False, True):
            for job in ("work", "take_break"):
                with self.subTest(independent=independent, job=job):
                    host = Campaign(42)
                    host.world.tick = DAYLIGHT_TICKS + 10
                    host.npc_jobs["clerk"] = job
                    actor = independent_campaign(host, "party_lada", ADVENTURERS["party_lada"]) if independent else host
                    actor.location = "town_hall"
                    actor.local_quests["market_weights"] = "objective_complete"
                    actor.advance(TICK_SECONDS)
                    expected = "rewarded" if job == "work" else "objective_complete"
                    self.assertEqual(actor.local_quests["market_weights"], expected)
                    self.assertEqual(sum(e.kind == "local_quest_reward" for e in actor.world.events), int(job == "work"))

    def test_healthy_hero_drinks_rents_once_and_returns_to_conversation(self):
        campaign = Campaign()
        campaign.location = "tavern"
        campaign.world.tick = DAYLIGHT_TICKS - 1
        for stock in campaign.adventurer_stock.values():
            stock["next_outing_tick"] = DAYLIGHT_TICKS
        gold = campaign.world.hero.gold
        reloaded = False
        for tick in range(1, 850):
            campaign.advance(tick * TICK_SECONDS)
            if campaign.rest_until and not reloaded:
                campaign = load_campaign(dump_campaign(campaign))
                campaign.world.set_paused(False, tick * TICK_SECONDS)
                reloaded = True

        events = [event.kind for event in campaign.world.events]
        self.assertTrue(reloaded)
        self.assertEqual(campaign.world.hero.gold, gold - 2 - campaign.world.balance.tavern_rest_cost)
        self.assertEqual(events.count("tavern_drink"), 1)
        self.assertEqual(events.count("rest_started"), 1)
        self.assertGreater(events.index("tavern_chat"), events.index("rested"))
        self.assertIn("guild_chat", events)
        self.assertNotIn("encounter_started", events)
        self.assertTrue(all(stock.get("night_social") and not stock.get("outing")
                            for stock in campaign.adventurer_stock.values()))
        self.assertTrue(all(any(event.kind in ("guild_chat", "tavern_drink", "tavern_chat")
                                for event in solo.world.events) for solo in campaign.solo_worlds.values()))

    def test_broke_hero_keeps_talking_without_renting_or_ordering_ale(self):
        campaign = Campaign(42)
        campaign.location = "guild_board"
        campaign.world.tick = DAYLIGHT_TICKS - 1
        campaign.world.hero.gold = 0
        for tick in range(1, 500):
            campaign.advance(tick * TICK_SECONDS)
        events = [event.kind for event in campaign.world.events]
        self.assertGreaterEqual(events.count("guild_chat") + events.count("tavern_chat"), 2)
        self.assertNotIn("tavern_drink", events)
        self.assertNotIn("rest_started", events)
