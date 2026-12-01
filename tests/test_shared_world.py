import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from hero_remote.campaign import ADVENTURERS
from hero_remote.local_quests import BEACON_STAGES, BEACON_STORY
from hero_remote.session import SessionStore, _owner_key
from hero_remote.shared_world import public_actor
from hero_remote.world import TICK_SECONDS


class Clock:
    now = 0.

    def __call__(self):
        return self.now


class SharedWorldTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name) / "shared.sqlite"
        self.clock = Clock()
        self.store = SessionStore(self.path, clock=self.clock)
        self.addCleanup(lambda: self.store.close())
        self.owners = [self.store.create("Первый герой", "male", 12),
                       self.store.create("Вторая героиня", "female", 57)]
        self.keys = list(map(_owner_key, self.owners))
        self.actor_ids = list(map(public_actor, self.keys))

    def campaign(self, index):
        return self.store._get(self.keys[index]).campaign

    def step(self, count=1):
        for _ in range(count):
            self.clock.now += TICK_SECONDS
            self.store.step_all()

    def restart(self):
        self.store.close()
        self.store = SessionStore(self.path, clock=self.clock)

    def test_shared_clock_and_canonical_roster_across_owners(self):
        first, second = self.campaign(0), self.campaign(1)
        self.assertIs(first.solo_worlds, second.solo_worlds)
        self.assertIs(first.adventurer_stock, second.adventurer_stock)
        self.assertIs(first.world.phase_clock, second.world.phase_clock)
        self.assertIs(first.learning.for_actor("party_klim"), second.learning.for_actor("party_klim"))
        self.assertIsNot(first.learning.for_actor("hero"), second.learning.for_actor("hero"))
        self.step(4)
        self.assertEqual((first.world.tick, second.world.tick, first.world.phase_clock.tick), (4, 4, 4))
        first.party = [next(iter(ADVENTURERS))]
        self.assertNotIn(first.party[0], second._group_candidates())

    def test_beacon_is_observed_by_both_players_and_survives_a_new_host(self):
        first, second = self.campaign(0), self.campaign(1)
        key = BEACON_STAGES[-1]
        first.beacon_stage = len(BEACON_STAGES) - 1
        second.local_quests[key] = "objective_complete"
        second.local_evidence[key] = [step.place for step in BEACON_STORY[key].evidence]
        second._reward_local_quest(key)
        for owner in self.owners:
            snapshot = self.store.read(owner)
            self.assertTrue(snapshot["beacon_lit"])
            self.assertTrue(any(event["kind"] == "beacon_progress" and event["details"]["completed"]
                                for event in self.store.journal_page(owner)["events"]))
        self.store.delete_hero(self.keys[0])
        self.restart()
        self.assertTrue(self.store.read(self.owners[1])["beacon_lit"])

    def test_only_colocated_actors_meet_and_both_memories_survive_restart(self):
        first, second = self.campaign(0), self.campaign(1)
        first.location, second.location = "guild_board", "guild_reception"
        realm = self.store._realm
        realm.interact()
        self.assertNotIn(self.actor_ids[1], first.minds["hero"].relationships)
        first.location = second.location = "guild_board"
        realm.interact()
        realm.interact()
        first_mind, second_mind = first.minds["hero"], second.minds["hero"]
        self.assertEqual(first_mind.relationships[self.actor_ids[1]], 51)
        self.assertEqual(second_mind.relationships[self.actor_ids[0]], 51)
        self.assertEqual(first_mind.recent[-1].event_id, second_mind.recent[-1].event_id)
        self.store._save(self.keys[0], self.store._get(self.keys[0]))
        self.restart()
        self.assertEqual(self.campaign(0).minds["hero"].relationships[self.actor_ids[1]], 51)
        self.assertEqual(self.campaign(1).minds["hero"].relationships[self.actor_ids[0]], 51)
        snapshot = self.store.read(self.owners[0])
        visible = snapshot["shared_actors"]
        self.assertEqual(snapshot["conversation"]["npc"], self.actor_ids[1])
        self.assertIn(self.actor_ids[1], snapshot["audible_speakers"])
        self.assertEqual(visible[0]["id"], self.actor_ids[1])
        self.assertNotIn(self.keys[1], json.dumps(visible))
        self.step()
        self.assertEqual(self.campaign(0).minds["hero"].relationships[self.actor_ids[1]], 51)
        self.assertEqual(self.campaign(1).minds["hero"].relationships[self.actor_ids[0]], 51)

    def test_surface_encounter_is_claimed_once_across_owners(self):
        first, second = self.campaign(0), self.campaign(1)
        first.location = second.location = "creek"
        first._start_combat("rat", self.clock.now)
        second._start_combat("rat", self.clock.now)
        self.assertIsNotNone(first.world.combat)
        self.assertIsNone(second.world.combat)
        self.assertEqual(second._surface_claim("creek")["actor"], self.actor_ids[0])
        first._release_surface(defeated=True)
        self.assertIn("respawn", second._surface_claim("creek"))

    def test_joint_expedition_actual_combat_rewards_and_bilateral_memory(self):
        first, second = self.campaign(0), self.campaign(1)
        first.location = second.location = "creek"
        first.world.hero.gold = second.world.hero.gold = 20
        result = self.store.invite_expedition(self.owners[0], self.actor_ids[1])
        self.assertEqual(result["shared_expedition"]["leader"], self.actor_ids[0])
        self.restart()
        first, second = self.campaign(0), self.campaign(1)
        self.assertEqual(self.store.read(self.owners[1])["shared_expedition"]["leader"], self.actor_ids[0])
        first._start_combat("rat", self.clock.now)
        enemy = first.world.actors[first.world.combat.enemy_id]
        enemy.hp = 9
        first.world.combat.bounty = 12
        # Cross-owner assistance is resolved by the ordinary battle pipeline.
        self.step(6)
        self.assertTrue(any(event.kind == "shared_expedition_round" for event in second.world.events))
        self.assertTrue(any(event.kind == "victory" for event in first.world.events))
        self.assertGreater(second.world.hero.gold, 20)
        self.assertGreater(second.world.hero.xp, 0)
        self.assertFalse(self.store._realm.expeditions)
        self.assertEqual(first.minds["hero"].confidence, 55)
        self.assertEqual(second.minds["hero"].confidence, 55)
        for campaign in (first, second):
            joined = next(row for row in campaign.learning.for_actor("hero").rows.values()
                          if row["situation"] == "join_party")
            self.assertGreater(joined["outcome"]["gold"], 0)
            self.assertEqual(joined["outcome"]["social"], 1)
        self.assertTrue(any(memory.outcome == "joint_victory" and self.actor_ids[1] in memory.tags
                            for memory in first.minds["hero"].important))
        self.assertTrue(any(memory.outcome == "victory" and self.actor_ids[0] in memory.tags
                            for memory in second.minds["hero"].important))

    def test_roster_transfer_keeps_actor_identity_and_compact_nonhost_saves(self):
        first, second = self.campaign(0), self.campaign(1)
        member = next(iter(ADVENTURERS))
        identity = first.learning.for_actor(member).identity
        first._mind(member).remember("shared-memory", "guild_chat", ("guild_board",), important=True)
        self.step()
        self.store._save(self.keys[1], self.store._get(self.keys[1]))
        with sqlite3.connect(self.path) as db:
            raw = json.loads(db.execute("SELECT data FROM worlds WHERE owner=?", (self.keys[1],)).fetchone()[0])
        self.assertEqual(set(raw["state"]["learning"]), {"hero"})
        self.assertNotIn("solo_worlds", raw["state"])
        self.store.delete_hero(self.keys[0])
        self.restart()
        self.assertEqual(self.campaign(1).learning.for_actor(member).identity, identity)
        self.assertIn("shared-memory", self.campaign(1)._mind(member)._seen)
