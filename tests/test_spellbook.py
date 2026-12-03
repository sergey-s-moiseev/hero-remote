from unittest import TestCase
from unittest.mock import patch

from hero_remote.campaign import Campaign
from hero_remote.combat_resources import CLASS_COSTS, resource_status
from hero_remote.hero_tactics import conserve_resource, remember_resource
from hero_remote.solo_adventures import outing_snapshot
from hero_remote.spellbook import ATTACK_EFFECTS, BOOKS, best_spell, study_choice
from hero_remote.store import dump_campaign, dump_world, load_campaign, load_world
from hero_remote.world import Actor, World


class SpellbookTest(TestCase):
    def test_character_can_cast_different_affordable_spells_in_comparable_rounds(self):
        actor = Actor("hero", "hero", 100, 100, 8, level=10, specialization="class_mage",
                      learned_spells=["mage_damage_1", "mage_pierce_1", "mage_swift_1"])
        spells = {best_spell(actor, ATTACK_EFFECTS, mana=7, variety=(seed, 50, 80, 50)).id for seed in range(30)}
        self.assertEqual(spells, {"mage_pierce_1", "mage_swift_1"})

    def test_catalogues_have_fifty_distinct_lessons_and_icons_per_class(self):
        for book in BOOKS.values():
            self.assertEqual(len(book), 50)
            self.assertEqual(len({spell.id for spell in book}), 50)
            self.assertEqual({spell.icon for spell in book}, set(range(50)))
            self.assertEqual((book[0].level, book[-1].level), (1, 60))
            self.assertTrue(all(0 < spell.mana_cost <= 24 + spell.level // 2 for spell in book))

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

    def test_resolved_spell_uses_the_current_guard_and_charges_that_spell(self):
        for enemy_action, previous, expected in (
            ("defend", "attack", "mage_pierce_10"),
            ("attack", "defend", "mage_damage_10"),
        ):
            with self.subTest(enemy_action=enemy_action):
                world = World()
                world.hero.specialization, world.hero.level = "class_mage", 60
                world.hero.learned_spells = ["mage_damage_10", "mage_pierce_10"]
                enemy = world.start_combat("rat", 0, stats=(300, 7))
                world.combat.previous_actions[enemy] = previous
                world.combat.choices.update({"hero": "magic", enemy: enemy_action})
                world._resolve_round(1)
                event = next(event for event in world.events if event.kind == "round_resolved")
                self.assertEqual(event.details["spellbook_casts"]["hero"], expected)
                spell = next(spell for spell in BOOKS["class_mage"] if spell.id == expected)
                self.assertEqual(event.details["resources_spent"]["hero"], spell.mana_cost)

    def test_mending_enemy_prioritizes_affordable_interrupt_over_raw_damage(self):
        hero = World().hero
        hero.specialization, hero.level = "class_mage", 60
        hero.learned_spells = ["mage_damage_10", "mage_interrupt_1"]
        self.assertEqual(best_spell(hero, ATTACK_EFFECTS, interrupt=True).id, "mage_interrupt_1")

    def test_visible_solo_cast_expires_after_its_round(self):
        campaign = Campaign(14)
        campaign.location = "forest"
        world = campaign.world
        world.hero.specialization, world.hero.level = "class_mage", 60
        world.hero.learned_spells = ["mage_damage_1"]
        enemy = world.start_combat("boar", 0, stats=(300, 7))
        world.combat.choices.update({"hero": "magic", enemy: "defend"})
        world._resolve_round(1)
        self.assertEqual(outing_snapshot(campaign)["cast"]["id"], "mage_damage_1")
        world.tick += 5
        self.assertNotIn("cast", outing_snapshot(campaign))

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
        self.assertEqual(event.details["resources_spent"], {"hero": BOOKS["class_healer"][-1].mana_cost})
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
        self.assertEqual(world.combat_resource(support, member="caster")["current"],
                         resource_status(support)["max"] - event.details["resources_spent"]["caster"] + 2)

    def test_combat_resource_depletes_regenerates_and_survives_reload(self):
        world = World()
        hero = world.hero
        hero.specialization, hero.level = "class_mage", 60
        hero.learned_spells = ["mage_damage_10", "mage_damage_1"]
        enemy = world.start_combat("rat", stats=(1_000, 1))
        fight = world.combat
        fight.resources["hero"] = (12, fight.round_id)
        self.assertEqual(world.hero_spell("magic").id, "mage_damage_1")
        fight.choices.update(hero="magic", **{enemy: "defend"})
        world._resolve_round(1)
        restored = load_world(dump_world(world))
        self.assertEqual(restored.combat_resource()["current"], 5)
        restored.hero.next_ability_round = 0
        self.assertNotIn("magic", restored.combat_options("hero"))
        self.assertIn("attack", restored.combat_options("hero"))
        restored.combat.round_id += 2
        self.assertIn("magic", restored.combat_options("hero"))

    def test_knight_uses_might_and_spends_only_on_resolution(self):
        world = World()
        world.hero.specialization = "class_knight"
        world.hero.learned_spells = ["flint_spark"]
        enemy = world.start_combat("rat", stats=(300, 1))
        pool = world.combat_resource()
        self.assertEqual(pool["kind"], "might")
        self.assertTrue(world.submit("hero", world.combat_token("hero"), "magic", 0))
        self.assertEqual(world.combat_resource(), pool)
        world.combat.choices[enemy] = "defend"
        world._resolve_round(1)
        cost = CLASS_COSTS["class_knight"]["magic"]
        self.assertEqual(world.events[-1].details["resources_spent"], {"hero": cost})
        self.assertEqual(world.combat_resource()["current"], pool["max"] - cost + 1)

    def test_wasted_resource_teaches_conservation_against_same_enemy(self):
        mind = Campaign(14).minds["hero"]
        facts = {"hp": 30, "incoming_damage": 5, "attack_damage": {"attack": 8, "magic": 11},
                 "resource": {"kind": "mana", "current": 12, "max": 24}, "resource_costs": {"magic": 8}}
        self.assertIsNone(conserve_resource(facts, ()))
        remember_resource(mind, "round:1", "warden", "magic", 8, 1)
        self.assertEqual(conserve_resource(facts, mind.combat_lessons["warden"]), "attack")
        self.assertEqual(mind.recollections(("warden",), related_only=True)[0].outcome, "resource_wasted")
