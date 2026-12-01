import json
import unittest

from hero_remote.campaign import ADVENTURERS, Campaign, Travel
from hero_remote.conversation import (MAX_CONVERSATIONS, MAX_NARRATED, MAX_TURNS, WEEK_TICKS,
                                      Conversation, reminder, retain, select_topic, valid_mentions)
from hero_remote.inventory import ITEM_NAMES
from hero_remote.local_quests import BEACON_STAGES, BEACON_STORY
from hero_remote.narrative import NarrativeJournal
from hero_remote.solo_adventures import independent_campaign
from hero_remote.store import dump_campaign, load_campaign
from hero_remote.world import DAY_CYCLE_TICKS, DAYLIGHT_TICKS, TICK_SECONDS


def thread(identifier, tick=0, topic="discovery"):
    participants = [{"id": "party_lada", "name": "Лада"}, {"id": "party_taya", "name": "Тая"}]
    return Conversation(identifier, participants, "tavern", tick, topic)


class ConversationTest(unittest.TestCase):
    def test_topics_follow_known_facts_and_shift_once(self):
        self.assertEqual(select_topic("tavern_chat", ("camp_found",), weather="rain", social=True), "trail")
        self.assertEqual(select_topic("tavern_chat", weather="rain", social=True), "weather")
        self.assertEqual(select_topic("tavern_chat", weather="clear", social=True), "meal")
        scene = thread("first")
        self.assertTrue(scene.shift("trail"))
        self.assertFalse(scene.shift("discovery"))

    def test_history_and_narrated_lines_are_bounded(self):
        history = {}
        for index in range(MAX_CONVERSATIONS + 1):
            retain(history, thread(str(index)))
        self.assertEqual(len(history), MAX_CONVERSATIONS)
        self.assertNotIn("0", history)
        scene = history["1"]
        for seq in range(MAX_TURNS + 1):
            self.assertEqual(scene.add(seq, "party_lada", "Лада", "Вот и след.", "camp_found"), seq < MAX_TURNS)
        for seq in range(MAX_TURNS):
            self.assertEqual(scene.refine(seq, "Вижу след."), seq < MAX_NARRATED)
        self.assertEqual(len(scene.snapshot()["turns"]), 4)

    def test_reminder_is_deterministic_and_limited_by_pair(self):
        past = thread("first")
        past.close()
        history = {past.id: past}
        again = thread("second", 100)
        self.assertEqual(reminder(history, again), past.summary)
        again.reminded = past.summary
        again.close()
        retain(history, again)
        self.assertIsNone(reminder(history, thread("third", 200)))
        self.assertEqual(reminder(history, thread("later", 100 + WEEK_TICKS)), again.summary)

    def test_foreign_name_and_catalog_item_are_rejected(self):
        context = {"allowed": ("Лада", "Тая"), "known_names": ("Лада", "Тая", "Мира", "Семён"),
                   "known_items": ("Дверной щит",), "fact": "Лада рассказала о находке."}
        self.assertFalse(valid_mentions("Мира видела находку.", **context))
        self.assertFalse(valid_mentions("Передай это Семёну.", **context))
        self.assertFalse(valid_mentions("Смотри, дверной щит вернулся.", **context))
        self.assertTrue(valid_mentions("У Лады находка цела.", **context))

    def test_narrator_keeps_author_line_when_model_adds_a_foreign_name(self):
        class ForeignName:
            def speak(self, *args, **kwargs):
                return "Семён уже слышал про находку."

        journal = NarrativeJournal(ForeignName())
        line = {"npc": "party_lada", "speaker": "Лада", "seq": 1, "line": "Вернёмся к разговору.",
                "_thread_context": {"topic": "discovery", "location": "tavern",
                                    "summary": "Лада и Тая говорили о находке.", "turns": [],
                                    "reminder": None, "allowed": ("Лада", "Тая"), "remaining": True}}
        event = {"seq": 1, "kind": "conversation_turn", "details": {"topic": "О находке"}}
        journal.dialogue(line, event, "demo")
        journal._worker.join(1)
        self.assertIsNone(journal.dialogue(line, event, "demo", generate=False))
        self.assertTrue(journal.use_dialogue(line, "demo", line["line"], event))
        self.assertEqual(journal.thread_metrics()["rejected_mentions"], 1)

    def test_night_table_thread_records_turns_and_survives_save(self):
        campaign = Campaign(42)
        campaign.world.tick = DAYLIGHT_TICKS + 5
        partner = "party_taya"
        solo = independent_campaign(campaign, partner, ADVENTURERS[partner])
        solo.location = "tavern"
        campaign.adventurer_stock[partner]["night_social"] = True
        campaign.location = "tavern"
        campaign.pastime = {"action": "tavern_chat", "target": "tavern", "night": True,
                            "started": campaign.world.tick, "until": campaign.world.tick + 100}
        event = campaign.world.record("tavern_chat", "hero", location="tavern", speaker_id=partner)
        event.details["speech"] = campaign._dialogue_line(event)
        campaign._thread_for_event(event, event.details["speech"])
        for step in (1, 2):
            campaign.world.tick = event.tick + step * int(8 / TICK_SECONDS)
            campaign._advance_table_thread()
        snapshot = campaign._conversation()["thread"]
        self.assertEqual([turn["speaker"] for turn in snapshot["turns"]],
                         [partner, "hero", partner])
        restored = load_campaign(json.loads(json.dumps(dump_campaign(campaign))))
        self.assertEqual(restored._conversation()["thread"], snapshot)
        restored.travel = Travel("tavern", "square", restored.world.tick, restored.world.tick + 1)
        restored._expire_thread()
        self.assertEqual(restored._conversation_history()[0]["state"], "ended")
        self.assertEqual(restored.world.events[-1].kind, "conversation_ended")

    def test_beacon_chain_completes_after_loading_and_notifies_the_shared_host(self):
        host = Campaign(19)
        host.world.tick = 300
        traveler = independent_campaign(host, "party_taya", ADVENTURERS["party_taya"])
        traveler.completed_quests = 1
        traveler.world.hero.level = 3
        for index, key in enumerate(BEACON_STAGES):
            traveler.location = "guild_gate"
            traveler.retreating = False
            self.assertEqual(traveler._beacon_work(), key)
            self.assertEqual(traveler.local_quests[key], "available")
            traveler.local_goal = key
            quest = BEACON_STORY[key]
            traveler.location = quest.office
            traveler._local_work(0)
            accepted = next(event for event in reversed(traveler.world.events)
                            if event.kind == "local_quest_accepted")
            self.assertEqual(accepted.details["target"], key)
            traveler._reward_local_quest(key)
            self.assertEqual(host.beacon_stage, index)
            if index:
                context = traveler._voice_context(quest.giver, accepted)["quest"]
                self.assertEqual(context["previous_finding"], BEACON_STORY[BEACON_STAGES[index - 1]].evidence[0].finding)
            traveler.location = quest.destination
            traveler._local_work(0)
            self.assertEqual(traveler.local_quests[key], "objective_complete")
            host = load_campaign(json.loads(json.dumps(dump_campaign(host))))
            traveler = host.solo_worlds["party_taya"]
            traveler.location = quest.office
            traveler._local_work(0)
            self.assertEqual(host.beacon_stage, index + 1)
            self.assertEqual(host.world.events[-1].kind, "beacon_progress")
            self.assertEqual(host.world.events[-1].details["completed"], index == len(BEACON_STAGES) - 1)
            # A repeated reward request for the same stage must not pay or advance it again.
            gold = traveler.world.hero.gold
            traveler._reward_local_quest(key)
            self.assertEqual(traveler.world.hero.gold, gold)
        self.assertIsNone(traveler._beacon_work())
        self.assertTrue(host.world.events[-1].details["completed"])

    def test_hero_follows_beacon_chain_autonomously_after_restarting(self):
        campaign = Campaign(19)
        campaign.world.hero.level, campaign.world.hero.gold, campaign.completed_quests = 3, 25, 1
        restored = False
        for tick in range(1, DAY_CYCLE_TICKS + 1):
            campaign.advance(tick * TICK_SECONDS)
            if campaign.beacon_stage == 1 and not restored:
                campaign = load_campaign(json.loads(json.dumps(dump_campaign(campaign))))
                campaign.world.set_paused(False, tick * TICK_SECONDS)
                restored = True
            if campaign.beacon_stage == len(BEACON_STAGES):
                break
        self.assertTrue(restored)
        self.assertEqual(campaign.beacon_stage, len(BEACON_STAGES))
        self.assertEqual(tuple(event.details["target"] for event in campaign.world.events if event.kind == "beacon_progress"),
                         BEACON_STAGES)
        self.assertTrue(campaign.snapshot()["beacon_lit"])

    def test_each_promise_settles_from_world_facts(self):
        for kind in ("meet", "show", "treat"):
            for expected in ("fulfilled", "broken"):
                with self.subTest(kind=kind, expected=expected):
                    campaign = Campaign(42)
                    campaign.world.tick = DAY_CYCLE_TICKS + DAYLIGHT_TICKS + 1
                    campaign.location = "tavern"
                    campaign.npc_jobs["tavern_server"] = "work"
                    scene = Conversation("hero:1", [{"id": "hero", "name": "Герой"},
                                                     {"id": "tavern_server", "name": "Мира"}],
                                         "tavern", 1, "meal")
                    item = "rolling_pin" if kind == "show" else None
                    due = DAY_CYCLE_TICKS + DAYLIGHT_TICKS if kind == "meet" else None
                    scene.promise(kind, "hero", "tavern_server", due=due, item=item)
                    scene.close()
                    retain(campaign.conversations, scene)
                    campaign.world.hero.gold = 4
                    if expected == "fulfilled" and kind == "show":
                        campaign.equipment["main_hand"] = item
                    if expected == "broken" and kind == "show":
                        campaign.equipment["main_hand"] = None
                    if expected == "broken" and kind == "meet":
                        campaign.world.tick = 2 * DAY_CYCLE_TICKS
                    if expected == "broken" and kind == "treat":
                        campaign.world.hero.gold = 1
                    campaign._check_conversation_promises()
                    self.assertEqual(scene.promises[0]["state"], expected)
                    self.assertEqual(campaign.world.events[-1].details["state"], expected)
                    if kind == "meet" and expected == "fulfilled":
                        self.assertEqual(campaign.pastime["action"], "meet")
                    if kind == "treat" and expected == "fulfilled":
                        self.assertEqual(campaign.world.hero.gold, 2)

    def test_tavern_rotates_present_adventurers_and_only_discusses_fresh_gear(self):
        campaign = Campaign(42)
        campaign.location = "tavern"
        campaign.world.tick = DAYLIGHT_TICKS + 5
        for member in ("party_taya", "party_lada", "party_vara"):
            solo = independent_campaign(campaign, member, ADVENTURERS[member])
            solo.location = "tavern"
            campaign.adventurer_stock[member]["night_social"] = True
        item = "ledger.heavy.archive.3"
        speakers = []
        topics = []
        for loot in ("junk", item, item):
            campaign.world.record("loot", "hero", item=loot)
            campaign.world.tick += 1
            campaign.pastime = {"action": "tavern_chat", "target": "tavern", "night": True, "until": 0}
            self.assertTrue(campaign._run_pastime(0))
            event = campaign.world.events[-1]
            speech = campaign._dialogue_line(event)
            campaign._thread_for_event(event, speech)
            speakers.append(speech["npc"])
            thread = campaign.conversations[campaign.active_conversation]
            topics.append(thread.topic)
            campaign.world.tick += int(8 / TICK_SECONDS)
            campaign._advance_table_thread()
            if thread.topic == "discovery":
                self.assertIn(ITEM_NAMES[item], thread.turns[-1]["line"])
            campaign._close_thread(thread)
            campaign.world.tick += 1
        self.assertEqual(set(speakers), {"party_taya", "party_lada", "party_vara"})
        self.assertEqual([topic == "discovery" for topic in topics], [False, True, False])

    def test_broken_promise_to_absent_person_is_a_journal_only_event(self):
        campaign = Campaign(42)
        campaign.location = "square"
        scene = thread("unkept")
        scene.promise("show", "hero", "tavern_server", item="fine_outfit")
        scene.close()
        retain(campaign.conversations, scene)
        campaign._check_conversation_promises()
        self.assertEqual(campaign.world.events[-1].kind, "conversation_promise")
        self.assertIsNone(campaign._conversation())

    def test_party_travel_has_at_most_four_turns_without_stopping(self):
        campaign = Campaign(42)
        campaign.travel = Travel("square", "tavern", 0, 300)
        campaign.party = ["party_taya"]
        campaign.world.tick = int(30 / TICK_SECONDS)
        campaign._advance_route_thread()
        self.assertIsNone(campaign._route_dialogue())
        for _ in range(6):
            campaign.world.tick += int(8 / TICK_SECONDS)
            campaign._advance_route_thread()
        self.assertEqual(len(campaign.conversations[campaign.active_conversation].turns), 4)
        self.assertIsNotNone(campaign.travel)
