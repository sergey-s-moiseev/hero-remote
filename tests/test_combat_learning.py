import json
import unittest
from unittest.mock import patch

from hero_remote.campaign import ADVENTURERS, Campaign, Quest
from hero_remote.decisions import Decision
from hero_remote.hero_tactics import combat_prior
from hero_remote.inventory import add
from hero_remote.journal import recent_feed
from hero_remote.learning import EPSILON, MAX_DELTA, PRIOR_SCORE_SCALE, WARMUP_SECONDS
from hero_remote.learning_student import np
from hero_remote.solo_adventures import independent_campaign
from hero_remote.store import dump_campaign, load_campaign
from hero_remote.world import ROUND_TICKS, TICK_SECONDS


def familiar_hunt(seed):
    campaign = Campaign(seed)
    campaign.location = "creek"
    campaign.pastime = {"action": "hunt_creek", "target": "creek", "until": 0}
    campaign.world.hero.hp = 95
    add(campaign.backpack, "potion")
    campaign.world.hero.potions = 2
    campaign.minds["hero"].remember("before", "victory", ("creek", "rat"))
    campaign._start_combat("rat", 0)
    return campaign


class CombatLearningTest(unittest.TestCase):
    def test_residual_cannot_replace_a_stronger_tactical_attack(self):
        campaign = Campaign(0)
        observation = campaign._observation("hero", "combat", "survive",
                                            {"attack_damage": {"attack": 6, "magic": 7}},
                                            ("attack", "magic"), ())
        scores = combat_prior(observation, Decision("magic", "magic"))
        self.assertGreater((scores["magic"] - scores["attack"]) / PRIOR_SCORE_SCALE, 2 * MAX_DELTA)

    def test_safe_hunt_opens_rare_actions_without_changing_prior_options(self):
        campaign = familiar_hunt(42)

        with patch.object(campaign, "_learning_choose", side_effect=lambda obs, prior, *_args, **_kw:
                          (prior, None, None)) as learning:
            campaign._combat_choices(0)
        [(observation, prior, scores), settings] = learning.call_args
        self.assertIn("flee", observation.actions)
        self.assertNotIn("flee", scores)
        self.assertEqual(settings["explore"], ("defend", "potion", "flee"))
        self.assertEqual(campaign.world.combat.choices["hero"], prior.action_id)

        campaign.quest = Quest(7, "creek", "accepted", 2)
        fight = campaign.world.combat
        enemy = campaign.world.actors[fight.enemy_id]
        legal = campaign.world.combat_options("hero")
        self.assertEqual(campaign._combat_probe_options(fight, enemy, {"incoming_damage": 3},
                                                        legal, legal, (), None), ())

    def test_only_the_authoritative_revision_resolves_and_logs_practice(self):
        campaign = Campaign(42)
        campaign.location = "field"
        campaign._start_combat("training", 0)
        probe = (Decision("defend", "safety"), "exploration")
        with (patch.object(campaign, "_learning_choose",
                           side_effect=[(*probe, ("hero", 1)), (*probe, ("hero", 2))]),
              patch.object(campaign, "_learning_settle") as settle,
              patch.object(campaign, "_learning_discard") as discard):
            campaign._combat_choices(0)
            campaign.world.set_paused(True, 0)
            campaign.world.set_paused(False, 0)
            for tick in range(1, ROUND_TICKS + 1):
                campaign.advance(tick * TICK_SECONDS)

        discard.assert_called_once_with(("hero", 1))
        settle.assert_called_once_with(("hero", 2), defeat=False, extra={"damage_dealt": 0, "escaped": False})
        [practice] = [row for row in recent_feed(campaign.world.events) if row["kind"] == "combat_practice"]
        self.assertEqual(practice["details"]["action"], "defend")
        self.assertEqual(practice["episode"]["id"], "battle:1")

    @unittest.skipIf(np is None, "requires NumPy")
    def test_seeded_epsilon_probes_record_distinct_round_outcomes(self):
        for seed, action in ((49, "flee"), (100, "potion"), (311, "defend")):
            with self.subTest(action=action):
                campaign = familiar_hunt(seed)
                campaign.learning.enabled = True
                campaign.learning.epsilon = EPSILON
                state = campaign.learning.for_actor("hero")
                state.seconds = WARMUP_SECONDS
                for tick in range(1, ROUND_TICKS + 1):
                    campaign.advance(tick * TICK_SECONDS)

                row = state.rows[1]
                self.assertEqual((row["action"], row["source"]), (action, "exploration"))
                outcome = row["outcome"]
                self.assertGreater(outcome["seconds"], 0)
                self.assertEqual(outcome["potions"], -int(action == "potion"))
                self.assertEqual(outcome["damage_dealt"], 0)
                [round_event] = [event for event in campaign.world.events if event.kind == "round_resolved"]
                self.assertEqual(outcome["escaped"], "hero" in round_event.details["escaped"])

    def test_solo_and_hired_rounds_are_kept_for_the_same_character_after_reload(self):
        campaign = Campaign(42)
        member = "party_vara"
        solo = independent_campaign(campaign, member, ADVENTURERS[member])
        campaign.adventurer_stock[member]["outing"] = True
        solo.location = "field"
        solo._start_combat("training", 0)
        solo.world.actors[solo.world.combat.enemy_id].hp = 1
        for tick in range(1, ROUND_TICKS + 1):
            campaign.advance(tick * TICK_SECONDS)

        campaign.adventurer_stock[member]["outing"] = False
        campaign.party = [member]
        campaign.location = "forest"
        campaign._start_combat("forest", ROUND_TICKS * TICK_SECONDS)
        for tick in range(ROUND_TICKS + 1, 2 * ROUND_TICKS + 1):
            campaign.advance(tick * TICK_SECONDS)

        solo.world.events.clear()
        restored = load_campaign(json.loads(json.dumps(dump_campaign(campaign))))
        state = restored.learning.for_actor(member)
        completed_rounds = {row["situation"]: row for row in state.rows.values()
                            if row["kind"] == "combat" and row["outcome"] is not None}
        self.assertEqual(set(completed_rounds), {"combat", "party_combat"})
        self.assertEqual(completed_rounds["combat"]["episode_id"], f"combat:{member}:1")
        self.assertEqual(completed_rounds["party_combat"]["episode_id"], "combat:hero:1")
