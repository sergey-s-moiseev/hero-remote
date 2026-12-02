import json
import unittest
from unittest.mock import call, patch

from hero_remote.campaign import ADVENTURERS, Campaign, Quest
from hero_remote.inventory import Stack
from hero_remote.narrative import scene_for
from hero_remote.solo_adventures import independent_campaign
from hero_remote.store import dump_campaign, load_campaign


class PartyInventoryTest(unittest.TestCase):
    def test_hire_price_rises_with_wallet_and_hiring_debits_once(self):
        campaign = Campaign()
        campaign.location = "guild_board"
        campaign.quest = Quest(1, "boss_room", "accepted")
        hero = campaign.world.hero
        hero.gold = 100
        self.assertEqual(campaign._hire_fee(), 20)
        hero.gold = 200
        self.assertEqual(campaign._hire_fee(), 40)
        self.assertTrue(campaign._check_party())
        self.assertEqual(len(campaign.party), 2)
        self.assertEqual(hero.gold, 120)
        self.assertTrue(all(campaign.adventurer_stock[member]["gold"] == campaign.world.balance.starting_gold + 40
                            for member in campaign.party))
        self.assertFalse(campaign._check_party())
        self.assertEqual(hero.gold, 120)

    def test_party_reward_shares_and_loot_rolls_are_conserved(self):
        campaign = Campaign()
        campaign.party = ["party_miron", "party_taya"]
        xp, gold = campaign.world.hero.xp, campaign.world.hero.gold
        reward = campaign._party_reward(11, 50, campaign.party)
        self.assertEqual((campaign.world.hero.xp - xp, campaign.world.hero.gold - gold), (3, 16))
        self.assertEqual(sum(share["xp"] for share in reward["shares"].values()) + reward["xp"], 11)
        self.assertEqual(sum(share["gold"] for share in reward["shares"].values()) + reward["gold"], 50)
        for tick in range(1, 26):
            campaign.world.tick = tick
            campaign._drop_loot(("junk",), 1, source=None)
        rolls = [event for event in campaign.world.events if event.kind == "loot_roll"]
        self.assertEqual(len(rolls), 25)
        for event in rolls:
            results = event.details["rolls"]
            self.assertEqual(results[event.actor_id], max(results.values()))
            self.assertNotIn("bonus", event.details)
        stock = campaign.adventurer_stock
        units = len(campaign.loot.get(campaign.location, [])) + sum(
            sum(stock[member]["loot"].get("junk", {}).values()) for member in campaign.party)
        self.assertEqual(units, 25)

    def test_tied_loot_roll_chooses_randomly_among_the_highest_rollers(self):
        campaign = Campaign()
        campaign.party = ["party_miron", "party_taya"]
        with patch("hero_remote.campaign.Random") as random:
            rng = random.return_value
            rng.randint.side_effect = [96, 90, 96]
            rng.choice.return_value = "hero"
            campaign._drop_loot(("junk",), 1, source=None)

        self.assertEqual(rng.randint.call_args_list, [call(1, 100)] * 3)
        rng.choice.assert_called_once_with(["party_miron", "hero"])
        event = campaign.world.events[-1]
        self.assertEqual(event.actor_id, "hero")
        self.assertEqual(campaign.loot[campaign.location], ["junk"])
        self.assertIn("Мирон 96, Тая 90, Герой 96", scene_for(event).fact)
        legacy_event = {"kind": "loot_roll", "actor_id": "party_miron",
                        "details": {**event.details, "bonus": 20}}
        self.assertIn("Мирон 96+20=116, Тая 90+20=110, Герой 96", scene_for(legacy_event).fact)

    def test_solo_adventurer_claim_survives_save_and_denies_duplicate_combat(self):
        campaign = Campaign()
        member = "party_taya"
        solo = independent_campaign(campaign, member, ADVENTURERS[member])
        solo.location = "forest"
        solo._start_combat(solo._enemy_kind("forest"), 0)
        campaign.adventurer_stock[member]["outing"] = True
        campaign = load_campaign(json.loads(json.dumps(dump_campaign(campaign))))
        campaign.location = "forest"
        campaign.quest = Quest(1, "forest", "accepted")
        campaign._outside(0)
        self.assertIsNone(campaign.world.combat)
        self.assertEqual(campaign.world.events[-1].details["competitor"], member)
        restored = campaign.solo_worlds[member]
        self.assertIs(restored._surface_host, campaign)
        self.assertIsNotNone(restored.world.combat)
        self.assertIsNone(restored.intervene("positive", "not-player", 0))

    def test_adventurers_have_independent_quests_and_progress(self):
        campaign = Campaign(42)
        for tick in range(1, 2601):
            campaign.advance(tick / 4)
        rewards = [event for event in campaign.world.events if event.kind == "adventurer_solo_reward"]
        self.assertTrue(rewards)
        self.assertGreater(len({event.actor_id for event in rewards}), 1)
        for member, solo in campaign.solo_worlds.items():
            self.assertIsNot(solo.world.hero, campaign.world.hero)
            self.assertIsNot(solo.minds["hero"], campaign.minds["hero"])
            self.assertEqual(solo.world.hero.level, campaign.adventurer_stock[member]["level"])
            self.assertFalse(solo.solo_worlds)

    def test_companion_pays_once_per_own_expedition_without_rerouting_hero(self):
        campaign = Campaign()
        campaign.location = "field"
        stock = campaign.adventurer_stock["party_lada"]
        stock["pet"] = "rat"
        starting_gold = stock["gold"]
        amount = campaign.world.hero.gold
        old_target = campaign._guild_target()
        campaign.world.tick = 119
        campaign.advance(30)
        self.assertEqual(stock["gold"], starting_gold - 8)
        self.assertEqual(stock["pet_rank"], 1)
        self.assertEqual(campaign.world.hero.gold, amount)
        self.assertEqual(campaign._guild_target(), old_target)
        trained = next(event for event in campaign.world.events if event.kind == "pet_trained")
        self.assertEqual(trained.actor_id, "party_lada")
        self.assertEqual(trained.details["payer"], "party_lada")

        restored = load_campaign(json.loads(json.dumps(dump_campaign(campaign))))
        stock = restored.adventurer_stock["party_lada"]
        stock["gold"] = 23
        restored.world.hero.trips += 1
        restored._train_companion_pets()
        self.assertEqual(stock["pet_rank"], 1)

        restored.party.append("party_lada")
        restored._train_companion_pets()
        self.assertEqual(stock["pet_rank"], 1)
        restored._finish_trip()
        restored._train_companion_pets()
        self.assertEqual(stock["pet_rank"], 2)
        self.assertEqual(stock["gold"], 7)
        self.assertEqual(restored.world.hero.gold, amount)

    def test_each_pet_skill_changes_the_appropriate_damage(self):
        def round_damage(pet=None, guarded=False):
            campaign = Campaign()
            world = campaign.world
            enemy = world.start_combat("forest")
            fight = world.combat
            fight.choices.update({"hero": "attack", enemy: "defend" if guarded else "attack"})
            fight.assistance["party_lada"] = "assist_hunt"
            if pet:
                fight.pet_support[pet] = 2
            world._resolve_round(0)
            return world.events[-1].details["damage"], enemy

        normal, enemy = round_damage()
        rat, _ = round_damage("rat")
        boar, _ = round_damage("boar")
        blocked, _ = round_damage(guarded=True)
        bat, _ = round_damage("bat", guarded=True)
        self.assertEqual(rat[enemy], normal[enemy] + 2)
        self.assertEqual(boar["hero"], normal["hero"] - 2)
        self.assertEqual(bat[enemy], blocked[enemy] + 2)

    def test_full_pack_is_sold_in_town_and_potions_are_kept_in_expedition(self):
        campaign = Campaign()
        campaign.location = "smithy"
        campaign.npc_jobs["blacksmith"] = "work"
        campaign.backpack = [Stack("rolling_pin")] * 5 + [Stack("potion")]
        self.assertTrue(campaign._unload_pack())
        self.assertEqual(campaign.world.events[-1].details["action"], "sell_gear")
        self.assertEqual(len(campaign.world.events[-1].details["items"]), 5)
        self.assertEqual(campaign.backpack, [Stack("potion")])
        campaign.location = "archive"
        campaign.backpack = [Stack("potion")] * 7 + [Stack("junk")]
        campaign.loot["archive"] = [{"item": "long_sword.5.4", "rarity": "blue"}]
        self.assertTrue(campaign._collect_loot())
        self.assertEqual(campaign.equipment["main_hand"], "long_sword.5.4")
        self.assertEqual(sum(stack.item == "potion" for stack in campaign.backpack), 7)
