import unittest
from asyncio import run
from dataclasses import asdict
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch
from xml.etree.ElementTree import fromstring

from hero_remote.campaign import ADVENTURERS, NPCS, Campaign, Quest
from hero_remote.game_server import DialogueSpeech, Heartbeat, create_app
from hero_remote.narrative import NarrativeJournal
from hero_remote.npc_brain import HOUR_TICKS
from hero_remote.session import CLIENT_VERSION, SessionStore, _owner_key
from hero_remote.solo_adventures import independent_campaign
from hero_remote.speech import SCENE_PROSODY, VOICES, speech_markup
from hero_remote.store import dump_campaign, load_campaign
from hero_remote.world import TICK_SECONDS
from fastapi import HTTPException


class DialogueTest(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.now = 100
        self.campaign = Campaign(42)
        self.campaign.world.tick = 4 * HOUR_TICKS  # 09:00
        self.campaign.location = "guild_reception"
        self.event = self.campaign.world.record("quest_available", "hero")
        self.store = SessionStore(Path(directory.name) / "worlds.sqlite", clock=lambda: self.now,
                                  create=lambda seed: self.campaign)
        self.addCleanup(self.store.close)
        self.owner = self.store.create("Лада", "female")
        self.beat("one")

    def beat(self, tab, **kwargs):
        return self.store.heartbeat(self.owner, tab, int(self.now * 4), True, **kwargs)

    def test_authored_address_and_voice_context_follow_the_hero_gender(self):
        restored = load_campaign(dump_campaign(self.campaign))
        self.assertEqual(restored.hero_gender, "female")
        for actor, ending in ((restored, "вам одной"), (Campaign(42), "вам одному")):
            actor.world.tick = 4 * HOUR_TICKS
            actor.location = "guild_reception"
            lines = [actor._dialogue_line(actor.world.record("quest_accepted", "hero"))["line"]
                     for _ in range(20)]
            self.assertTrue(any(ending in line for line in lines))
            self.assertTrue(all("{" not in line for line in lines))
        conversation = restored._conversation()
        self.assertEqual(conversation["_voice"]["hero_gender"], "female")
        self.assertEqual(conversation["_voice"]["speaker_gender"], "male")

    def test_remembered_npc_line_agrees_with_the_visitor(self):
        host = Campaign(42)
        host.world.tick = 4 * HOUR_TICKS
        solo = independent_campaign(host, "party_lada", ADVENTURERS["party_lada"])
        solo.location = "temple"
        event = solo.world.record("arrived", "hero", destination="temple")
        host.minds["caretaker"].remember("past-prayer", "prayer", ("party_lada", "temple"))
        solo._cast_visit(event)
        reaction = event.details["_reaction"]
        self.assertIn("ты стояла", reaction["line"])
        self.assertEqual(reaction["context"]["hero_gender"], "female")
        self.assertEqual(reaction["context"]["speaker_gender"], "male")

    def test_hero_waits_for_the_last_playing_tab(self):
        for elapsed in range(1, 13):
            self.now = 100 + elapsed
            for tab in ("one", "two"):
                snapshot = self.beat(tab, dialogue_seq=self.event.seq)
                self.assertEqual(snapshot["conversation"]["seq"], self.event.seq)
        self.assertEqual(tuple(event for event in self.campaign.world.events
                               if not event.kind.startswith("adventurer_solo_")), (self.event,))

        self.now += .25
        self.beat("one", dialogue_finished_seq=self.event.seq)
        self.now += .25
        self.assertEqual(self.beat("two", dialogue_finished_seq=self.event.seq)["conversation"]["seq"],
                         self.event.seq)
        self.now += .25
        self.store.step_all()
        self.assertGreater(sum(not event.kind.startswith("adventurer_solo_")
                               for event in self.campaign.world.events), 1)

    def test_text_only_dialogue_expires_and_unrelated_finish_is_ignored(self):
        self.now += 2
        self.assertEqual(self.beat("one", dialogue_finished_seq=self.event.seq + 1)["conversation"]["seq"],
                         self.event.seq)
        for _ in range(4):
            self.now += 2
            self.beat("one")
        self.assertGreater(len(self.campaign.world.events), 1)

    def test_finished_voice_releases_hero_before_reading_timeout(self):
        self.now += 1
        self.beat("one", dialogue_seq=self.event.seq)
        self.now += 1
        self.beat("one", dialogue_finished_seq=self.event.seq)
        self.now += .25
        self.store.step_all()
        self.assertGreater(len(self.campaign.world.events), 1)

    def test_spoken_line_appears_separately_from_action(self):
        conversation = self.campaign.snapshot()["conversation"]
        journal = NarrativeJournal()
        self.assertFalse(journal.use_dialogue(conversation, "world", "Вымышленная реплика."))
        self.assertTrue(journal.use_dialogue(conversation, "world", conversation["line"]))
        entry = journal.entry(self.event, "world")
        self.assertEqual(entry["speech"], {"speaker": conversation["speaker"], "line": conversation["line"],
                                           "speaker_name": "Фрол", "speaker_role": "писарь гильдии",
                                           "speaker_gender": "male"})
        self.assertNotIn(conversation["line"], entry["text"])

    def test_smith_speaks_once_per_visit_and_stalled_audio_expires(self):
        campaign = self.campaign
        campaign.location = "smithy"
        world = campaign.world
        first = world.record("smith_trade", "hero", action="sell_gear")
        first.details["speech"] = campaign._dialogue_line(first)
        self.assertIsNotNone(first.details["speech"])
        self.assertEqual(campaign._conversation()["speaker_name"], "Семён")
        self.assertEqual(campaign._conversation()["speaker_role"], "кузнец")
        campaign.playing_dialogues = {first.seq}
        world.tick += int(8 / TICK_SECONDS)
        self.assertIsNone(campaign._conversation())
        second = world.record("gear_repaired", "hero")
        second.details["speech"] = campaign._dialogue_line(second)
        self.assertIsNone(second.details["speech"])
        world.record("arrived", "hero", origin="market", destination="smithy")
        next_visit = world.record("gear_repaired", "hero")
        self.assertIsNotNone(campaign._dialogue_line(next_visit))

    def test_voice_profiles_cover_the_cast_and_use_distinct_speakers(self):
        self.assertEqual(set(VOICES), set(NPCS) | set(ADVENTURERS) | {"hero_female", "hero_male"})
        speakers = {"aidar", "baya", "kseniya", "xenia", "eugene"}
        for voice in VOICES.values():
            self.assertIn(voice.speaker, speakers)
        self.assertEqual(len({(v.speaker, v.rate, v.pitch, v.pause_ms) for v in VOICES.values()}),
                         len(VOICES))

    def test_speech_markup_wraps_line_and_drops_untrusted_markup(self):
        voice = VOICES["clerk"]
        markup = speech_markup(voice, "Проверь <метку> & **запись**, [[журнал]] + табель?")
        self.assertTrue(markup.startswith("<speak><prosody "))
        self.assertEqual(fromstring(markup).find("prosody").get("rate"), f"{voice.rate + SCENE_PROSODY['question'][0]}%")
        self.assertIn("&amp;", markup)
        self.assertIn(" плюс ", markup)
        self.assertNotIn("*", markup)
        self.assertNotIn("[[", markup)

    def test_sentence_pause_uses_character_profile(self):
        line = "Заявки принимаются у меня. Савва & Лука."
        for actor in ("guard", "caretaker"):
            with self.subTest(actor=actor):
                voice = VOICES[actor]
                sentence = fromstring(speech_markup(voice, line)).find("./prosody/s")
                pause, = sentence
                self.assertEqual(sentence.text, "Заявки принимаются у **меня**.")
                self.assertEqual(pause.attrib["time"], f"{voice.pause_ms}ms")
                self.assertEqual(pause.tail, " С+авва & Лук+а.")

    def test_room_dialogue_cycles_without_immediate_repeats(self):
        self.campaign.location = "tavern"
        lines = []
        for index in range(8):
            if index == 2:
                self.campaign = load_campaign(dump_campaign(self.campaign))
            event = self.campaign.world.record("room_ready", "hero", location="tavern")
            speech = self.campaign._dialogue_line(event, advance_rotation=True)
            lines.append(speech["line"])
        self.assertEqual(len(set(lines[:4])), 4)
        self.assertTrue(all(left != right for left, right in zip(lines, lines[1:])))

    def test_scene_prosody_slows_defeat_and_lifts_guild_rank(self):
        self.assertLess(SCENE_PROSODY["defeat"][0], 0)
        self.assertLess(SCENE_PROSODY["defeat"][1], 0)
        self.assertGreater(SCENE_PROSODY["guild_rank"][1], 0)
        self.assertNotIn("quest_available", SCENE_PROSODY)

        voice = VOICES["hero_female"]
        text = "Я вернулась. Дело сделано."
        defeat = fromstring(speech_markup(voice, text, "defeat")).find("prosody")
        victory = fromstring(speech_markup(voice, text, "victory")).find("prosody")
        self.assertLess(int(defeat.get("rate").rstrip("%")), int(victory.get("rate").rstrip("%")))
        self.assertLess(int(defeat.get("pitch").rstrip("%")), int(victory.get("pitch").rstrip("%")))
        self.assertGreater(int(defeat.find("s/break").get("time")[:-2]), int(victory.find("s/break").get("time")[:-2]))

    def test_registrar_speaks_once_for_a_batch_of_ready_quests(self):
        campaign = Campaign(42)
        campaign.world.tick = 4 * HOUR_TICKS
        campaign.location = "guild_reception"
        campaign.quest = Quest(1, "forest", "objective_complete")
        campaign.side_quest = Quest(2, "reliquary", "objective_complete")
        campaign.advance(TICK_SECONDS)
        rewards = [event for event in campaign.world.events if event.kind == "quest_reward"]
        self.assertEqual(len(rewards), 2)
        self.assertIsNone(rewards[0].details["speech"])
        self.assertEqual(campaign.snapshot()["conversation"]["seq"], rewards[-1].seq)
        offer = campaign.world.record("quest_available", "guild_registrar", target="field")
        self.assertIsNone(campaign._dialogue_line(offer))
        campaign.world.record("arrived", "hero", origin="guild_gate", destination="guild_reception")
        offer = campaign.world.record("quest_available", "guild_registrar", target="field")
        self.assertIsNotNone(campaign._dialogue_line(offer))

    def test_generated_reaction_survives_restart_and_serves_its_own_audio(self):
        campaign = self.campaign
        campaign.location = "square"
        event = campaign.world.record("local_quest_objective", "hero", target="ford_sign")
        campaign._set_reaction(event, "hero", "Теперь обратно.")
        line = "По светлым камням путь оказался верным."
        provider = SimpleNamespace(speak=lambda *args, **kwargs: line)
        journal = NarrativeJournal(provider, save_line=self.store.save_generated_line)
        journal.reaction(asdict(event), _owner_key(self.owner), "Лада")
        journal.close()

        reopened = SessionStore(self.store.path, clock=lambda: self.now)
        self.addCleanup(reopened.close)
        entry = NarrativeJournal().entry(reopened.read(self.owner)["events"][-1], _owner_key(self.owner))
        self.assertEqual(entry["speech"], {"speaker": "Лада", "line": line, "source": "deepseek"})
        app = create_app(self.store.path)
        app.state.store = reopened
        app.state.journal = NarrativeJournal()
        def synthesize(actor, text, *, event_kind):
            self.assertEqual(event_kind, "local_quest_objective")
            return f"{actor}:{text}".encode()

        app.state.speech = SimpleNamespace(synthesize=synthesize)
        audio = next(route.endpoint for route in app.routes if route.path == "/api/dialogue/audio")
        request = SimpleNamespace(app=app)
        response = audio(DialogueSpeech(seq=event.seq, line=line), request, self.owner)
        self.assertEqual(response.body, f"hero_female:{line}".encode())
        with self.assertRaises(HTTPException) as error:
            audio(DialogueSpeech(seq=event.seq, line="Другой текст."), request, self.owner)
        self.assertEqual(error.exception.status_code, 404)

    def test_chinese_line_is_not_saved_and_not_served_for_audio(self):
        owner_key = _owner_key(self.owner)
        chinese = "检查袋子的底部。"
        self.store.save_generated_line(owner_key, self.event.seq, "guild_registrar", "Регистратор подвигов", chinese)
        self.assertNotIn("_generated_speech", self.event.details)

        # Старое сохранение с китайской репликой: показ и озвучка получают авторский текст.
        self.event.details["_generated_speech"] = {"npc": "guild_registrar",
                                                   "speaker": "Регистратор подвигов",
                                                   "line": chinese, "source": "deepseek"}
        app = create_app(self.store.path)
        app.state.store = self.store
        app.state.journal = NarrativeJournal()
        app.state.speech = SimpleNamespace(synthesize=lambda actor, text, **kwargs: text.encode())
        audio = next(route.endpoint for route in app.routes if route.path == "/api/dialogue/audio")
        request = SimpleNamespace(app=app)
        conversation = self.campaign.snapshot()["conversation"]
        self.assertNotEqual(conversation["line"], chinese)
        with self.assertRaises(HTTPException) as error:
            audio(DialogueSpeech(seq=self.event.seq, line=chinese), request, self.owner)
        self.assertEqual(error.exception.status_code, 404)
        response = audio(DialogueSpeech(seq=self.event.seq, line=conversation["line"]), request, self.owner)
        self.assertEqual(response.body, conversation["line"].encode())

    def test_npc_reactions_are_generated_and_playable_only_in_their_scene(self):
        campaign = self.campaign
        campaign.location = "smithy"
        remote = campaign.world.record("npc_routine", "clerk", job="work")
        campaign._set_reaction(remote, "clerk", "Займусь бумагами.")
        self.event.details["_selected_narration"] = "Поручение готово."
        spoken = []
        line = "В ратуше снова пахнет чернилами."

        def speak(*args, **kwargs):
            spoken.append(args[2])
            return line

        app = create_app(self.store.path)
        app.state.store = self.store
        app.state.journal = NarrativeJournal(SimpleNamespace(speak=speak, select=lambda *args: None),
                                             save_line=self.store.save_generated_line)
        app.state.speech = SimpleNamespace(synthesize=lambda actor, text, **kwargs: text.encode())
        self.addCleanup(app.state.journal.close)
        heartbeat = next(route.endpoint for route in app.routes if route.path == "/api/heartbeat")
        audio = next(route.endpoint for route in app.routes if route.path == "/api/dialogue/audio")
        request = SimpleNamespace(app=app)

        def beat(seq):
            command = Heartbeat(tab_id="proximity", seq=seq, visible_ready=True, client_version=CLIENT_VERSION)
            return run(heartbeat(command, request, self.owner))

        snapshot = beat(1)
        self.assertIsNone(snapshot["reaction"])
        self.assertIsNone(snapshot["events"][-1]["speech"])
        app.state.journal.close()
        self.assertEqual(spoken, [])
        campaign.location = "town_hall"
        self.assertIsNone(beat(2)["reaction"])
        local = campaign.world.record("npc_routine", "clerk", job="work")
        campaign._set_reaction(local, "clerk", "Займусь бумагами.")
        beat(3)
        app.state.journal.close()
        self.assertEqual(spoken, ["clerk"])
        self.assertEqual(beat(4)["reaction"]["seq"], local.seq)
        command = DialogueSpeech(seq=local.seq, line=line)
        self.assertEqual(audio(command, request, self.owner).body, line.encode())

        campaign.npc_jobs["clerk"] = "take_break"
        snapshot = beat(5)
        self.assertIsNone(snapshot["reaction"])
        self.assertFalse(snapshot["events"][-1]["speech_nearby"])
        self.assertEqual(snapshot["events"][-1]["speech"]["line"], line)
        with self.assertRaises(HTTPException) as error:
            audio(command, request, self.owner)
        self.assertEqual(error.exception.status_code, 404)

    def test_mercenary_proximity_follows_their_actual_outing(self):
        campaign = self.campaign
        member = "party_lada"
        campaign.location = "guild_board"
        self.assertTrue(campaign._speaker_nearby(member))
        solo = independent_campaign(campaign, member, ADVENTURERS[member])
        solo.location = "smithy"
        campaign.adventurer_stock[member]["outing"] = True
        self.assertFalse(campaign._speaker_nearby(member))
        campaign.location = "smithy"
        self.assertTrue(campaign._speaker_nearby(member))
        solo._move("market")
        self.assertFalse(campaign._speaker_nearby(member))

    def test_dungeon_combat_lesson_is_rendered_in_heartbeat_and_journal(self):
        lesson = self.campaign.world.record("combat_lesson", "hero", enemy="boss", lesson="quake")
        app = create_app(self.store.path)
        app.state.store = self.store
        app.state.journal = NarrativeJournal()
        self.addCleanup(app.state.journal.close)
        heartbeat = next(route.endpoint for route in app.routes if route.path == "/api/heartbeat")
        journal = next(route.endpoint for route in app.routes if route.path == "/api/journal")
        request = SimpleNamespace(app=app)
        expected = NarrativeJournal().entry(lesson, "world")["text"]
        self.assertIn("как противник готовит ударную волну", expected)

        for seq in (1, 2):
            command = Heartbeat(tab_id="dungeon", seq=seq, visible_ready=True, client_version=CLIENT_VERSION)
            snapshot = run(heartbeat(command, request, self.owner))
            entry = next(event for event in snapshot["events"] if event["seq"] == lesson.seq)
            self.assertEqual(entry["text"], expected)

        page = run(journal(request, hero_owner=self.owner))
        entry = next(event for event in page["events"] if event["seq"] == lesson.seq)
        self.assertEqual(entry["text"], expected)

    def test_combat_practice_is_rendered_in_heartbeat_and_journal(self):
        practice = [
            (self.campaign.world.record("combat_practice", "hero", action="distract"), "отвлекать противника"),
            (self.campaign.world.record("combat_practice", "hero", action="strike"), "наносить сильный удар"),
            (self.campaign.world.record("adventurer_solo_practice", "party_lada", action="magic"),
             "применять заклинание"),
        ]
        app = create_app(self.store.path)
        app.state.store = self.store
        app.state.journal = NarrativeJournal()
        self.addCleanup(app.state.journal.close)
        heartbeat = next(route.endpoint for route in app.routes if route.path == "/api/heartbeat")
        journal = next(route.endpoint for route in app.routes if route.path == "/api/journal")
        request = SimpleNamespace(app=app)
        command = Heartbeat(tab_id="practice", seq=1, visible_ready=True, client_version=CLIENT_VERSION)

        for result in (run(heartbeat(command, request, self.owner)), run(journal(request, hero_owner=self.owner))):
            text = {event["seq"]: event["text"] for event in result["events"]}
            for event, expected in practice:
                self.assertIn(expected, text[event.seq])

    def test_journal_failure_does_not_interrupt_heartbeat(self):
        broken = self.campaign.world.record("adventurer_solo_practice", "party_lada", action="strike")
        kept = self.campaign.world.record("victory", "hero", gold=1, xp=1)
        app = create_app(self.store.path)
        app.state.store = self.store
        journal = app.state.journal = NarrativeJournal()
        self.addCleanup(journal.close)
        heartbeat = next(route.endpoint for route in app.routes if route.path == "/api/heartbeat")
        command = Heartbeat(tab_id="journal", seq=1, visible_ready=True, client_version=CLIENT_VERSION)
        original_entry = journal.entry

        def entry(event, *args, **kwargs):
            if event["seq"] == broken.seq:
                raise ValueError("invalid journal entry")
            return original_entry(event, *args, **kwargs)

        with patch.object(journal, "entry", side_effect=entry), self.assertLogs("hero_remote.game_server", level="ERROR"):
            snapshot = run(heartbeat(command, SimpleNamespace(app=app), self.owner))
        for field in ("events", "feed"):
            seqs = {event["seq"] for event in snapshot[field]}
            self.assertIn(kept.seq, seqs)
            self.assertNotIn(broken.seq, seqs)

    def test_journal_includes_level_and_actual_item_rarity(self):
        journal = NarrativeJournal()
        for kind, details, expected in (
            ("loot", {"rarity": "blue"}, "blue"),
            ("smith_trade", {"action": "upgrade_weapon", "gold": 5, "rarity": "purple"}, "purple"),
            ("gear_broken", {}, None),
        ):
            with self.subTest(kind=kind):
                event = self.campaign.world.record(kind, "hero", item="short_sword.1.4", **details)
                item, = journal.entry(event, "world")["items"]
                self.assertGreater(item["level"], 0)
                self.assertEqual(item["rarity"], expected)
