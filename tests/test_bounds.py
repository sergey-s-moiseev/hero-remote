"""Ограничения растущих структур и мелкие исправления корректности."""
from types import SimpleNamespace
import unittest

from hero_remote.campaign_map import next_hop
from hero_remote.decisions import ACTION_CATALOG, Mind, choose
from hero_remote.narrative import NarrativeJournal
from hero_remote.policy import Context, POLICY_RULES_VERSION
from hero_remote.postgres import _psycopg_placeholders
from hero_remote.routing import Budget, DecisionRouter, Rate
from hero_remote.world import World


class MindSeenBoundTest(unittest.TestCase):
    def test_seen_is_bounded_and_order_stays_monotonic(self):
        mind = Mind("hero")
        total = Mind.SEEN_LIMIT + 100
        for index in range(total):
            mind.remember(f"event-{index}", "victory")
        self.assertEqual(len(mind._seen), Mind.SEEN_LIMIT)
        self.assertNotIn("event-0", mind._seen)
        self.assertEqual(mind._seen[f"event-{total - 1}"], total)
        orders = [episode.order for episode in mind.recent]
        self.assertEqual(orders, sorted(orders))
        self.assertEqual(orders[-1], total)

    def test_counter_restored_from_loaded_seen(self):
        mind = Mind("hero")
        mind._seen = {"old": 7}  # как store.load_mind: прямое присваивание
        mind.remember("new", "victory")
        self.assertEqual(mind._seen["new"], 8)

    def test_belief_survives_eviction_of_supporting_events(self):
        mind = Mind("hero")
        for index in range(3):
            mind.remember(f"sign-{index}", "positive_sign", ("chest",), interpretation_id="approval")
        self.assertTrue(mind.beliefs[("chest", "approval")].established)
        for index in range(Mind.SEEN_LIMIT + 10):
            mind.remember(f"filler-{index}", "victory")
        self.assertNotIn("sign-0", mind._seen)
        # Вытесненные подтверждения считаются древними, но не роняют запись.
        mind.remember("sign-new", "positive_sign", ("chest",), interpretation_id="approval")
        self.assertIn(("chest", "approval"), mind.beliefs)


class NarrativeWorldBoundTest(unittest.TestCase):
    def test_worlds_evicted_as_a_whole(self):
        journal = NarrativeJournal()
        for index in range(NarrativeJournal.WORLD_CACHE_LIMIT + 6):
            journal._publish(f"world-{index}", 1, "строка")
        self.assertEqual(len(journal._published), NarrativeJournal.WORLD_CACHE_LIMIT)
        self.assertNotIn("world-0", journal._published)
        self.assertNotIn("world-0", journal._recent_lines)
        self.assertIn(f"world-{NarrativeJournal.WORLD_CACHE_LIMIT + 5}", journal._published)

    def test_pending_world_is_not_evicted(self):
        journal = NarrativeJournal()
        journal._publish("world-0", 1, "строка")
        journal._pending = ("world-0", 2)
        for index in range(1, NarrativeJournal.WORLD_CACHE_LIMIT + 6):
            journal._publish(f"world-{index}", 1, "строка")
        self.assertIn("world-0", journal._published)
        self.assertNotIn("world-1", journal._published)
        self.assertLessEqual(len(journal._published), NarrativeJournal.WORLD_CACHE_LIMIT)


class WorldSignsBoundTest(unittest.TestCase):
    def test_signs_are_bounded_and_dedup_window_survives(self):
        world = World(seed=1)
        total = World.SIGNS_LIMIT + 44
        for index in range(total):
            world.pending_sign = None
            world.prana = 100
            world.tick = world.sign_ready_tick
            world.intervene("positive", f"request-{index}", 0)
        self.assertEqual(len(world._signs), World.SIGNS_LIMIT)
        self.assertNotIn("request-0", world._signs)
        recent = f"request-{total - 1}"
        self.assertIs(world.intervene("positive", recent, 0), world._signs[recent])


class RouterSeenBoundTest(unittest.TestCase):
    def test_seen_window_is_bounded_fifo(self):
        router = DecisionRouter(
            SimpleNamespace(model="m", max_output_tokens=10,
                            input_bound=lambda obs, decision_id: 10,
                            decide=lambda obs, decision_id, timeout: None),
            None,
            budget=Budget("100"), rates={"jev": Rate("0", "0")},
            monotonic=lambda: 0.0, wall_time=lambda: 0.0,
        )
        obs = SimpleNamespace(actor_id="hero")
        total = DecisionRouter.SEEN_LIMIT + 10
        for index in range(total):
            router.decide(obs, f"decision-{index}")
        self.assertEqual(len(router._seen), DecisionRouter.SEEN_LIMIT)
        self.assertNotIn(("bench", "decision-0"), router._seen)
        # Вытеснутый id больше не считается дублем.
        result = router.decide(obs, "decision-0")
        self.assertNotEqual(result.reason, "duplicate_or_pending")

    def test_attempt_uses_policy_rules_version(self):
        self.assertEqual(Context("e", "t", "i", "low").rules_version, POLICY_RULES_VERSION)


class NextHopTest(unittest.TestCase):
    def test_unreachable_destination_returns_start(self):
        plan = SimpleNamespace(neighbors={"dungeon_landing": ()})
        self.assertEqual(next_hop("dungeon_landing", "nowhere", plan), "dungeon_landing")


class PostgresPlaceholdersTest(unittest.TestCase):
    def test_question_marks_replaced_only_outside_strings(self):
        sql = "SELECT ?, 'a?b', 'it''s ?', ?"
        self.assertEqual(_psycopg_placeholders(sql), "SELECT %s, 'a?b', 'it''s ?', %s")

    def test_storage_keeps_transaction_and_close_methods(self):
        from hero_remote.postgres import PostgresStorage

        self.assertTrue(callable(PostgresStorage.transaction))
        self.assertTrue(callable(PostgresStorage.close))


class ChooseScoreCoverageTest(unittest.TestCase):
    def test_choose_scores_every_catalog_action(self):
        mind = Mind("hero")
        observation = mind.observe("combat", "hunt", {}, tuple(ACTION_CATALOG))
        self.assertIn(choose(observation).action_id, ACTION_CATALOG)


if __name__ == "__main__":
    unittest.main()
