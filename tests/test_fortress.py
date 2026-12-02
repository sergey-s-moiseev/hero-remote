import json
import unittest
from unittest import mock

from hero_remote.campaign import Campaign, Quest
from hero_remote.campaign_map import FORTRESS_FLOORS, FORTRESS_PORTALS, fortress_plan
from hero_remote.local_quests import FORTRESS_QUESTS, HUNT_PACK_SIZE
from hero_remote.status_effects import FORTRESS_KEY_EFFECT
from hero_remote.store import dump_campaign, load_campaign
from hero_remote.world import DAY_CYCLE_TICKS, DAYLIGHT_TICKS, TICK_SECONDS


class FortressTest(unittest.TestCase):
    def test_entry_requires_all_parts_and_the_correct_level(self):
        campaign = Campaign()
        hero = campaign.world.hero
        campaign.location = "fortress_gate"
        for level, parts, allowed in ((29, 5, False), (30, 4, False), (30, 5, True),
                                      (50, 5, True), (60, 5, True), (61, 5, False)):
            with self.subTest(level=level, parts=parts):
                hero.level = level
                campaign.local_quests = dict.fromkeys(tuple(FORTRESS_QUESTS)[:parts], "rewarded")
                campaign._move("fortress_entry")
                self.assertEqual(campaign.travel is not None, allowed)
                campaign.travel = None

    def test_archives_level_range_and_return_portal(self):
        campaign = Campaign()
        campaign.guild_rank = 2
        hero = campaign.world.hero
        campaign.location = "dungeon_entry"
        campaign._equip_upgrade("long_sword.5.4", rarity="gold")
        campaign._equip_upgrade("full_plate.5.1", rarity="gold")
        for level, allowed in ((4, False), (5, True), (25, True), (26, False), (29, False), (30, False)):
            with self.subTest(level=level):
                hero.level = level
                hero.hp = hero.max_hp = 300
                campaign._move("dungeon_landing")
                self.assertEqual(campaign._quest_eligible("archive"), allowed)
                self.assertEqual(bool(campaign.travel and campaign.travel.destination == "dungeon_landing"), allowed)
                campaign.travel = None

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
        hero.level = 31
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
        quest = Quest(1, "archive", "objective_complete")
        campaign._reward_quest(quest)
        self.assertEqual(quest.status, "expired")
        self.assertEqual(campaign.completed_quests, 0)
        self.assertEqual((world.hero.xp, world.hero.gold), (xp, gold))

    def test_dungeon_rewards_keep_five_levels_of_grace(self):
        campaign = Campaign()
        for room, last in (("cellar_store", 13), ("archive", 30), ("fortress_barracks", 45),
                           ("fortress_furnace", 55)):
            with self.subTest(room=room):
                campaign.world.hero.level = last
                self.assertFalse(campaign._outleveled(room))
                campaign.world.hero.level += 1
                self.assertTrue(campaign._outleveled(room))
        campaign.world.hero.level = 60
        self.assertFalse(campaign._outleveled("fortress_keep"))

    def test_cellar_and_fortress_access_use_floor_bands(self):
        campaign = Campaign()
        campaign.location = "old_cellar"
        for level, allowed in ((2, False), (3, True), (8, True), (9, False)):
            campaign.world.hero.level = level
            campaign._move("cellar_steps")
            self.assertEqual(campaign.travel is not None, allowed)
            campaign.travel = None
        campaign.location = "fortress_watch"
        campaign.world.hero.level = 40
        campaign._move("fortress_foundry_entry")
        self.assertIsNone(campaign.travel)
        campaign.fortress_progress = 1
        campaign.world.hero.level = 39
        campaign._move("fortress_foundry_entry")
        self.assertIsNone(campaign.travel)
        campaign.world.hero.level = 40
        campaign._move("fortress_foundry_entry")
        self.assertEqual(campaign.travel.destination, "fortress_foundry_entry")
        self.assertEqual(campaign._enemy_level("dwarf_guard", location="fortress_barracks"), 40)
        self.assertEqual(campaign._enemy_level("forge_sentinel", location="fortress_furnace"), 40)
        self.assertEqual(campaign._enemy_level("furnace_keeper", location="fortress_catacombs"), 50)
        self.assertEqual(campaign._pack_size("fortress_catacombs"), 3)
        self.assertEqual(campaign._pack_member("fortress_catacombs", 2), "furnace_keeper")

    def test_reward_multipliers_apply_to_combat_and_local_quest_credit(self):
        campaign = Campaign()
        campaign.location = "cellar_store"
        campaign.world.hero.level = 4
        campaign._start_combat("bat", 0)
        fight = campaign.world.combat
        self.assertEqual(fight.reward_scale, (120, 120))
        campaign.world.actors[fight.enemy_id].hp = 1
        fight.choices.update(hero="attack", **{fight.enemy_id: "defend"})
        campaign.world._resolve_round(0)
        self.assertEqual(campaign.world.events[-1].details["xp"], 12)

        hero = campaign.world.hero
        hero.level, hero.xp, hero.gold = 26, 0, 0
        quest = "market_weights"
        campaign.local_quests[quest] = "objective_complete"
        campaign.local_quest_levels[quest] = hero.level
        campaign._reward_local_quest(quest)
        reward = next(event for event in reversed(campaign.world.events) if event.kind == "local_quest_reward")
        self.assertEqual(reward.actor_id, "hero")
        self.assertEqual(reward.details["giver"], "clerk")
        self.assertEqual((hero.xp, hero.gold), (192, 53))

    def test_active_key_contract_recruits_instead_of_fighting_solo(self):
        campaign = Campaign()
        campaign.world.hero.level = 30
        campaign.local_goal = "fortress_bow"
        campaign.local_quests[campaign.local_goal] = "accepted"
        campaign.location = "watch_oak"
        self.assertTrue(campaign._local_work(0))
        self.assertIsNone(campaign.world.combat)
        self.assertEqual(campaign.travel.destination, "square")
        self.assertTrue(campaign.travel.journey)

    def test_autonomous_hero_assembles_key_and_clears_fortress_across_save(self):
        campaign = Campaign(42)
        hero = campaign.world.hero
        hero.level, hero.hp, hero.max_hp = 30, 100, 100
        resumed = False
        hunt_saved = False
        # Сценарий читает полную историю событий, поэтому лимит журнала поднят.
        with mock.patch("hero_remote.campaign.HISTORY_LIMIT", 1_000_000):
            # Между этажами герой может несколько раз вернуться за лечением и спутниками.
            for tick in range(1, 90_000):
                campaign.advance(tick * TICK_SECONDS)
                if campaign.fortress_progress in {1, 2}:
                    hero = campaign.world.hero
                    target = 30 + 10 * campaign.fortress_progress
                    if hero.level < target:
                        hero.max_hp += 5 * (target - hero.level)
                        hero.level = target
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
        self.assertEqual({event.actor_id for event in parts}, {"hero"})
        self.assertEqual(len({event.details["giver"] for event in parts}), 5)
        first_delve = next(event for event in events if event.kind == "delve_started")
        self.assertEqual(first_delve.details["site"], "fortress")
        self.assertLess(parts[-1].seq, first_delve.seq)
        accepted = next(event.tick for event in events if event.kind == "local_quest_accepted")

        def daylight_before(tick):
            full_days, phase = divmod(tick, DAY_CYCLE_TICKS)
            return full_days * DAYLIGHT_TICKS + min(phase, DAYLIGHT_TICKS)

        elapsed = (parts[-1].tick - accepted) * TICK_SECONDS
        daylight = (daylight_before(parts[-1].tick) - daylight_before(accepted)) * TICK_SECONDS
        self.assertGreaterEqual(elapsed, 3600)
        # Only the hero starts at level 30 in this fixture. Supporting adventurers start at level 1.
        self.assertLessEqual(daylight, 7200 + 4 * DAYLIGHT_TICKS * TICK_SECONDS)
        self.assertEqual(sum(campaign.fortress_hunt_kills.values()),
                         sum(len(quest.hunt_route) for quest in FORTRESS_QUESTS.values()) * HUNT_PACK_SIZE)
        effect = campaign.world.status_effects[FORTRESS_KEY_EFFECT]
        self.assertIsNone(effect.expires_tick)
        self.assertEqual(next(e.tick for e in events if e.kind == "status_applied"
                              and e.details["effect_id"] == FORTRESS_KEY_EFFECT), parts[-1].tick)
        self.assertEqual([event.details["floor"] for event in events if event.kind == "fortress_floor_cleared"],
                         [1, 2, 3])
        self.assertFalse(any(event.kind == "route_blocked" for event in events))
