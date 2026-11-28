import json
import unittest
from unittest.mock import patch

from hero_remote.campaign import Campaign
from hero_remote.status_effects import BOSS_CURSES, TEMPLE_BLESSINGS
from hero_remote.store import dump_campaign, load_campaign
from hero_remote.world import TICK_SECONDS, World


class StatusEffectsTest(unittest.TestCase):
    def test_temple_roll_only_on_a_prayer_and_replaces_the_previous_blessing(self):
        campaign = Campaign()
        campaign.minds["hero"].trust = 100
        world = campaign.world
        world.prana = 0
        with patch("hero_remote.campaign.Random") as random:
            campaign._pray()
            random.assert_not_called()
            campaign.location = "temple"
            roll = random.return_value
            roll.randrange.return_value = 1
            campaign._pray()
            roll.randrange.assert_called_once_with(4)
            roll.choice.assert_not_called()
            self.assertEqual(world.status_effects, {})

            roll.randrange.return_value = 0
            for blessing in ("wisdom", "renewal"):
                roll.choice.return_value = blessing
                while world.tick < world.healing_ready_tick:
                    world.advance(0)
                campaign._pray()
                self.assertEqual(set(world.status_effects), {"temple"})
                active = world.status_effects["temple"]
                self.assertEqual(active.effect_id, blessing)
                self.assertEqual(active.expires_tick - world.tick, 300 / TICK_SECONDS)
            self.assertEqual(world.prana, 96)
            self.assertEqual(len(TEMPLE_BLESSINGS), 13)

    def test_regeneration_and_expiration_survive_save_and_pause(self):
        campaign = Campaign()
        world = campaign.world
        world.hero.hp = 50
        world.apply_status("temple", "renewal", "caretaker")
        minute = int(60 / TICK_SECONDS)
        for _ in range(minute - 1):
            world.advance(0)
        restored = load_campaign(json.loads(json.dumps(dump_campaign(campaign))))
        world = restored.world
        world.advance(100)
        self.assertEqual(world.tick, minute - 1)
        self.assertEqual(world.hero.hp, 50)
        self.assertEqual(restored.snapshot()["status_effects"][0]["expires_tick"], 5 * minute)
        world.set_paused(False, 100)
        world.advance(100)
        self.assertEqual(world.hero.hp, 53)
        for _ in range(4 * minute):
            world.advance(100)
        self.assertEqual(world.hero.hp, 65)
        self.assertEqual(restored.snapshot()["status_effects"], [])

    def test_bonus_gold_comes_from_monsters_and_experience_uses_the_real_reward(self):
        world = World()
        world.apply_status("temple", "bounty", "caretaker")
        gold = world.hero.gold
        for kind, bonus in (("training", 0), ("boar", 2)):
            enemy_id = world.start_combat(kind, stats=(1, 1))
            world.combat.choices.update(hero="attack", **{enemy_id: "defend"})
            world._resolve_round(0)
            self.assertEqual(world.events[-1].details["gold"], bonus)
        self.assertEqual(world.hero.gold, gold + 2)

        world.apply_status("temple", "wisdom", "caretaker", replace_existing=True)
        world.hero.xp = 0
        self.assertEqual(world.award_xp(20), 25)
        self.assertEqual(world.hero.xp, 25)

    def test_only_a_successful_boss_attack_can_apply_a_timed_curse(self):
        world = World()
        enemy_id = world.start_combat("boss")
        with patch.object(world.rng, "randrange", return_value=0) as roll, patch.object(
            world.rng, "choice", return_value="open_wound"
        ):
            world.combat.choices.update(hero="defend", **{enemy_id: "defend"})
            world._resolve_round(0)
            roll.assert_not_called()
            world.combat.choices.update(hero="defend", **{enemy_id: "attack"})
            world._resolve_round(0)
            roll.assert_called_once_with(4)
            active = world.status_effects["boss"]
            self.assertEqual(active.expires_tick, 60 / TICK_SECONDS)
            first_damage = world.events[-1].details["damage"]["hero"]
            world.combat.choices.update(hero="defend", **{enemy_id: "attack"})
            world._resolve_round(0)
            roll.assert_called_once()
            self.assertEqual(world.events[-1].details["damage"]["hero"], first_damage + 1)
            self.assertEqual(world.status_effects["boss"], active)
        self.assertEqual(len(BOSS_CURSES), 12)
        self.assertTrue(all(60 <= effect.seconds <= 180 for effect in BOSS_CURSES.values()))

    def test_companions_cast_one_group_blessing_and_keep_their_normal_roles(self):
        for member, skill in (("party_taya", "assist_focus"), ("party_klim", "assist_bless")):
            with self.subTest(member=member):
                campaign = Campaign()
                campaign.party = [member, "party_klim" if member == "party_taya" else "party_taya"]
                campaign._start_combat("boar", 0)
                world = campaign.world
                world.apply_status("temple", "valor", "caretaker")
                campaign._combat_choices(0)
                self.assertEqual(world.combat.assistance[member], skill)
                self.assertEqual(sum(a in ("assist_bless", "assist_focus")
                                     for a in world.combat.assistance.values()), 1)
                enemy_id = world.combat.enemy_id
                world.combat.choices.update(hero="defend", **{enemy_id: "attack"})
                world._resolve_round(0)
                self.assertEqual(set(world.status_effects), {"temple", "party"})
                self.assertEqual(world.status_effects["party"].effect_id, skill)
                self.assertEqual(world.status_effects["party"].source, member)
                campaign._combat_choices(0)
                self.assertNotIn("assist_bless", world.combat.assistance.values())
                self.assertNotIn("assist_focus", world.combat.assistance.values())
