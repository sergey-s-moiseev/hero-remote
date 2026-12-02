from unittest import TestCase
from unittest.mock import patch

from hero_remote.campaign import Campaign
from hero_remote.spellbook import ATTACK_EFFECTS, BOOKS, best_spell, study_choice
from hero_remote.store import dump_campaign, load_campaign
from hero_remote.world import World


class SpellbookTest(TestCase):
    def test_catalogues_have_fifty_distinct_lessons_and_icons_per_class(self):
        for book in BOOKS.values():
            self.assertEqual(len(book), 50)
            self.assertEqual(len({spell.id for spell in book}), 50)
            self.assertEqual({spell.icon for spell in book}, set(range(50)))
            self.assertEqual((book[0].level, book[-1].level), (1, 60))

    def test_training_checks_level_then_charges_once_with_instructor(self):
        campaign = Campaign(14)
        hero = campaign.world.hero
        hero.specialization = "class_mage"
        hero.level, hero.gold = 3, 10_000
        hero.learned_spells.append("household_spell")
        self.assertFalse(campaign._buy_spell_lesson())
        campaign.location = "guild_training"
        campaign.world.paused = False
        gold = hero.gold
        with patch.object(campaign, "_npc_at_office", return_value=False):
            self.assertFalse(campaign._buy_spell_lesson())
        with patch.object(campaign, "_npc_at_office", return_value=True):
            lesson = campaign._next_spell_lesson()
            self.assertLessEqual(lesson.level, hero.level)
            self.assertTrue(campaign._buy_spell_lesson())
            self.assertIsNone(campaign._next_spell_lesson())
        self.assertEqual(hero.gold, gold - lesson.cost)
        self.assertIn(lesson.id, hero.learned_spells)
        saved = dump_campaign(campaign)
        saved["world"]["actors"]["hero"]["requested_spell"] = "mage_ward_10"
        restored = load_campaign(saved).world.hero
        self.assertEqual(restored.learned_spells, ["household_spell", lesson.id])
        self.assertEqual(restored.last_spell_lesson_tick, hero.last_spell_lesson_tick)

    def test_study_prefers_observed_guard_counter_and_respects_budget(self):
        campaign = Campaign(14)
        hero = campaign.world.hero
        hero.specialization, hero.level = "class_mage", 3
        mind = campaign.minds["hero"]
        self.assertIsNone(study_choice(hero, mind, 11))
        self.assertEqual(study_choice(hero, mind, 20).effect, "damage")
        mind.combat_lessons["rat"] = {"guard"}
        self.assertEqual(study_choice(hero, mind, 20).effect, "pierce")

    def test_tactics_prefer_piercing_against_a_guard(self):
        hero = World().hero
        hero.specialization, hero.level = "class_mage", 60
        hero.learned_spells = ["mage_damage_10", "mage_pierce_10"]
        self.assertEqual(best_spell(hero, ATTACK_EFFECTS).effect, "damage")
        self.assertEqual(best_spell(hero, ATTACK_EFFECTS, guarded=True).effect, "pierce")

    def test_learned_attack_consumes_cast_and_appears_in_round(self):
        world = World()
        world.hero.specialization, world.hero.level = "class_healer", 60
        world.hero.learned_spells = ["healer_radiance_10"]
        enemy = world.start_combat("rat", 0, stats=(300, 7))
        self.assertIn("magic", world.combat_options("hero"))
        fight = world.combat
        fight.choices.update({"hero": "magic", enemy: "defend"})
        damage = world.attack_damage(world.hero, world.actors[enemy], "magic", True)
        world._resolve_round(1)
        event = next(event for event in world.events if event.kind == "round_resolved")
        self.assertEqual(event.details["spellbook_casts"], {"hero": "healer_radiance_10"})
        self.assertEqual(event.details["damage"][enemy], damage)
        self.assertNotIn("magic", world.combat_options("hero"))

    def test_backline_caster_can_cast_while_frontline_takes_retaliation(self):
        world = World()
        world.hero.specialization = "class_mage"
        enemy = world.start_combat("rat", 0, stats=(300, 10), companions=("tank", "caster"))
        fight = world.combat
        fight.choices.update({"hero": "attack", enemy: "attack"})
        support = World().hero
        support.specialization, support.level = "class_healer", 60
        support.learned_spells = ["healer_radiance_10"]
        fight.rear_line.extend(("hero", "caster"))
        fight.assistance.update(tank="assist_attack", caster=world.set_support_spell("caster", support, "assist_attack"))
        world._resolve_round(1)
        event = next(event for event in world.events if event.kind == "round_resolved")
        self.assertEqual(set(event.details["companion_damage"]), {"tank"})
        self.assertEqual(event.details["spellbook_casts"], {"caster": "healer_radiance_10"})
        self.assertGreater(fight.support_spell_ready["caster"], fight.round_id)
