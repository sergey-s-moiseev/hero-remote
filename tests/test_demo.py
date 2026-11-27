import unittest
from unittest.mock import patch

from hero_remote.decisions import CATALOG, Decision
from hero_remote.demo import simulate_combat


class CombatDemoTest(unittest.TestCase):
    def test_two_defensive_characters_reconsider_after_stalemate(self):
        def prefer_defense(observation):
            action = "defend" if "defend" in observation.actions else "attack"
            return Decision(action, CATALOG[action])

        with patch("hero_remote.demo.choose", prefer_defense):
            world, _ = simulate_combat(326)
        self.assertIsNone(world.combat)
        blocked = [event for event in world.events if event.kind == "action_blocked"]
        self.assertEqual({e.actor_id for e in blocked}, {"hero", "training-1"})
        self.assertEqual(blocked[0].tick, 18)
