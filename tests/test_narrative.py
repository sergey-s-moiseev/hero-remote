from contextlib import closing
from decimal import Decimal
import json
import sqlite3
from tempfile import TemporaryDirectory
from pathlib import Path
from time import monotonic
import unittest
from unittest.mock import Mock, patch

from hero_remote.campaign import QUESTS, Campaign
from hero_remote.inventory import ITEM_NAMES, Stack
from hero_remote.ledger import SQLiteBudget
from hero_remote.narrative import DeepSeekNarrator, NarrativeJournal, scene_for, valid_generated_line
from hero_remote.routing import Budget, Rate


EVENT = {"kind": "victory", "seq": 1, "details": {"gold": 50, "xp": 30}}


class NarrativeTest(unittest.TestCase):
    def test_item_reactions_use_common_names_and_keep_the_catalog_title_in_the_log(self):
        for item, short in (("leather.light.guild.1", "Куртка"), ("frying_pan.slash.guild.1", "Сковорода"),
                            ("door.guard.guild.1", "Дверь")):
            with self.subTest(item=item):
                campaign = Campaign(19)
                campaign._item_episode(Stack(item, uid=7), "item_rule_helped")
                event = campaign.world.events[-1]
                journal = NarrativeJournal()
                entry = journal.entry(event, "world")
                self.assertEqual(entry["speech"]["line"], f"{short}. Вот что выручило.")
                self.assertIn(ITEM_NAMES[item], entry["text"])
                self.assertNotIn(ITEM_NAMES[item], scene_for(event, item_dialogue=True).fact)

                # Old worlds retained the full authored reaction in both the choices and the saved reply.
                scene = event.details["item_scene"]
                del scene["short_name"]
                old_line = f'{scene["name"]} сегодня отработала свою строку в карточке.'
                scene["options"] = [old_line]
                event.details["_reaction"]["line"] = old_line
                self.assertEqual(journal.entry(event, "world")["speech"]["line"], entry["speech"]["line"])
                event.details["_generated_speech"] = {"line": old_line, "source": "deepseek",
                                                      "npc": "hero", "speaker": "Герой"}
                self.assertEqual(journal.entry(event, "world")["speech"]["line"], entry["speech"]["line"])
                self.assertEqual(event.details["_generated_speech"]["line"], old_line)

    def test_shop_dialogue_gets_short_facts_and_rejects_an_inflected_catalog_title(self):
        item = "frying_pan.slash.guild.1"
        event = {"kind": "smith_trade", "seq": 4, "details": {"action": "upgrade_weapon", "item": item, "gold": 20}}
        conversation = {"npc": "blacksmith", "seq": 4, "speaker": "Семён", "line": "Спасибо за покупку."}
        response = 'Со сковородой «Отбивка» удар будет звонче.'

        def transport(url, key, body, timeout):
            self.assertIn("Снаряжение называй простыми словами", body["messages"][0]["content"])
            state = json.loads(body["messages"][1]["content"])
            self.assertIn("сковорода", state["fact"])
            self.assertNotIn(ITEM_NAMES[item], state["fact"])
            return {"usage": {"prompt_tokens": 100, "completion_tokens": 15},
                    "choices": [{"finish_reason": "stop", "message": {"content": json.dumps({"line": response})}}]}

        provider = DeepSeekNarrator("fake", rate=Rate("0.3", "1.20"), budget=Budget("0.02"), transport=transport)
        for reply in (response, "Со сковородой удар будет звонче."):
            response = reply
            journal = NarrativeJournal(provider)
            with patch("hero_remote.narrative.Thread") as worker:
                self.assertIsNone(journal.dialogue(conversation, event, "world"))
                call = worker.call_args.kwargs
                call["target"](*call["args"])
            entry = journal.entry(event, "world")
            self.assertIn(ITEM_NAMES[item], entry["text"])
            self.assertEqual(entry["items"][0]["name"], ITEM_NAMES[item])
            if "Отбивка" in reply:
                self.assertIsNone(journal.dialogue(conversation, event, "world"))
                self.assertFalse(journal.use_dialogue(conversation, "world", reply, event))
            else:
                self.assertEqual(journal.dialogue(conversation, event, "world"), reply)
                self.assertTrue(journal.use_dialogue(conversation, "world", reply, event))

    def test_journal_repeats_facts_and_limits_same_joke(self):
        journal = NarrativeJournal()
        for seq in range(1, 4):
            journal.offer({**EVENT, "seq": seq}, "one")
        first, second, third = [journal.text({**EVENT, "seq": seq}, "one") for seq in range(1, 4)]
        self.assertNotEqual(first, second)
        self.assertEqual(third, "Победа. Опыт +30. Золото +50.")
        self.assertTrue(first.startswith(third) and second.startswith(third))

    def test_deepseek_can_only_select_an_authored_line(self):
        def provider_response(url, key, body, timeout):
            return {
                "usage": {"prompt_tokens": 100, "completion_tokens": 5},
                "choices": [{"finish_reason": "stop", "message": {"content": content}}],
            }

        budget = Budget("0.02")
        provider = DeepSeekNarrator("fake", rate=Rate("0.3", "1.20"), budget=budget,
                                    transport=provider_response)
        scene = scene_for(EVENT)
        content = '{"line_id":"line_1"}'
        self.assertEqual(provider.select(scene, "a", "сухой отчёт", monotonic() + 5), scene.lines[1])
        content = '{"line_id":"line_1","gold":5000}'
        self.assertIsNone(provider.select(scene, "a", "сухой отчёт", monotonic() + 5))
        self.assertEqual(budget.total_usd, Decimal("0.000072"))

    def test_npc_line_is_added_after_generation_with_original_fact(self):
        event = {"kind": "quest_accepted", "seq": 4,
                 "details": {"target": "archive", "location": "guild_reception"}}
        speaker = "Регистратор подвигов"
        conversation = {"npc": "guild_registrar", "seq": 4, "speaker": speaker, "line": "Вот печать."}
        personality = {"outlook": {"priority": "duty"}, "toward_other": 62,
                       "hero_gender": "female", "speaker_gender": "male",
                       "memories": [{"outcome": "quest_reward", "tags": ["hero", "archive"]}]}
        conversation["_voice"] = personality
        contexts = []

        def provider_response(url, key, body, timeout):
            import json

            self.assertIn("с hero_gender для героя", body["messages"][0]["content"])
            state = json.loads(body["messages"][1]["content"])
            self.assertNotIn("recent_lines", state)
            self.assertIn("Реплика должна прямо откликаться", body["messages"][0]["content"])
            contexts.append(state["personality"])
            return {
                "usage": {"prompt_tokens": 100, "completion_tokens": 15},
                "choices": [{"finish_reason": "stop", "message": {"content": content}}],
            }

        content = '{"line":"Чернила опять на рукаве. На моём, как всегда."}'
        provider = DeepSeekNarrator("fake", rate=Rate("0.3", "1.20"), budget=Budget("0.02"),
                                   transport=provider_response)
        journal = NarrativeJournal(provider)
        with patch("hero_remote.narrative.Thread") as worker:
            self.assertIsNone(journal.dialogue(conversation, event, "one"))
            self.assertEqual(journal.text(event, "one"), scene_for(event).fact)
            call = worker.call_args.kwargs
            call["target"](*call["args"])
            self.assertIn("Чернила", journal.dialogue(conversation, event, "one"))
            self.assertTrue(journal.text(event, "one").startswith(scene_for(event).fact))
            self.assertIn(speaker, journal.text(event, "one"))
            worker.assert_called_once()
        self.assertEqual(contexts, [personality])
        for reply in ('{"line":"К награде прибавят 50 золотых."}', '{"line":null}'):
            content = reply
            self.assertIsNone(provider.speak(scene_for(event), speaker, conversation["npc"], "сухой тон",
                                             "one", monotonic() + 5))

    def test_guild_registrar_drops_repeated_boundary_motif_from_new_and_saved_lines(self):
        speaker = "Фрол · писарь гильдии"
        authored = "Печать я поставил. Трудную часть делайте сами."
        old_line = "Бланк цел, а межа — нет; печать не размокла от сырости."
        echoed = "Печать уже стоит. Теперь бы межевой знак осмотреть, пока сырость не взяла верх."
        history = (old_line, "Чернила опять на рукаве.")
        event = {"kind": "quest_accepted", "seq": 4, "details": {
            "target": "pump_room", "location": "guild_reception",
            "speech": {"npc": "guild_registrar", "speaker": speaker, "line": authored},
            "_generated_speech": {"npc": "guild_registrar", "speaker": speaker,
                                  "line": old_line, "source": "deepseek"},
        }}
        conversation = {**event["details"]["speech"], "seq": 4}
        provider = Mock()
        provider.speak.return_value = echoed
        save_line = Mock()
        journal = NarrativeJournal(provider, save_line=save_line)
        with patch("hero_remote.narrative.Thread") as worker:
            self.assertIsNone(journal.dialogue(conversation, event, "one", recent_lines=history))
            call = worker.call_args.kwargs
            call["target"](*call["args"])

        self.assertNotIn(old_line, provider.speak.call_args.args)
        save_line.assert_not_called()
        self.assertIsNone(journal.dialogue(conversation, event, "one"))
        self.assertEqual(journal.entry(event, "one")["speech"]["line"], authored)
        for bad_line in (old_line, echoed):
            self.assertFalse(journal.use_dialogue(conversation, "one", bad_line, event))
        self.assertTrue(journal.use_dialogue(conversation, "one", authored, event))
        self.assertTrue(valid_generated_line("Поручение о Лесной меже принято.", "guild_registrar", "quest_accepted"))
        self.assertTrue(valid_generated_line("Возле брода осмотрите межевой знак.", "ferryman", "local_quest_accepted"))

    def test_different_opening_does_not_make_a_repeated_clause_new(self):
        speaker = "Неля · углежог"
        authored = "Отчёт принят. Теперь можно передохнуть."
        old_line = "Вчера было проще. Надо бы проверить, целое ли у мешков дно."
        repeated = "Отчёт в порядке, а проверить, целое ли у мешков дно."
        event = {"kind": "local_quest_reward", "seq": 7, "details": {
            "target": "charcoal_sacks", "xp": 12, "gold": 6,
            "speech": {"npc": "charcoal_burner", "speaker": speaker, "line": authored},
        }}
        conversation = {**event["details"]["speech"], "seq": event["seq"]}
        provider = Mock()
        provider.speak.return_value = repeated
        save_line = Mock()
        journal = NarrativeJournal(provider, save_line=save_line)
        with patch("hero_remote.narrative.Thread") as worker:
            self.assertIsNone(journal.dialogue(conversation, event, "one", recent_lines=(old_line,)))
            call = worker.call_args.kwargs
            call["target"](*call["args"])

        self.assertNotIn(old_line, provider.speak.call_args.args)
        save_line.assert_not_called()
        self.assertEqual(journal.entry(event, "one")["speech"]["line"], authored)

    def test_chinese_reply_from_deepseek_is_rejected(self):
        event = {"kind": "local_quest_accepted", "seq": 7, "details": {
            "target": "charcoal_sacks",
            "speech": {"npc": "charcoal_burner", "speaker": "Неля · углежог",
                       "line": "Марфа оставила у стены связку холста. Проверь, чтобы дно у мешков было целое."}}}
        conversation = {"npc": "charcoal_burner", "seq": 7, "speaker": "Неля · углежог",
                        "line": event["details"]["speech"]["line"]}

        def provider_response(url, key, body, timeout):
            return {"usage": {"prompt_tokens": 100, "completion_tokens": 12},
                    "choices": [{"finish_reason": "stop", "message": {"content": content}}]}

        provider = DeepSeekNarrator("fake", rate=Rate("0.3", "1.20"), budget=Budget("0.02"),
                                    transport=provider_response)
        speaker = conversation["speaker"]
        for reply in ('{"line":"检查袋子的底部。"}',
                      '{"line":"Проверь дно мешка。Нашла связку у стены。"}'):
            content = reply
            self.assertIsNone(provider.speak(scene_for(event), speaker, conversation["npc"],
                                             "сухой тон", "one", monotonic() + 5))
        journal = NarrativeJournal(provider)
        with patch("hero_remote.narrative.Thread") as worker:
            content = '{"line":"Мешки целы, можно везти."}'
            self.assertIsNone(journal.dialogue(conversation, event, "one"))
            call = worker.call_args.kwargs
            call["target"](*call["args"])
            self.assertIn("Мешки целы", journal.dialogue(conversation, event, "one"))
        # Китайский ответ на ту же сцену не публикуется: остаётся авторская фраза Нели.
        journal = NarrativeJournal(provider)
        with patch("hero_remote.narrative.Thread") as worker:
            content = '{"line":"检查袋子的底部。"}'
            self.assertIsNone(journal.dialogue(conversation, event, "one"))
            call = worker.call_args.kwargs
            call["target"](*call["args"])
            self.assertIsNone(journal.dialogue(conversation, event, "one"))
            entry = journal.entry(event, "one")
            self.assertEqual(entry["speech"]["line"], conversation["line"])
            self.assertIn(conversation["line"], journal.text(event, "one"))
            self.assertNotIn("检查", journal.text(event, "one"))

    def test_chinese_line_from_old_save_is_replaced_by_authored(self):
        authored = "Марфа оставила у стены связку холста. Проверь, чтобы дно у мешков было целое."
        event = {"kind": "local_quest_accepted", "seq": 7, "details": {
            "target": "charcoal_sacks",
            "speech": {"npc": "charcoal_burner", "speaker": "Неля · углежог", "line": authored},
            "_generated_speech": {"npc": "charcoal_burner", "speaker": "Неля · углежог",
                                  "line": "检查袋子的底部。", "source": "deepseek"}}}
        journal = NarrativeJournal()
        entry = journal.entry(event, "one")
        self.assertEqual(entry["speech"]["line"], authored)
        self.assertNotIn("检查", journal.text(event, "one"))
        conversation = {"npc": "charcoal_burner", "seq": 7, "speaker": "Неля · углежог", "line": authored}
        # Китайская реплика недоступна ни для показа, ни для озвучки, ни для контекста.
        self.assertIsNone(journal.dialogue(conversation, event, "one"))
        self.assertFalse(journal.use_dialogue(conversation, "one", "检查袋子的底部。", event))
        self.assertTrue(journal.use_dialogue(conversation, "one", authored, event))

    def test_old_ledger_rows_preserve_decision_pressure_for_narrative(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "ledger.sqlite"
            with closing(sqlite3.connect(path)) as db, db:
                db.execute("CREATE TABLE charges (id INTEGER PRIMARY KEY,run TEXT,provider TEXT,world TEXT,"
                           "amount TEXT,at REAL,settled INTEGER)")
                db.execute("INSERT INTO charges VALUES (1,'previous','jev','busy','0.08',80000,1)")
            ledger = SQLiteBudget("0.1", path)
            self.assertIsNone(ledger.offer("deepseek", "busy", Decimal("0.01"), 80000, role="narrative"))
            self.assertIsNotNone(ledger.offer("deepseek", "calm", Decimal("0.02"), 80000, role="narrative"))
            self.assertIsNone(ledger.offer("deepseek", "calm", Decimal("0.001"), 80001, role="narrative"))
            self.assertIsNotNone(ledger.offer("deepseek", "calm", Decimal("0.07"), 80001))


    def test_journal_keeps_boss_retries_and_quest_details_distinct(self):
        journal = NarrativeJournal()
        for seq, gold in ((1, 50), (2, 0)):
            journal.offer({"seq": seq, "kind": "victory",
                           "details": {"enemy": "boss", "gold": gold, "xp": 50}}, "boss")
        retry = {"seq": 2, "kind": "victory", "details": {"enemy": "boss", "gold": 0, "xp": 50}}
        self.assertIn("уже выплачена", journal.text(retry, "boss"))
        quest = {"kind": "quest_accepted", "details": {"target": "archive", "location": "guild_reception"}}
        self.assertIn(QUESTS["archive"].title, scene_for(quest).fact)
        round_scene = scene_for({"kind": "round_resolved", "details": {
            "round_id": 2, "choices": {"hero": "defend"}, "damage": {"hero": 3},
        }})
        self.assertEqual(round_scene.fact, "Раунд 2. Герой — защита. Герой теряет 3 здоровья.")
