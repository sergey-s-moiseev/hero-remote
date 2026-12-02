import json
import unittest
from concurrent.futures import Future
from time import monotonic
from unittest.mock import Mock, patch

from hero_remote.campaign import Campaign
from hero_remote.decisions import prior_scores
from hero_remote.journal import journal_event
from hero_remote.learning_teacher import JevTeacher
from hero_remote.narrative import DeepSeekNarrator, NarrativeJournal
from hero_remote.providers import JevProvider
from hero_remote.routing import Budget, Rate
from hero_remote.sign_impact import EFFECT_LINES, authored_lesson, lesson_for
from hero_remote.store import dump_campaign, load_campaign
from hero_remote.world import DAY_CYCLE_TICKS


class SignImpactTest(unittest.TestCase):
    def test_every_accepted_effect_wakes_and_refunds_only_unused_rest_once(self):
        negative = {"lightning", "gold_loss", "lost_potion", "wear_gear",
                    "frailty", "foe_barrier", "headwind"}
        for effect in EFFECT_LINES:
            with self.subTest(effect=effect):
                campaign = Campaign(42)
                campaign.location = "tavern_upper"
                world = campaign.world
                world.hero.hp = 10
                world.tick = 130
                campaign.rest_until = 180
                campaign.rest_duration = 100
                campaign.rest_paid = 8
                kind = "negative" if effect in negative else "positive"
                start_gold = world.hero.gold
                # Effect eligibility is separate from applying a sign to a sleeping hero.
                with patch.object(campaign, "_sign_effects", return_value={effect: lambda _: {}}), \
                        patch.object(world.rng, "choice", side_effect=lambda names: effect if effect in names else names[0]):
                    sign = campaign.intervene(kind, "once", 0)
                    self.assertIs(campaign.intervene(kind, "once", 0), sign)
                self.assertEqual(world.hero.gold, start_gold + 4)
                self.assertEqual(campaign.rest_until, 0)
                self.assertEqual(sign.details["effect"], effect)
                self.assertEqual(sign.details["activity_label"], "Спал · Комната над таверной")
                self.assertEqual(sign.details["wakeup_line"], "Ты?.. Во сне?")
                self.assertEqual(sum(event.kind == "rest_interrupted" for event in world.events), 1)

    def test_authored_sign_is_spoken_and_remembered_and_joins_the_original_event(self):
        campaign = Campaign(42)
        campaign.hero_gender = "female"
        campaign.location = "forest"
        campaign.world.hero.hp = 16
        with patch.object(campaign.world.rng, "choice", side_effect=lambda names: names[0]):
            sign = campaign.intervene("positive", "first", 0)
        self.assertEqual(sign.details["effect"], "heal")
        campaign._react_to_sign()

        self.assertEqual(campaign.snapshot()["sign_speech"]["line"], "Спасибо. Уже прощалась с дневником.")
        episode = next(event for event in campaign.world.events if event.kind == "sign_lesson")
        self.assertEqual(episode.details["cause"], "ignored_threat")
        self.assertEqual(episode.details["source"], "authored")
        self.assertEqual(journal_event(campaign.world.events, sign.seq - 1)["episode"]["id"],
                         journal_event(campaign.world.events, episode.seq - 1)["episode"]["id"])
        entry = NarrativeJournal().entry(sign, "world", hero_name="Лада")
        self.assertIn("Находилась", entry["text"])
        self.assertEqual(entry["speech"]["speaker"], "Лада")
        self.assertIn("беречь", sign.details["conclusion"])
        self.assertNotIn("ignored_threat", repr(entry))
        self.assertEqual(campaign.minds["hero"].important[-1].outcome, "sign_lesson")
        self.assertEqual(campaign._voice_memory(campaign.minds["hero"].important[-1])["lesson"],
                         sign.details["conclusion"])

    def test_health_lesson_improves_legal_defence_and_expires_after_one_day(self):
        campaign = Campaign(42)
        world = campaign.world
        world.hero.hp = 43
        facts = {"hp": 43, "max_hp": 100}
        actions = ("attack", "defend", "flee")
        before = prior_scores(campaign._observation("hero", "combat", "survive", facts, actions, ("forest",)))
        sign = campaign.intervene("negative", "first", 0)
        campaign._react_to_sign()
        restored = load_campaign(dump_campaign(campaign))
        observed = restored._observation("hero", "combat", "survive", facts, actions, ("forest",))
        self.assertEqual(observed.facts["sign_lessons"][0]["cause"], "ignored_threat")
        improved = prior_scores(observed)
        self.assertGreater(improved["defend"], before["defend"])
        self.assertGreater(improved["flee"], before["flee"])
        restored.world.tick = sign.tick + DAY_CYCLE_TICKS
        expired = restored._observation("hero", "combat", "survive", facts, actions, ("forest",))
        self.assertNotIn("sign_lessons", expired.facts)
        self.assertEqual(prior_scores(expired), before)

    def test_repeated_cause_replaces_and_fourth_rule_evicts_oldest(self):
        campaign = Campaign(42)
        for cause in ("reckless", "praise", "missed_quest", "reckless", "wasted_supply"):
            world = campaign.world
            sign = world.record("sign", "hero", effect="gold_gain")
            episode = world.record("sign_lesson", "hero", sign_seq=sign.seq)
            facts = {"seq": sign.seq, "effect": "gold_gain", "interpretation": "approval",
                     "traits": {"vanity": 50}, "hp_before": 90, "max_hp": 100}
            campaign._apply_sign_lesson(sign, episode, facts, lesson_for(cause))
        self.assertEqual([lesson["cause"] for lesson in campaign.sign_rules],
                         ["missed_quest", "reckless", "wasted_supply"])

    def test_async_provider_can_replace_draft_without_reapplying_effect_or_trust(self):
        campaign = Campaign(42)
        future = Future()
        campaign.submit_sign_analysis = Mock(return_value=future)
        sign = campaign.intervene("positive", "once", 0)
        campaign._react_to_sign()
        self.assertIsNone(campaign.snapshot()["sign_speech"])
        self.assertIn("conclusion", sign.details)
        trust = campaign.minds["hero"].trust
        gold = campaign.world.hero.gold
        future.set_result((lesson_for("missed_quest"), ("Сначала поручение.", "Пора сдать отчёт."), ["jev", "deepseek"]))
        campaign._collect_sign_analysis()
        self.assertEqual(campaign.snapshot()["sign_speech"]["line"], "Сначала поручение.")
        self.assertEqual(campaign.sign_rules[0]["cause"], "missed_quest")
        self.assertEqual(campaign.minds["hero"].trust, trust)
        self.assertEqual(campaign.world.hero.gold, gold)
        reports = [event for event in campaign.world.events if event.kind == "sign_lesson"]
        self.assertEqual(len(reports), 1)
        self.assertEqual(reports[0].details["requests"], ["jev", "deepseek"])


class SignProviderTest(unittest.TestCase):
    def test_closed_jev_choices_and_deepseek_copy_use_one_reserved_request_each(self):
        facts = {"kind": "negative", "effect": "lightning", "hp_before": 15, "max_hp": 100}
        choices = {"cause": "ignored_threat", "fair": "fair", "rule": "apply"}
        jev = Mock(return_value={"model": JevProvider.model,
                    "answers": {key: {"type": "choice", "choice": value, "confidence": 0.8}
                                for key, value in choices.items()},
                    "usage": {"input_tokens": 400, "output_tokens": 20}})
        deep = Mock(return_value={"usage": {"prompt_tokens": 500, "completion_tokens": 60},
                    "choices": [{"finish_reason": "stop", "message": {"content": json.dumps(
                        {"line": "Понял. Пора перевязать раны.", "conclusion": "Не стоит драться раненым."})}}]})
        requests = []
        teacher = JevTeacher("mock", budget=Budget("1"), rate=Rate("0.042", "0"), transport=jev)
        narrator = DeepSeekNarrator("mock", budget=Budget("1"), rate=Rate("0.03", "0.03"), transport=deep)
        lesson = teacher.analyze_sign("world", facts, on_request=requests.append)
        self.assertEqual(lesson, authored_lesson(facts))
        self.assertEqual(narrator.describe_sign("world", facts, lesson, monotonic() + 3, on_request=requests.append),
                         ("Понял. Пора перевязать раны.", "Не стоит драться раненым."))
        self.assertEqual(requests, ["jev", "deepseek"])
        jev.assert_called_once()
        deep.assert_called_once()


if __name__ == "__main__":
    unittest.main()
