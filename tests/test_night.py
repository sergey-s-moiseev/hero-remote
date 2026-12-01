import unittest

from hero_remote.campaign import ADVENTURERS, HALF_NIGHT_TICKS, NPCS, Campaign, Quest
from hero_remote.inventory import MAX_DURABILITY, add, count
from hero_remote.solo_adventures import independent_campaign
from hero_remote.store import dump_campaign, load_campaign
from hero_remote.world import (DAWN_HOUR, DAY_CYCLE_TICKS, DAYLIGHT_TICKS, NIGHT_RECOVERY_PERCENT,
                               TICK_SECONDS, World)


BEFORE_FIRST_RECOVERY_TICK = DAYLIGHT_TICKS + (DAY_CYCLE_TICKS - DAYLIGHT_TICKS) // NIGHT_RECOVERY_PERCENT - 2


class NightTest(unittest.TestCase):
    def test_clock_starts_at_five_and_night_begins_at_twenty_three(self):
        campaign = Campaign()
        world = campaign.world
        self.assertEqual(DAY_CYCLE_TICKS * TICK_SECONDS, 600)
        self.assertEqual(DAYLIGHT_TICKS * TICK_SECONDS, 450)
        self.assertEqual(DAWN_HOUR, 5)
        world.tick = DAYLIGHT_TICKS - 1
        self.assertFalse(campaign.snapshot()["is_night"])
        world.tick += 1
        dusk = campaign.snapshot()
        self.assertEqual(dusk["dawn_hour"], 5)
        self.assertTrue(dusk["is_night"])
        self.assertEqual(world.night_ticks_left * TICK_SECONDS, 150)
        world.tick = DAY_CYCLE_TICKS
        self.assertFalse(campaign.snapshot()["is_night"])

    def test_night_round_strengthens_enemy_and_tires_hero_and_companion(self):
        def round_damage(tick, *, underground=False):
            world = World()
            world.tick = tick
            world.underground = underground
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
        self.assertEqual(round_damage(DAYLIGHT_TICKS, underground=True), (12, 4, 3))
        self.assertEqual(round_damage(DAY_CYCLE_TICKS), (12, 4, 3))

    def test_underground_scope_survives_reload_and_does_not_count_missed_nights(self):
        campaign = Campaign(42)
        campaign.location = "records_vault"
        campaign.world.tick = DAYLIGHT_TICKS
        campaign.world.apply_life_status("sleepless", "no_sleep")
        campaign._start_combat("crawler", 0)
        restored = load_campaign(dump_campaign(campaign))
        snapshot = restored.snapshot()
        self.assertTrue(snapshot["is_night"])
        self.assertFalse(snapshot["combat"]["night_empowered"])
        self.assertFalse({"night_fatigue", "night_enemy_strength", "sleepless"}
                         & {effect["id"] for effect in snapshot["status_effects"]})
        restored.life_state.update(night=True, slept=False, missed_nights=1)
        restored.world.tick = DAY_CYCLE_TICKS
        restored._advance_life()
        self.assertEqual(restored.life_state["missed_nights"], 1)
        restored.location = "forest"
        restored.world.tick = DAY_CYCLE_TICKS + DAYLIGHT_TICKS
        self.assertTrue(restored.world.local_night_ticks_left)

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
        campaign.world.tick = BEFORE_FIRST_RECOVERY_TICK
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
                world.tick = BEFORE_FIRST_RECOVERY_TICK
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

    def test_night_services_require_staff_for_hero_and_mercenary(self):
        for independent in (False, True):
            with self.subTest(independent=independent):
                host = Campaign(42)
                host.world.tick = DAYLIGHT_TICKS + 1
                host.npc_jobs["blacksmith"] = "work"
                actor = independent_campaign(host, "party_lada", ADVENTURERS["party_lada"]) if independent else host
                actor.location = "smithy"
                actor.world.hero.gold = 15
                add(actor.backpack, "fine_rolling_pin")
                actor._spend_night(0)
                self.assertEqual(count(actor.backpack, "fine_rolling_pin"), 0)
                actor._set_durability("outfit", MAX_DURABILITY["outfit"] // 2)
                actor._spend_night(0)
                self.assertEqual(actor.world.events[-1].kind, "gear_repaired")
                self.assertGreater(actor.durability["outfit"], MAX_DURABILITY["outfit"] // 2)
                gold = actor.world.hero.gold
                actor._set_durability("outfit", 1)
                host.npc_jobs.pop("blacksmith")
                host.world.tick = DAY_CYCLE_TICKS - HALF_NIGHT_TICKS
                self.assertFalse(actor._smith())
                self.assertEqual(actor.world.hero.gold, gold)
                self.assertEqual(actor.durability["outfit"], 1)

                actor.location = "hospital"
                actor.world.hero.gold = 20
                actor.world.hero.hp = 39
                host.npc_jobs["physician"] = "take_break"
                actor._rest()
                self.assertEqual(actor.world.hero.gold, 20)
                self.assertEqual(actor.world.hero.hp, 39)
                actor.travel = None
                host.npc_jobs.pop("physician")
                host.world.tick = DAYLIGHT_TICKS + 1
                self.assertTrue(actor._rest())
                self.assertEqual(actor.world.events[-1].kind, "hospital_treatment")
                self.assertGreater(actor.world.hero.hp, 39)

    def test_unattended_tavern_still_allows_paid_sleep_upstairs(self):
        campaign = Campaign(42)
        campaign.location = "tavern"
        campaign.world.tick = DAYLIGHT_TICKS + 1
        campaign.npc_jobs["innkeeper"] = "take_break"
        self.assertTrue(campaign._book_tavern_room())
        self.assertEqual(campaign.travel.destination, "tavern_upper")
        campaign.world.tick = campaign.travel.end_tick
        campaign._arrive()
        self.assertTrue(campaign._book_tavern_room())
        self.assertGreater(campaign.rest_until, campaign.world.tick)
        self.assertFalse(any(event.kind == "room_ready" for event in campaign.world.events))

    def test_most_staff_sleep_and_the_temple_remains_open(self):
        host = Campaign(42)
        late = DAY_CYCLE_TICKS - HALF_NIGHT_TICKS
        asleep = []
        for tick in (DAYLIGHT_TICKS, late):
            host.world.tick = tick
            off_duty = {actor for actor in NPCS if host._npc_job(actor) == "take_break"}
            self.assertGreater(len(off_duty), len(NPCS) // 2)
            asleep.append(off_duty)
        self.assertIn("blacksmith", asleep[1])
        self.assertTrue({"innkeeper", "tavern_server", "guild_server"}.isdisjoint(asleep[0] | asleep[1]))
        self.assertGreater(len(asleep[0] & asleep[1]), len(NPCS) // 2)
        host.location = "temple"
        host.world.hero.hp = 40
        self.assertIn("caretaker", asleep[1])
        host._pray()
        self.assertEqual(host.world.hero.hp, 50)
        self.assertEqual(host.snapshot()["conversation"]["npc"], "caretaker")

    def test_auction_waits_for_dawn_across_a_save(self):
        campaign = Campaign(42)
        campaign.location = "market"
        add(campaign.backpack, "junk")
        campaign.world.tick = DAYLIGHT_TICKS + 1
        campaign._run_auction()
        self.assertIsNone(campaign.auction)
        campaign.world.tick = DAYLIGHT_TICKS - 3
        campaign._run_auction()
        self.assertEqual(campaign.snapshot()["market_auction"]["queued"], 1)
        restored = load_campaign(dump_campaign(campaign))
        restored.world.tick = DAY_CYCLE_TICKS - 1
        gold = restored.world.hero.gold
        restored._run_auction()
        self.assertEqual(restored.world.hero.gold, gold)
        self.assertEqual(count(restored.backpack, "junk"), 0)
        self.assertIsNotNone(restored.auction)
        restored.world.tick = DAY_CYCLE_TICKS
        restored._advance_market_auction()
        restored.world.tick = restored.snapshot()["market_auction"]["lot"]["end_tick"]
        restored._advance_market_auction()
        self.assertGreater(restored.world.hero.gold, gold)
        self.assertFalse(count(restored.backpack, "junk"))
        self.assertIsNone(restored.auction)

    def test_healthy_hero_drinks_rents_once_and_returns_to_conversation(self):
        campaign = Campaign()
        campaign.location = "tavern"
        campaign.world.tick = DAYLIGHT_TICKS - 1
        campaign._night_leisure()["played_cards"] = True
        for stock in campaign.adventurer_stock.values():
            stock["next_outing_tick"] = DAYLIGHT_TICKS
        gold = campaign.world.hero.gold
        reloaded = False
        for tick in range(1, DAY_CYCLE_TICKS - DAYLIGHT_TICKS + 1):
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
        self.assertNotIn("encounter_started", events)
        for member, adventurer in ADVENTURERS.items():
            stock = campaign.adventurer_stock[member]
            self.assertFalse(stock.get("outing"))
            self.assertEqual(bool(stock.get("night_social")), adventurer.starting_level == 1)
            if stock.get("night_social"):
                self.assertTrue(any(event.kind in ("guild_chat", "tavern_drink", "tavern_chat")
                                    for event in campaign.solo_worlds[member].world.events))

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
