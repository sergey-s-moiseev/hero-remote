import json
import unittest

from hero_remote.campaign import Campaign
from hero_remote.decisions import Outlook, Traits
from hero_remote.enemy_behavior import SPECIES_TEMPER
from hero_remote.store import dump_world, load_world
from hero_remote.world import ENEMIES, ROUND_TICKS, TICK_SECONDS, World


class EnemyBehaviorTest(unittest.TestCase):
    def test_active_enemies_have_temperaments_and_two_boars_can_choose_differently(self):
        self.assertEqual(set(SPECIES_TEMPER), set(ENEMIES) - {"training"})
        actions = []
        for bravery, prudence in ((15, 74), (80, 40)):
            campaign = Campaign(42)
            campaign.location = "forest"
            campaign._start_combat("boar", 0)
            world = campaign.world
            fight = world.combat
            enemy = world.actors[fight.enemy_id]
            mind = campaign.minds[fight.enemy_id]
            mind.traits = Traits(bravery=bravery)
            mind.outlook = Outlook(prudence=prudence)
            enemy.hp = enemy.max_hp // 2
            fight.round_id = 2
            fight.previous_actions = {enemy.actor_id: "attack", "hero": "strike"}
            fight.previous_damage = {enemy.actor_id: enemy.max_hp // 4}

            campaign._combat_choices(.25)

            actions.append(fight.choices[fight.enemy_id])
        self.assertEqual(actions, ["defend", "attack"])

    def test_resolved_round_context_survives_restore(self):
        world = World(42)
        enemy = world.start_combat("rat")
        world.submit("hero", world.combat_token("hero"), "attack", 0)
        world.submit(enemy, world.combat_token(enemy), "defend", 0)
        for tick in range(1, ROUND_TICKS + 1):
            world.advance(tick * TICK_SECONDS)

        restored = load_world(json.loads(json.dumps(dump_world(world))))

        facts = restored.enemy_combat_facts()
        self.assertEqual((facts["round"], facts["previous_action"], facts["opponent_previous_action"]),
                         (2, "defend", "attack"))
        self.assertGreater(facts["previous_damage_taken"], 0)
        self.assertEqual(restored.combat.choices, {})

    def test_boss_uses_his_previous_defeat_when_under_pressure(self):
        campaign = Campaign(42)
        campaign.location = "boss_room"
        campaign._start_combat("boss", 0)
        world = campaign.world
        enemy = world.actors["boss"]
        enemy.hp = enemy.max_hp // 2
        campaign.minds["boss"].remember("earlier:1", "defeat", ("hero",), important=True)
        fight = world.combat
        fight.round_id = 2
        fight.previous_actions = {enemy.actor_id: "attack", "hero": "strike"}
        fight.previous_damage = {enemy.actor_id: 15}

        campaign._combat_choices(.25)

        self.assertFalse(world.enemy_combat_facts()["exit_available"])
        self.assertEqual(fight.choices[enemy.actor_id], "defend")
