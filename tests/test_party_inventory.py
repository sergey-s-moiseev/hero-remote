import json
import unittest

from hero_remote.campaign import Campaign
from hero_remote.inventory import Stack
from hero_remote.store import dump_campaign, load_campaign


class PartyInventoryTest(unittest.TestCase):
    def test_companion_pays_once_per_own_expedition_without_rerouting_hero(self):
        campaign = Campaign()
        campaign.location = "field"
        stock = campaign.adventurer_stock["party_lada"]
        stock["pet"] = "rat"
        amount = campaign.world.hero.gold
        old_target = campaign._guild_target()
        campaign.world.tick = 119
        campaign.advance(30)
        self.assertEqual(stock["gold"], 6)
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
            enemy = world.start_combat("training")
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
