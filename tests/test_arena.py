import json
import unittest
from dataclasses import asdict
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import Mock, patch

from hero_remote.arena import ARENA_ROUND_TICKS, ARENA_SEARCH_TICKS, ArenaMatch, arena_prize, comparable, freeze_fighter
from hero_remote.campaign import ADVENTURERS, Campaign, Quest, Travel
from hero_remote.equipment import RECIPE_CATALOG
from hero_remote.learning_teacher import LESSON_INTERVAL_SECONDS
from hero_remote.session import SessionStore, _owner_key
from hero_remote.shared_world import SharedWorld
from hero_remote.store import dump_campaign, load_campaign
from hero_remote.world import SIGN_COOLDOWN_TICKS, TICK_SECONDS


def guild(seed=19):
    campaign = Campaign(seed)
    campaign.location = "guild_board"
    return campaign


def advance(campaign):
    campaign.advance((campaign.world.tick + 1) * TICK_SECONDS)


class ArenaTests(unittest.TestCase):
    def test_resolved_duel_rounds_reach_the_right_characters_and_teacher(self):
        campaign = guild()
        event = campaign.call_arena("lesson", "Ый")
        opponent = event.details["opponent_id"]
        self.assertIn(opponent, ADVENTURERS)
        campaign.learning.enabled = True
        campaign.learning.submit = submit = Mock()
        campaign.learning.for_actor("hero").seconds = LESSON_INTERVAL_SECONDS - 5
        for _ in range(ARENA_SEARCH_TICKS + ARENA_ROUND_TICKS):
            advance(campaign)
        [round_] = campaign.arena_duel.rounds
        for actor in ("hero", opponent):
            state = campaign.learning.for_actor(actor)
            [row] = [row for row in state.rows.values() if row["situation"] == "arena_combat"]
            self.assertEqual(row["action"], round_["choices"][actor])
            self.assertEqual(row["outcome"]["hp"], round_["hp"][actor] - 100)
            self.assertFalse(state.pending)
        _, actor, episodes = submit.call_args.args
        self.assertEqual(actor, "hero")
        self.assertIn("arena_combat", {episode.situation for episode in episodes})

    def test_duel_uses_independent_pools_and_preserves_them_on_reload(self):
        mage, knight = guild(), guild(21)
        mage.world.hero.specialization = "class_mage"
        mage.world.hero.learned_spells = ["mage_damage_1"]
        knight.world.hero.specialization = "class_knight"
        match = ArenaMatch("resource-test", [freeze_fighter(mage, "mage", "Mage", player=True),
                                               freeze_fighter(knight, "knight", "Knight", player=True)], 0,
                           phase="fight")
        facts = match.resolve(lambda actor, _, options: "magic" if "magic" in options else "strike")
        self.assertEqual(facts["resources_spent"], {"mage": 9, "knight": 6})
        restored = ArenaMatch(**json.loads(json.dumps(asdict(match))))
        self.assertEqual(restored.snapshot("mage", position=None)["hero_resource"],
                         {"kind": "mana", "current": 17, "max": 24})
        self.assertEqual(restored.snapshot("knight", position=None)["hero_resource"],
                         {"kind": "might", "current": 11, "max": 16})

    def test_refusals_and_idempotent_charge(self):
        campaign = guild()
        campaign.world.prana = 74
        snapshot = campaign.snapshot()
        self.assertEqual(snapshot["arena_block"], "Нужно 75 праны")
        self.assertEqual(snapshot["arena_prana_cost"], 75)
        self.assertIsNone(campaign.call_arena("denied", "Ый"))
        self.assertEqual(campaign.world.prana, 74)
        self.assertIsNone(campaign.arena_duel)
        campaign.world.prana = 75
        campaign.world.sign_ready_tick = 1
        self.assertIsNone(campaign.snapshot()["arena_block"])
        event = campaign.call_arena("yes", "Ый")
        self.assertEqual(event.details["prana"], 75)
        self.assertIs(campaign.call_arena("yes", "Ый"), event)
        opponent = event.details["opponent_id"]
        self.assertTrue(campaign._arena_reserved(opponent))
        self.assertEqual(campaign.world.sign_ready_tick, SIGN_COOLDOWN_TICKS)
        self.assertEqual((campaign.world.prana, campaign.minds["hero"].trust), (0, 35))
        self.assertIsNone(campaign.intervene("positive", "blocked", 0))
        self.assertIsNotNone(campaign.possession.entry_block())
        self.assertEqual(campaign.location, "guild_board")
        self.assertEqual(campaign.arena_duel.phase, "search")
        self.assertFalse(any(event.kind == "arena_transferred" for event in campaign.world.events))

    def test_live_fight_win_preserves_quest_and_rewards_once_after_reload(self):
        campaign = guild()
        campaign.world.hero.damage = 300
        campaign.quest = Quest(1, "forest", "accepted")
        campaign.call_arena("match", "Ый")
        for _ in range(ARENA_SEARCH_TICKS - 1):
            advance(campaign)
        self.assertEqual(campaign.arena_duel.phase, "search")
        self.assertEqual(campaign.location, "guild_board")
        advance(campaign)
        self.assertEqual(campaign.arena_duel.phase, "fight")
        self.assertEqual(campaign.location, "arena")
        self.assertEqual(sum(event.kind == "arena_transferred" for event in campaign.world.events), 1)
        campaign = load_campaign(json.loads(json.dumps(dump_campaign(campaign))))
        campaign.world.set_paused(False, 0)
        item = "wet_towel.cloth.guild.1"
        gold = campaign.world.hero.gold
        xp = campaign.world.hero.xp
        durability = campaign.durability.copy()
        with patch("hero_remote.campaign.arena_prize", return_value={"item": item, "rarity": "purple"}):
            for _ in range(20):
                advance(campaign)
                if not campaign.arena_duel:
                    break
        self.assertEqual(campaign.location, "guild_gate")
        self.assertEqual(campaign.quest.status, "accepted")
        self.assertEqual(campaign.world.hero.xp, xp)
        self.assertEqual(campaign.durability, durability)
        self.assertEqual(campaign.world.hero.gold, gold + 12)
        self.assertEqual(campaign.minds["hero"].trust, 40)
        self.assertEqual(campaign.backpack[-1].scars, ("arena_mark",))
        self.assertIn("wet_towel.cloth", campaign.discovered)
        self.assertEqual(campaign.call_arena("match", "Ый").kind, "arena_called")
        self.assertEqual(campaign.world.hero.gold, gold + 12)

    def test_call_interrupts_active_work_and_always_finds_an_opponent(self):
        campaign = guild()
        campaign.location = "field"
        campaign.quest = Quest(1, "forest", "accepted")
        campaign.party = ["party_taya"]
        for member in ADVENTURERS:
            campaign.adventurer_stock[member]["outing"] = True
        enemy = campaign.world.start_combat("training")
        campaign.world.set_paused(True, 0)
        campaign.travel = Travel("field", "square", 0, 20)
        campaign.pastime = {"action": "practice_ability", "target": "field", "until": 20}
        campaign.rest_until = campaign.prayer_until = 20
        campaign.world.pending_sign = campaign.world.record("sign", "hero", request_id="before-arena",
                                                           kind_of_sign="positive", effect="heal")
        campaign.world.recovery_end_tick = 20
        campaign.world.hero.hp = 0
        campaign.world.prana = 75
        campaign.minds["hero"].trust = 0
        self.assertIsNone(campaign.snapshot()["arena_block"])

        event = campaign.call_arena("interrupt", "Ый")
        self.assertEqual((event.details["trust_change"], event.details["opponent_id"]), (0, "arena-sparring"))
        self.assertEqual((campaign.location, campaign.world.prana, campaign.world.hero.hp), ("field", 0, 1))
        self.assertFalse(any((campaign.world.paused, campaign.world.combat, campaign.travel, campaign.pastime,
                              campaign.party, campaign.rest_until, campaign.prayer_until,
                              campaign.world.pending_sign, campaign.world.recovery_end_tick)))
        self.assertNotIn(enemy, campaign.world.actors)
        self.assertEqual(campaign.quest.status, "accepted")
        origin = campaign.snapshot()["arena"]["origin"]
        self.assertEqual((origin["travel"]["origin"], origin["travel"]["destination"]), ("field", "square"))
        campaign = load_campaign(json.loads(json.dumps(dump_campaign(campaign))))
        campaign.world.set_paused(False, 0)
        self.assertEqual(campaign.snapshot()["arena"]["origin"]["travel"]["path"], json.loads(json.dumps(origin["travel"]["path"])))
        self.assertEqual(campaign.snapshot()["activity"], "idle")
        for _ in range(ARENA_SEARCH_TICKS + 15):
            advance(campaign)
            if not campaign.arena_duel:
                break
        self.assertEqual(campaign.location, "guild_gate")
        campaign.world.prana = 75
        self.assertIsNone(campaign.call_arena("again", "Ый"))
        self.assertEqual(campaign.world.prana, 75)

    def test_cooldown_uses_real_time_after_finish_and_survives_reload(self):
        campaign = guild()
        clock = [5000]
        campaign.world.event_clock = lambda: clock[0]
        campaign.world.hero.damage = 300
        called = campaign.call_arena("first", "Ый")
        self.assertEqual(campaign.snapshot()["arena_cooldown_fraction"], 0)
        clock[0] += 17
        for _ in range(ARENA_SEARCH_TICKS + 20):
            advance(campaign)
            if campaign.arena_duel is None:
                break
        self.assertIsNone(campaign.arena_duel)
        self.assertEqual(campaign.snapshot()["arena_cooldown_fraction"], 1)
        self.assertEqual(campaign.snapshot()["arena_block"], "Арена через 03:00:00")
        self.assertIs(campaign.call_arena("first", "Ый"), called)
        saved = json.loads(json.dumps(dump_campaign(campaign)))
        for data in (saved, {key: value for key, value in saved.items() if key != "arena_ready_at"}):
            with self.subTest(legacy=data is not saved):
                reloaded = load_campaign(data)
                reloaded.world.event_clock = lambda: clock[0]
                reloaded.world.prana = 80
                clock[0] = 5017 + 5400
                self.assertTrue(reloaded.world.paused)
                self.assertEqual(reloaded.snapshot()["arena_cooldown_fraction"], 0.5)
                self.assertEqual(reloaded.snapshot()["arena_block"], "Арена через 01:30:00")
                clock[0] = 5017 + 10799
                self.assertIsNone(reloaded.call_arena("again", "Ый"))
                self.assertEqual(reloaded.world.prana, 80)
                clock[0] += 1
                self.assertIsNone(reloaded.snapshot()["arena_block"])
                self.assertIsNotNone(reloaded.call_arena("again", "Ый"))
                self.assertEqual(reloaded.world.prana, 5)

    def test_pairing_overlapping_searches_restores_both_and_hides_fight(self):
        left, right, viewer = (guild(seed) for seed in (1, 2, 3))
        realm = SharedWorld()
        for owner, campaign in enumerate((left, right, viewer)):
            realm.attach(str(owner), SimpleNamespace(campaign=campaign, dirty=False))
        first = left.call_arena("first", "Ый")
        npc = first.details["opponent_id"]
        self.assertTrue(realm._can_see_outing(viewer, left))
        realm.phase.tick = 4
        right.call_arena("second", "Ыя")
        self.assertIs(left.arena_duel, right.arena_duel)
        self.assertEqual((left.location, right.location), ("guild_board", "guild_board"))
        self.assertEqual(left.arena_duel.transfer_tick, 4 + ARENA_SEARCH_TICKS)
        self.assertFalse(left._arena_reserved(npc))
        self.assertEqual(first.details["opponent"], "Ыя")
        self.assertEqual(right.world.prana, 25)
        copies = [load_campaign(json.loads(json.dumps(dump_campaign(row)))) for row in (left, right)]
        reopened = SharedWorld()
        for owner, campaign in enumerate(copies):
            reopened.attach(str(owner), SimpleNamespace(campaign=campaign, dirty=False))
            campaign.world.set_paused(False, 0)
        self.assertIs(copies[0].arena_duel, copies[1].arena_duel)
        reopened.phase.tick = ARENA_SEARCH_TICKS
        advance(copies[0])
        advance(copies[1])
        self.assertEqual([row.location for row in copies], ["arena", "guild_board"])
        self.assertEqual(copies[0].arena_duel.phase, "search")
        self.assertTrue(copies[0].snapshot()["arena"]["arrived"])
        reopened.phase.tick = 4 + ARENA_SEARCH_TICKS
        advance(copies[0])
        advance(copies[1])
        self.assertEqual([row.location for row in copies], ["arena", "arena"])
        self.assertEqual(copies[0].arena_duel.phase, "fight")
        self.assertFalse(reopened._can_see_outing(viewer, copies[0]))

    def test_duel_limit_prize_odds_and_technical_refund(self):
        campaign = guild()
        campaign.location = "market"
        campaign.minds["hero"].trust = 15
        campaign.call_arena("refund", "Ый")
        self.assertEqual(campaign.world.prana, 25)
        campaign._cancel_arena()
        campaign._cancel_arena()
        self.assertEqual((campaign.world.prana, campaign.minds["hero"].trust), (100, 15))
        self.assertEqual(campaign.location, "market")
        self.assertEqual(sum(event.kind == "arena_cancelled" for event in campaign.world.events), 1)
        self.assertEqual(campaign.snapshot()["arena_cooldown_fraction"], 0)
        campaign.call_arena("draw", "Ый")
        match = campaign.arena_duel
        for _ in range(12):
            match.resolve(lambda *_: "defend")
        self.assertEqual(match.outcome, "draw")
        self.assertTrue(comparable(5, 12, 8, 18))
        self.assertFalse(comparable(5, 12, 8, 18.1))
        self.assertFalse(comparable(5, 12, 9, 18))
        rewards = {}
        for seed in range(600):
            prize = arena_prize(seed, 30, "class_mage")
            if prize:
                recipe = RECIPE_CATALOG[prize["item"]]
                self.assertIn("class_mage", recipe.classes)
                self.assertEqual(recipe.tier, 5 if prize["rarity"] == "gold" else 4)
                rewards[prize["rarity"]] = rewards.get(prize["rarity"], 0) + 1
        self.assertGreater(rewards["purple"], rewards["gold"])
        self.assertGreater(rewards["gold"], 0)

    def test_fifty_simultaneous_ready_heroes_get_independent_pairs(self):
        realm = SharedWorld()
        players = [guild(seed) for seed in range(50)]
        for owner, campaign in enumerate(players):
            realm.attach(str(owner), SimpleNamespace(campaign=campaign, dirty=False))
        for owner, campaign in enumerate(players):
            self.assertIsNotNone(campaign.call_arena(f"call-{owner}", f"Герой {owner}"))
        self.assertEqual(len({campaign.arena_duel.id for campaign in players}), 25)
        self.assertTrue(all(len(campaign.arena_duel.players) == 2 for campaign in players))
        self.assertTrue(all(campaign.world.prana == 25 for campaign in players))
        realm = SharedWorld(arena_pair_heroes=False)
        left, right = guild(18), guild(26)
        for owner, campaign in enumerate((left, right)):
            realm.attach(str(owner), SimpleNamespace(campaign=campaign, dirty=False))
        self.assertIsNotNone(left.call_arena("left", "Ый"))
        self.assertIsNotNone(right.call_arena("right", "Ыя"))
        self.assertNotEqual(left.arena_duel.id, right.arena_duel.id)

    def test_saved_session_receipt_survives_restart(self):
        with TemporaryDirectory() as directory:
            database = Path(directory) / "arena.sqlite"
            now = [5000]
            store = SessionStore(database, clock=lambda: 100, wall_clock=lambda: now[0])
            owner = store.create("Тихомир", "male", 19)
            store._get(_owner_key(owner)).campaign.location = "guild_board"
            called = store.call_arena(owner, "stable")
            self.assertEqual(called["prana"], 25)
            store.close()

            now[0] += 600
            reopened = SessionStore(database, clock=lambda: 100, wall_clock=lambda: now[0])
            try:
                repeated = reopened.call_arena(owner, "stable")
            finally:
                reopened.close()
            self.assertEqual(repeated["arena_call"], called["arena_call"])
            self.assertEqual(repeated["prana"], 25)
            self.assertEqual(repeated["divine_trust"], 35)
