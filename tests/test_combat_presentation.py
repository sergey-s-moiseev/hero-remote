import json
import unittest
from dataclasses import replace
from unittest.mock import patch

from hero_remote.campaign import ADVENTURERS, Campaign
from hero_remote.equipment import PROJECTILE_BASES, RECIPE_BASES, RECIPE_CATALOG, RECIPE_CONVERSIONS
from hero_remote.narrative import scene_for
from hero_remote.solo_adventures import independent_campaign
from hero_remote.store import dump_world, load_world
from hero_remote.world import ENEMIES, ENEMY_MOVESETS, ROUND_TICKS, TICK_SECONDS, World


def last_round(world):
    return next(event for event in reversed(world.events) if event.kind == "round_resolved")


class CombatPresentationTest(unittest.TestCase):
    def test_enemy_and_recipe_movesets_cover_the_catalogue(self):
        self.assertEqual(set(ENEMY_MOVESETS), set(ENEMIES) - {"training"})
        valid = {conversion["moveset"] for conversion in RECIPE_CONVERSIONS.values()}
        self.assertTrue(set(ENEMY_MOVESETS.values()) <= valid)
        self.assertTrue(all(entry.moveset in valid for entry in RECIPE_CATALOG.values()))
        self.assertEqual(ENEMY_MOVESETS["dungeon"], "slash")
        self.assertEqual(ENEMY_MOVESETS["boar"], "blunt")
        self.assertEqual(ENEMY_MOVESETS["fortress_castellan"], "two_handed")
        self.assertEqual(len(PROJECTILE_BASES), 10)

    def test_casts_are_distinct_and_repeatable_after_restore_without_using_combat_rng(self):
        def next_cast(world):
            enemy = world.combat.enemy_id
            world.combat.choices = {"hero": "magic", enemy: "defend"}
            before = world.rng.getstate()
            world._resolve_round(0)
            self.assertEqual(world.rng.getstate(), before)
            [cast] = last_round(world).details["spell"]
            self.assertEqual(cast["actor"], "hero")
            self.assertIn(cast["object"], PROJECTILE_BASES)
            return cast["object"]

        world = World(42)
        world.start_combat("rat", stats=(100, 4))
        first = next_cast(world)
        restored = load_world(json.loads(json.dumps(dump_world(world))))
        second, third = (next_cast(world), next_cast(world))
        self.assertEqual([second, third], [next_cast(restored), next_cast(restored)])
        self.assertEqual(len({first, second, third}), 3)

    def test_campaign_round_carries_worn_hero_companion_and_enemy_movesets(self):
        campaign = Campaign(42)
        campaign.location = "field"
        campaign._equip_upgrade("staff.cast.guild.2")
        member = next(actor for actor, profile in ADVENTURERS.items() if profile.specialization == "class_mage")
        solo = independent_campaign(campaign, member, ADVENTURERS[member])
        solo.world.hero.specialization = "class_mage"
        solo._equip_upgrade("staff.cast.guild.2")
        world = campaign.world
        enemy = world.start_combat("dungeon", stats=(100, 7), companions=(member,))
        world.combat.choices = {"hero": "first_aid", enemy: "attack"}
        world.combat.assistance = {member: "assist_spell"}
        world.tick = ROUND_TICKS - 1
        with patch.object(campaign, "_combat_choices"), patch("hero_remote.campaign.advance_outings"):
            campaign.advance(ROUND_TICKS * TICK_SECONDS)
        event = last_round(world)
        details = event.details
        self.assertEqual(details["movesets"], {"hero": "cast", member: "cast", enemy: "slash"})
        self.assertEqual(details["care"], {"hero": "bandage"})
        self.assertFalse(details["enemy_defeated"])
        self.assertFalse(details["hero_defeated"])
        [cast] = details["spell"]
        self.assertEqual(cast["actor"], member)
        fact = scene_for(event).fact
        self.assertIn(RECIPE_BASES[cast["object"]]["name"], fact)
        self.assertIn("перевязка", fact)
        self.assertIn("атака (клинок)", fact)

    def test_standalone_defeat_flags_and_training_dummy_without_moveset(self):
        world = World(42)
        enemy = world.start_combat("training", stats=(1, 0), companions=("helper",))
        world.combat.choices = {"hero": "attack"}
        world.combat.assistance = {"helper": "assist_heal"}
        world._resolve_round(0)
        details = last_round(world).details
        self.assertEqual(details["movesets"], {"hero": "blunt", "helper": "blunt"})
        self.assertNotIn(enemy, details["movesets"])
        self.assertEqual(details["spell"], [])
        self.assertEqual(details["care"], {"helper": "bandage"})
        self.assertIs(details["enemy_defeated"], True)
        self.assertIs(details["hero_defeated"], False)

    def test_victory_gesture_is_a_journal_and_memory_fact(self):
        campaign = Campaign(42)
        campaign.location = "field"
        mind = campaign.minds["hero"]
        mind.traits = replace(mind.traits, vanity=70)
        campaign._start_combat("training", 0)
        world = campaign.world
        world.actors[world.combat.enemy_id].hp = 1
        world.combat.choices = {"hero": "attack"}
        world.tick = ROUND_TICKS - 1
        with patch.object(campaign, "_combat_choices"), patch("hero_remote.campaign.advance_outings"):
            campaign.advance(ROUND_TICKS * TICK_SECONDS)
        event = next(event for event in world.events if event.kind == "victory_act")
        self.assertEqual((event.details["gesture"], event.details["clip"]), ("show", "cheering_2"))
        self.assertIn(event.details["name"], scene_for(event).fact)
        self.assertTrue(any(episode.outcome == "victory" and event.details["name"] in episode.tags
                            for episode in mind.recent))
        mind.traits = replace(mind.traits, vanity=30, greed=70)
        self.assertEqual(campaign._victory_act("boar")["clip"], "inspect_loot")
        self.assertEqual(campaign._victory_act("boss")["clip"], "cheering_2")
