import json
import unittest

from hero_remote.campaign import Campaign
from hero_remote.inventory import count
from hero_remote.narrative import scene_for
from hero_remote.store import dump_campaign, load_campaign
from hero_remote.world import World


class DivineEffectsTest(unittest.TestCase):
    def test_context_changes_effects_and_repeat_request_is_idempotent(self):
        seen = set()
        for seed in range(32):
            campaign = Campaign(seed)
            campaign.location = "archive"
            campaign.durability["main_hand"] = 17
            campaign._start_combat("dungeon", 0)
            for kind in ("positive", "negative"):
                request = f"{seed}-{kind}"
                event = campaign.intervene(kind, request, 0)
                seen.add(event.details["effect"])
                current = campaign.world.prana
                self.assertIs(campaign.intervene(kind, request, 1), event)
                self.assertEqual(campaign.world.prana, current)
                self.assertEqual(count(campaign.backpack, "potion"), campaign.world.hero.potions)
                self.assertTrue(scene_for(event).fact)
                campaign.world.interpret("trial", event.seq)
                campaign.world.tick = campaign.world.sign_ready_tick
        self.assertGreaterEqual(len(seen), 9)
        self.assertIn("ward", seen)
        self.assertIn("foe_barrier", seen)
        self.assertIn("gift_gear", seen)

    def test_buffs_survive_save_and_are_consumed_only_on_hits(self):
        campaign = Campaign()
        campaign.location = "antechamber"
        campaign._start_combat("dungeon", 0)
        campaign._apply_sign_effect("ward")
        campaign._apply_sign_effect("foe_exposed")
        restored = load_campaign(json.loads(json.dumps(dump_campaign(campaign))))
        world = restored.world
        fight = world.combat
        world._resolve_round(0)
        self.assertEqual(restored.snapshot()["sign_effects"], {"ward": 2, "foe_exposed": 2})

        fight.choices.update(hero="attack")
        fight.choices[fight.enemy_id] = "attack"
        world._resolve_round(0)
        damage = world.events[-1].details["damage"]
        self.assertEqual(damage[fight.enemy_id], restored.world.hero.damage + 2)
        self.assertEqual(damage["hero"], max(1, world.actors[fight.enemy_id].damage - world.hero.armor - 2))
        self.assertEqual(restored.snapshot()["sign_effects"], {"ward": 1, "foe_exposed": 1})

    def test_legacy_charges_keep_their_original_strength(self):
        campaign = Campaign()
        campaign._start_combat("dungeon", 0)
        data = dump_campaign(campaign)
        data["world"]["sign_effects"] = {"ward": 1}
        data["world"]["combat"]["sign_effects"] = {"foe_exposed": 2}
        snapshot = load_campaign(data).snapshot()
        self.assertEqual(snapshot["sign_effects"], {"ward": 1, "foe_exposed": 2})
        self.assertEqual(snapshot["sign_modifiers"], {"ward": -4, "foe_exposed": 3})

    def test_low_trust_weakens_healing_and_lightning(self):
        for trust, healed, damaged in ((100, 5, 10), (50, 3, 5), (10, 1, 1)):
            with self.subTest(trust=trust):
                good, bad = World(), World()
                good.hero.hp = 70
                bad.hero.gold = 0
                good.intervene("positive", "heal", 0, trust=trust)
                bad.intervene("negative", "lightning", 0, trust=trust)
                self.assertEqual((good.hero.hp, bad.hero.hp), (70 + healed, 100 - damaged))

    def test_headwind_delays_a_route_and_then_releases_hero(self):
        campaign = Campaign()
        campaign.location = "square"
        info = campaign._apply_sign_effect("headwind")
        for tick in range(1, info["duration_ticks"]):
            campaign.advance(tick * 0.25)
        self.assertIsNone(campaign.travel)
        campaign.advance(info["duration_ticks"] * 0.25)
        self.assertIsNotNone(campaign.travel)
