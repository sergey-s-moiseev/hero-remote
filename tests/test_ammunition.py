import json
import unittest

from hero_remote.campaign import ADVENTURERS, Campaign
from hero_remote.equipment import AMMUNITION, item_id
from hero_remote.inventory import SLOTS, UNARMED_DAMAGE, Stack
from hero_remote.solo_adventures import independent_campaign
from hero_remote.store import dump_campaign, load_campaign
from hero_remote.world import TICK_SECONDS


class AmmunitionTest(unittest.TestCase):
    def equip(self, campaign, family, ammo, quantity):
        weapon = item_id(family, 1, 4)
        campaign.ammunition[ammo] = quantity
        campaign._equip_upgrade(weapon, durability=9, rarity="blue")
        return weapon

    def encounter(self, campaign):
        campaign.location = "forest"
        campaign._start_combat("forest", 0)
        return campaign.world.combat.enemy_id

    def resolve_round(self, campaign, action="attack", enemy_action="defend"):
        world = campaign.world
        enemy = world.combat.enemy_id
        now = world.tick * TICK_SECONDS
        self.assertTrue(world.submit("hero", world.combat_token("hero"), action, now))
        self.assertTrue(world.submit(enemy, world.combat_token(enemy), enemy_action, now))
        round_id = world.combat.round_id
        while world.combat and world.combat.round_id == round_id:
            campaign.advance((world.tick + 1) * TICK_SECONDS)
        return next(event.details for event in reversed(world.events) if event.kind == "round_resolved")

    def test_hero_buys_a_matching_pack_and_can_re_equip_the_weapon(self):
        for family, ammo in (("bow", "arrow"), ("crossbow", "bolt"), ("sling", "sling_stone")):
            with self.subTest(family=family):
                campaign = Campaign(42, solo_adventurer=True)
                weapon = self.equip(campaign, family, ammo, 0)
                campaign.ammunition["arrow" if ammo != "arrow" else "bolt"] = 8
                gold = campaign.world.hero.gold
                campaign.advance(TICK_SECONDS)
                self.assertEqual(campaign.travel.destination, "market")
                for tick in range(2, campaign.travel.end_tick + 2):
                    campaign.advance(tick * TICK_SECONDS)

                self.assertEqual(campaign.equipment["main_hand"], weapon)
                self.assertEqual(campaign.world.hero.gold, gold - AMMUNITION[ammo].price)
                self.assertEqual(campaign.ammunition[ammo], AMMUNITION[ammo].pack_size)
                self.assertEqual(campaign.snapshot()["equipment_details"]["main_hand"]["ammunition"]["item"], ammo)

    def test_last_shot_stows_weapon_and_the_next_attack_is_unarmed(self):
        campaign = Campaign(42, solo_adventurer=True)
        weapon = self.equip(campaign, "crossbow", "bolt", 1)
        uid = campaign.equipment_uid["main_hand"]
        properties = campaign.equipment_properties["main_hand"]
        campaign.ammunition["arrow"] = 4
        self.encounter(campaign)

        shot = self.resolve_round(campaign)["shot"]

        self.assertEqual(shot["item"], "bolt")
        self.assertEqual(campaign.ammunition, {"arrow": 4, "bolt": 0, "sling_stone": 0})
        self.assertIsNone(campaign.equipment["main_hand"])
        self.assertEqual(campaign.world.hero.damage, UNARMED_DAMAGE)
        self.assertIn(Stack(weapon, durability=8, rarity="blue", uid=uid, property_ids=properties), campaign.backpack)
        self.assertIsNone(self.resolve_round(campaign)["shot"])

    def test_full_backpack_disables_empty_weapon_and_increases_retreat_pressure(self):
        campaign = Campaign(42, solo_adventurer=True)
        weapon = self.equip(campaign, "bow", "arrow", 1)
        campaign.backpack[:] = [Stack("junk", 5) for _ in range(SLOTS)]
        self.encounter(campaign)
        self.resolve_round(campaign)
        self.assertEqual(campaign.equipment["main_hand"], weapon)
        self.assertEqual(campaign.durability["main_hand"], 8)
        self.assertEqual(len(campaign.backpack), SLOTS)
        self.assertFalse(campaign.snapshot()["equipment_details"]["main_hand"]["usable"])
        self.assertEqual(campaign.world.hero.damage, UNARMED_DAMAGE)
        self.assertTrue(campaign._slot_available("off_hand"))

        campaign.world.hero.hp = 24
        campaign._combat_choices(campaign.world.tick * TICK_SECONDS)
        self.assertEqual(campaign.world.combat.choices["hero"], "flee")

    def test_defending_and_an_enemy_escape_do_not_consume_ammunition(self):
        campaign = Campaign(42, solo_adventurer=True)
        self.equip(campaign, "sling", "sling_stone", 2)
        enemy = self.encounter(campaign)
        self.assertIsNone(self.resolve_round(campaign, action="defend")["shot"])
        campaign.world.actors[enemy].distraction = 1
        self.assertIsNone(self.resolve_round(campaign, enemy_action="flee")["shot"])
        self.assertEqual(campaign.ammunition["sling_stone"], 2)
        self.assertEqual(campaign.durability["main_hand"], 9)

    def test_reloading_a_save_does_not_spend_or_create_ammunition(self):
        campaign = Campaign(42, solo_adventurer=True)
        self.equip(campaign, "sling", "sling_stone", 2)
        self.encounter(campaign)
        self.resolve_round(campaign)
        data = json.loads(json.dumps(dump_campaign(campaign)))
        restored = load_campaign(data)
        self.assertEqual(restored.ammunition["sling_stone"], 1)
        restored.world.set_paused(False, restored.world.tick * TICK_SECONDS)
        self.resolve_round(restored)
        self.assertEqual(restored.ammunition["sling_stone"], 0)
        self.assertIsNone(restored.equipment["main_hand"])

        del data["ammunition"]
        old_save = load_campaign(data)
        self.assertEqual(old_save.ammunition["sling_stone"], 0)
        self.assertEqual(old_save.world.hero.damage, UNARMED_DAMAGE)

    def test_companion_uses_own_quiver_and_falls_back_to_melee(self):
        campaign = Campaign(42)
        member = "party_lada"
        companion = independent_campaign(campaign, member, ADVENTURERS[member])
        companion._equip_upgrade("bow.ranged.forest.2")
        companion.ammunition["arrow"] = 1
        weapon = companion.equipment["main_hand"]
        campaign.party = [member]
        campaign.ammunition["arrow"] = 4
        self.encounter(campaign)
        campaign.world.combat.assistance[member] = "assist_shoot"

        self.assertEqual(self.resolve_round(campaign)["assist_shots"][member]["item"], "arrow")
        self.assertEqual(companion.ammunition["arrow"], 0)
        self.assertEqual(campaign.ammunition["arrow"], 4)
        self.assertIsNone(companion.equipment["main_hand"])
        self.assertTrue(any(stack.item == weapon for stack in companion.backpack))
        self.assertEqual(self.resolve_round(campaign)["assistance"][member], "assist_attack")
