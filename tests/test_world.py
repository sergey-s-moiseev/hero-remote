import unittest

from hero_remote.progression import LEVEL_XP, MAX_HERO_LEVEL
from hero_remote.world import HEALING_COOLDOWN_TICKS, ROUND_TICKS, SIGN_COOLDOWN_TICKS, TICK_SECONDS, World


class WorldTests(unittest.TestCase):
    def setUp(self):
        self.world = World(seed=42)

    def ticks(self, count):
        for _ in range(count):
            self.world.advance((self.world.tick + 1) / 4)

    def submit(self, actor, action):
        world = self.world
        return world.submit(actor, world.combat_token(actor), action, world.tick / 4)

    def test_experience_keeps_remainder_and_stops_at_level_60(self):
        world = self.world
        world.award_xp(105)
        self.assertEqual((3, 5, 90), (world.hero.level, world.hero.xp, world.hero.next_level_xp))
        world.hero.level = 20
        self.assertEqual(88674, world.hero.next_level_xp)
        world.hero.level = MAX_HERO_LEVEL - 1
        world.award_xp(world.hero.next_level_xp + 7)
        self.assertEqual((60, 12, None), (world.hero.level, world.hero.xp, world.hero.next_level_xp))
        self.assertEqual(0, world.award_xp(900))
        self.assertEqual(12, world.hero.xp)

    def test_level_curve_is_increasing_and_matches_modeled_pace(self):
        self.assertTrue(all(right > left for left, right in zip(LEVEL_XP, LEVEL_XP[1:])))
        bands = ((1, 10, 900), (10, 20, 2200), (20, 30, 2700), (30, 45, 3600), (45, 60, 4500))
        modeled_hours = sum(sum(LEVEL_XP[first - 1:last - 1]) / hourly for first, last, hourly in bands)
        self.assertLess(abs(modeled_hours - 5150), 5150 * .25)

    def test_barrier_waits_then_uses_one_defense(self):
        world = self.world
        enemy = world.start_combat("forest", stats=(30, 5))
        self.assertTrue(self.submit("hero", "attack"))
        self.assertFalse(self.submit("hero", "flee"))
        self.ticks(11)
        self.assertEqual(30, world.actors[enemy].hp)
        self.assertFalse(world.submit(enemy, world.combat_token(enemy), "attack", 3))
        self.ticks(1)
        self.assertEqual(26, world.actors[enemy].hp)
        self.assertEqual(100, world.hero.hp)
        self.assertEqual([enemy], [e.actor_id for e in world.events if e.kind == "decision_timeout"])

    def test_training_dummy_cannot_act_and_round_resolves_after_the_hero_hits(self):
        world = self.world
        enemy = world.start_combat()
        for action in ("attack", "defend", "flee"):
            self.assertFalse(self.submit(enemy, action))
        self.assertFalse(self.submit("hero", "flee"))
        self.assertTrue(self.submit("hero", "attack"))
        self.ticks(ROUND_TICKS)
        result = world.events[-1]
        self.assertEqual(result.kind, "round_resolved")
        self.assertEqual(result.details["choices"], {"hero": "attack", enemy: "idle"})
        self.assertEqual(result.details["damage"], {enemy: 8})
        self.assertFalse(result.details["escaped"])

    def test_knight_spells_use_magic_and_share_the_class_cooldown(self):
        world = self.world
        world.hero.specialization = "class_knight"
        enemy = world.start_combat("forest", stats=(60, 2))
        self.assertNotIn("magic", world.combat_options("hero"))
        world.hero.aptitudes["magic"] = 4
        world.hero.hp = 70
        self.assertNotIn("magic", world.combat_options("hero"))
        world.hero.learned_spells = ["flint_spark", "word_of_resolve"]
        self.assertTrue({"strike", "magic", "first_aid"} <= set(world.combat_options("hero")))
        self.assertTrue(self.submit("hero", "magic"))
        self.assertTrue(self.submit(enemy, "defend"))
        self.ticks(ROUND_TICKS)
        self.assertEqual(world.events[-1].details["spell"], [{"actor": "hero", "object": "knight_spark"}])
        self.assertFalse({"strike", "magic", "first_aid"} & set(world.combat_options("hero")))

        world.combat.round_id = world.hero.next_ability_round
        self.assertTrue(self.submit("hero", "first_aid"))
        self.assertTrue(self.submit(enemy, "defend"))
        self.ticks(ROUND_TICKS)
        self.assertEqual(world.events[-1].details["care"], {"hero": "knight_ward"})
        self.assertEqual(world.hero.hp, 75)

    def test_pause_freezes_world_and_rejects_pre_pause_tokens(self):
        world = self.world
        enemy = world.start_combat()
        old = world.combat_token(enemy)
        self.assertTrue(self.submit("hero", "attack"))
        world.set_paused(True, 1)
        world.advance(100)
        self.assertEqual(0, world.tick)
        world.set_paused(False, 100)
        self.assertFalse(world.submit(enemy, old, "attack", 101))
        self.assertEqual({}, world.combat.choices)
        for i in range(1, 12):
            world.advance(100 + i / 4)
        self.assertEqual(1, world.combat.round_id)
        world.advance(103)
        self.assertEqual(2, world.combat.round_id)

    def test_simultaneous_kill_applies_reward_before_penalty(self):
        world = self.world
        enemy = world.start_combat("boss")
        world.actors[enemy].hp = 8
        world.hero.hp = 11
        self.submit("hero", "attack")
        self.submit(enemy, "attack")
        self.ticks(5)
        self.assertEqual(8, world.actors[enemy].hp)
        self.ticks(1)
        self.assertIsNone(world.combat)
        self.assertEqual(63, world.hero.gold)
        self.assertEqual(2, world.hero.level)
        self.assertEqual(0, world.hero.hp)
        self.assertEqual(1, world.hero.trips)
        self.ticks(240)
        self.assertEqual(1, world.hero.hp)
        self.assertEqual(0, world.recovery_end_tick)
        self.assertEqual("hospital", world.events[-1].details["location"])
        self.assertEqual(1, sum(e.kind == "victory" for e in world.events))

    def test_boss_gold_bonus_is_paid_once_even_if_the_hero_fights_again(self):
        world = self.world
        for now in (0, 2):
            enemy = world.start_combat("boss", now, stats=(1, 1))
            world.combat.choices = {"hero": "attack", enemy: "defend"}
            world._resolve_round(now)
        rewards = [event.details["gold"] for event in world.events if event.kind == "victory"]
        self.assertEqual(rewards, [world.balance.first_boss_gold, 0])

    def test_replaying_a_sign_and_its_reaction(self):
        world = self.world
        first = world.intervene("positive", "a", 0)
        self.assertEqual(first, world.intervene("positive", "a", 0))
        self.assertEqual(25, world.hero.gold)
        self.assertEqual(75, world.prana)
        self.assertTrue(world.interpret("approval", first.seq))
        self.assertEqual(world.sign_ready_tick * TICK_SECONDS, 15 * 60)
        self.ticks(SIGN_COOLDOWN_TICKS - 1)
        self.assertIsNone(world.intervene("negative", "b", world.tick * TICK_SECONDS))
        self.assertEqual(75, world.prana)
        self.ticks(1)
        second = world.intervene("negative", "b", world.tick * TICK_SECONDS)
        self.assertIsNotNone(second)
        self.assertFalse(world.interpret("approval", first.seq))
        self.assertEqual(second, world.pending_sign)
        self.assertTrue(world.interpret("trial", second.seq))

    def test_healing_potion_and_positive_sign_are_capped_and_temple_sign_does_not_heal(self):
        world = self.world
        hero = world.hero
        hero.hp, hero.max_hp = 20, 105
        hero.guild_training = 3
        hero.skill_bonuses["healing"] = 8
        self.assertTrue(world.drink_potion(hero))
        self.assertEqual(hero.hp, 25)
        sign = world.intervene("positive", "during_cooldown", 0)
        self.assertEqual(sign.details["effect"], "gold_gain")
        self.assertEqual(hero.hp, 25)
        world.interpret("approval", sign.seq)
        self.ticks(SIGN_COOLDOWN_TICKS)
        sign = world.intervene("positive", "outside", 0)
        self.assertEqual(sign.details["effect"], "heal")
        self.assertEqual(hero.hp, 30)
        world.interpret("approval", sign.seq)
        self.ticks(SIGN_COOLDOWN_TICKS)
        sign = world.intervene("positive", "temple", 10, location="temple")
        self.assertEqual(sign.details["effect"], "gold_gain")
        self.assertEqual(hero.hp, 30)

    def test_elite_mend_restores_its_full_amount_during_hero_healing_cooldown(self):
        world = self.world
        enemy_id = world.start_combat("warden", group_required=True)
        enemy = world.actors[enemy_id]
        enemy.hp = 40
        world.combat.round_id = 3
        world.start_healing_cooldown()
        self.submit("hero", "defend")
        self.submit(enemy_id, "defend")

        self.ticks(ROUND_TICKS)

        self.assertEqual(enemy.hp, 40 + 7 + 2 * enemy.level)
        self.assertEqual(world.healing_ready_tick, HEALING_COOLDOWN_TICKS)

    def test_sign_reopens_combat_decisions_with_original_deadline(self):
        world = self.world
        enemy = world.start_combat("forest", stats=(30, 5))
        token = world.combat_token("hero")
        self.assertTrue(self.submit("hero", "attack"))
        self.ticks(10)
        world.intervene("negative", "shock", 2.5)
        self.assertFalse(world.submit("hero", token, "attack", 2.5))
        self.ticks(2)
        self.assertEqual(2, world.combat.round_id)
        self.assertEqual(30, world.actors[enemy].hp)

    def test_class_can_be_deferred_only_twice_on_distinct_trips(self):
        world = self.world
        world.hero.trips = 3
        for trips in (4, 5):
            self.assertTrue(world.select_class("defer_class"))
            self.assertFalse(world.class_options())
            world.location = "forest"
            world.return_to_town()
            self.assertEqual(trips, world.hero.trips)
        self.assertFalse(world.select_class("defer_class"))
        self.assertTrue(world.select_class("class_mage"))
        world.start_combat()
        self.assertNotIn("magic", world.combat_options("hero"))
        self.assertNotIn("strike", world.combat_options("hero"))
