from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from hero_remote.campaign import ATTENTION_TICKS, LOW_PRANA_TRUST_TICKS, Campaign
from hero_remote.narrative import scene_for
from hero_remote.session import TRUST_DECAY_SECONDS, SessionStore
from hero_remote.store import dump_campaign, load_campaign
from hero_remote.world import RECOVERY_TICKS, TICK_SECONDS


class HospitalAndPrayerTest(unittest.TestCase):
    def test_treatment_is_capped_and_only_a_successful_treatment_costs_gold(self):
        campaign = Campaign()
        campaign.location = "hospital"
        hero = campaign.world.hero
        hero.hp = 50
        self.assertTrue(campaign._rest())
        self.assertEqual((hero.hp, hero.gold, campaign.world.prana), (55, 19, 100))
        self.assertFalse(campaign._rest())
        self.assertEqual((hero.hp, hero.gold), (55, 19))
        campaign.world.tick = campaign.world.healing_ready_tick
        hero.hp = 98
        self.assertTrue(campaign._rest())
        self.assertEqual((hero.hp, hero.gold), (100, 18))

    def test_penniless_hero_resumes_recovery_in_hospital_and_can_reach_the_temple(self):
        campaign = Campaign()
        campaign.location = "temple"
        campaign.world.hero.hp = campaign.world.hero.gold = 0
        campaign.world.recovery_end_tick = RECOVERY_TICKS
        campaign = load_campaign(dump_campaign(campaign))
        world = campaign.world
        self.assertEqual(campaign.location, "hospital")
        world.set_paused(False, 0)
        for tick in range(1, RECOVERY_TICKS + 400):
            campaign.advance(tick * TICK_SECONDS)
            if world.events and world.events[-1].kind == "prayer":
                break
        self.assertEqual((campaign.location, world.hero.hp, world.hero.gold), ("temple", 11, 0))
        self.assertFalse(any(e.kind == "hospital_treatment" for e in world.events))

    def test_trust_changes_how_early_a_healthy_hero_visits_the_temple(self):
        campaign = Campaign()
        campaign.world.prana = 40
        self.assertFalse(campaign._seek_prayer())
        campaign.minds["hero"].trust = 60
        self.assertTrue(campaign._seek_prayer())

    def test_prayer_prana_scales_with_trust_and_healing_remains_available_at_zero(self):
        for trust, gain in ((100, 32), (50, 16), (10, 4), (0, 0)):
            with self.subTest(trust=trust):
                campaign = Campaign()
                campaign.location = "temple"
                campaign.minds["hero"].trust = trust
                campaign.world.prana = 0
                campaign.world.hero.hp = 50
                campaign._pray()
                self.assertEqual((campaign.world.prana, campaign.world.hero.hp), (gain, 60))

    def test_low_prana_decays_trust_over_active_ticks_and_survives_reload(self):
        campaign = Campaign()
        campaign.world.prana = 0
        campaign.world.recovery_end_tick = 3 * LOW_PRANA_TRUST_TICKS + 1
        campaign.minds["hero"].trust = 2
        for tick in range(1, LOW_PRANA_TRUST_TICKS):
            campaign.advance(tick * TICK_SECONDS)
        campaign = load_campaign(dump_campaign(campaign))
        world = campaign.world
        mind = campaign.minds["hero"]
        now = LOW_PRANA_TRUST_TICKS * TICK_SECONDS
        world.set_paused(True, now)
        campaign.advance(now)
        self.assertEqual(mind.trust, 2)
        world.set_paused(False, now)
        campaign.advance(now)
        self.assertEqual(mind.trust, 1)
        self.assertEqual(world.events[-1].details, {"outcome": "low_prana", "change": -1, "trust": 1})
        self.assertIn("Доверие -1.", scene_for(world.events[-1]).fact)
        for tick in range(LOW_PRANA_TRUST_TICKS + 1, 3 * LOW_PRANA_TRUST_TICKS + 1):
            campaign.advance(tick * TICK_SECONDS)
        self.assertEqual(mind.trust, 0)
        self.assertEqual(sum(event.kind == "divine_attitude" for event in world.events), 2)

    def test_restoring_prana_to_sign_cost_resets_decay(self):
        campaign = Campaign()
        campaign.world.recovery_end_tick = LOW_PRANA_TRUST_TICKS + 3
        campaign.world.prana = 24
        for tick in range(1, LOW_PRANA_TRUST_TICKS):
            campaign.advance(tick * TICK_SECONDS)
        campaign.world.prana = 25
        campaign.advance(LOW_PRANA_TRUST_TICKS * TICK_SECONDS)
        campaign.world.prana = 24
        campaign.advance((LOW_PRANA_TRUST_TICKS + 1) * TICK_SECONDS)
        self.assertEqual(campaign.minds["hero"].trust, 50)
        self.assertEqual(campaign.low_prana_ticks, 1)

    def test_absence_decays_trust_across_restart_and_resets_on_observation(self):
        with TemporaryDirectory() as directory:
            now = 100.0
            wall = 1_800_000_000.0
            path = Path(directory) / "worlds.sqlite"
            store = SessionStore(path, clock=lambda: now, wall_clock=lambda: wall)
            owner = store.create("Марта", "female", 42)
            store.heartbeat(owner, "tab", 1, True)
            now += 1
            wall += 1
            store.heartbeat(owner, "tab", 2, False)
            now += 6
            store.step_all()
            paused_tick = store.read(owner)["tick"]
            store.close()

            store = SessionStore(path, clock=lambda: now, wall_clock=lambda: wall)
            wall += TRUST_DECAY_SECONDS - 2
            self.assertEqual(store.read(owner)["divine_trust"], 50)
            wall += TRUST_DECAY_SECONDS + 2
            snapshot = store.read(owner)
            self.assertEqual((snapshot["divine_trust"], snapshot["tick"]), (40, paused_tick))
            self.assertEqual(snapshot["events"][-1]["details"]["change"], -10)
            self.assertEqual(store.read(owner)["divine_trust"], 40)
            self.assertEqual(store.heartbeat(owner, "return", 1, True)["divine_trust"], 40)
            wall += TRUST_DECAY_SECONDS - 1
            now += TRUST_DECAY_SECONDS - 1
            self.assertEqual(store.read(owner)["divine_trust"], 40)
            wall += 1
            now += 1
            self.assertEqual(store.read(owner)["divine_trust"], 35)
            store.close()

    def test_zero_trust_blocks_both_signs_until_an_observed_success(self):
        campaign = Campaign()
        campaign.watched_ticks = ATTENTION_TICKS
        campaign.neglect_player(10)
        mind = campaign.minds["hero"]
        self.assertEqual((mind.trust, campaign.watched_ticks), (0, 0))
        for kind in ("positive", "negative"):
            self.assertIsNone(campaign.intervene(kind, kind, 0))
        self.assertEqual(campaign.world.prana, 100)
        campaign._reflect_on_adventure(campaign.world.record("victory", "hero"))
        self.assertEqual(mind.trust, 0)
        for _ in range(ATTENTION_TICKS):
            campaign.observe_player()
        campaign._reflect_on_adventure(campaign.world.record("quest_reward", "hero"))
        self.assertEqual(mind.trust, 1)
        self.assertIsNotNone(campaign.intervene("positive", "after-return", 0))

    def test_visible_time_counts_once_across_tabs_and_is_spent_on_an_outcome(self):
        with TemporaryDirectory() as directory:
            now = 100.0
            store = SessionStore(Path(directory) / "worlds.sqlite", clock=lambda: now)
            owner = store.create("Марта", "female", 42)
            store.heartbeat(owner, "first", 1, True)
            store.heartbeat(owner, "other", 1, True)
            now += 1
            store.heartbeat(owner, "first", 2, False)
            store.heartbeat(owner, "other", 2, False)
            campaign = next(iter(store._sessions.values())).campaign
            self.assertEqual(campaign.watched_ticks, 4)
            now += 1
            store.step_all()
            self.assertEqual(campaign.watched_ticks, 4)
            self.assertEqual(campaign.snapshot()["divine_trust"], 50)
        for _ in range(ATTENTION_TICKS - campaign.watched_ticks):
            campaign.observe_player()
        event = campaign.world.record("victory", "hero")
        campaign._reflect_on_adventure(event)
        campaign = load_campaign(dump_campaign(campaign))
        self.assertEqual(campaign.snapshot()["divine_trust"], 51)
        self.assertEqual(campaign.watched_ticks, 0)

    def test_a_sign_can_influence_one_subsequent_outcome(self):
        campaign = Campaign(42)
        sign = campaign.intervene("positive", "first", 0)
        campaign._react_to_sign()
        mind = campaign.minds["hero"]
        initial = mind.trust
        campaign.location = "market"
        campaign._reflect_on_adventure(campaign.world.record("quest_reward", "hero"))
        self.assertEqual(mind.trust, initial)
        self.assertEqual(campaign.reflected_sign, 0)
        campaign.location = "square"
        restored = load_campaign(dump_campaign(campaign))
        first = campaign.world.record("victory", "hero")
        campaign._reflect_on_adventure(first)
        restored._reflect_on_adventure(restored.world.record("victory", "hero"))
        self.assertEqual(campaign.reflected_sign, sign.seq)
        self.assertEqual(mind.trust, restored.minds["hero"].trust)
        after_reflection = mind.trust
        campaign._reflect_on_adventure(campaign.world.record("quest_reward", "hero"))
        self.assertEqual(mind.trust, after_reflection)

    def test_button_polarity_does_not_determine_trust(self):
        for kind in ("positive", "negative"):
            with self.subTest(kind=kind):
                changes = set()
                for seed in range(48):
                    campaign = Campaign(seed)
                    campaign.intervene(kind, "first", 0)
                    campaign._react_to_sign()
                    changes.add(campaign.minds["hero"].trust - 50)
                self.assertIn(0, changes)
                self.assertTrue(any(change > 0 for change in changes))
                self.assertTrue(any(change < 0 for change in changes))
