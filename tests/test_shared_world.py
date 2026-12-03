import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from hero_remote.campaign import ADVENTURERS, SURFACE_RESPAWN_TICKS
from hero_remote.local_quests import BEACON_STAGES, BEACON_STORY
from hero_remote.session import SessionStore, _owner_key
from hero_remote.shared_world import GREETING_PAIR_INTERVAL_TICKS, SOCIAL_INTERVAL_TICKS, public_actor
from hero_remote.solo_adventures import independent_campaign
from hero_remote.world import DAYLIGHT_TICKS, TICK_SECONDS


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

    def test_visitors_keep_distinct_positions_when_another_leaves_the_office(self):
        first, second = self.campaign(0), self.campaign(1)
        first.location = second.location = "quarry_office"
        member = next(iter(ADVENTURERS))
        solo = independent_campaign(first, member, ADVENTURERS[member])
        solo.location = first.location
        first.solo_worlds[member] = solo

        snapshots = [self.store.read(owner) for owner in self.owners]
        first_spot, second_spot = [snapshot["standing_position"] for snapshot in snapshots]
        member_spot = next(actor["outing"]["standing_position"] for actor in snapshots[0]["guild_adventurers"]
                           if actor["id"] == member)
        self.assertNotIn(None, (first_spot, second_spot, member_spot))
        self.assertEqual(len({first_spot, second_spot, member_spot}), 3)
        self.assertEqual(snapshots[0]["shared_actors"][0]["outing"]["standing_position"], second_spot)

        first.location = "square"
        self.assertEqual(self.store.read(self.owners[1])["standing_position"], second_spot)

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

    def test_greetings_vary_after_reunions_and_do_not_repeat_in_place(self):
        first, second = self.campaign(0), self.campaign(1)
        realm = self.store._realm
        first.location = second.location = "square"

        def greetings(campaign):
            return [event.details["speech"]["line"] for event in campaign.world.events if event.kind == "shared_meeting"]

        realm.interact()
        [original] = greetings(first)
        self.assertNotEqual(original, greetings(second)[0])

        second.location = "market"
        realm.interact()
        realm.phase.tick += SOCIAL_INTERVAL_TICKS
        second.location = "square"
        realm.interact()
        self.assertEqual(greetings(first), [original])

        realm.phase.tick += GREETING_PAIR_INTERVAL_TICKS
        realm.interact()
        self.assertEqual(len(greetings(first)), 2)
        self.assertNotEqual(greetings(first)[-1], original)
        realm.phase.tick += GREETING_PAIR_INTERVAL_TICKS
        realm.interact()
        self.assertEqual(len(greetings(first)), 2)

    def test_heroes_in_a_crowd_greet_at_most_one_peer_at_a_time(self):
        for seed, name in enumerate(("Третий герой", "Четвёртая героиня", "Пятый герой", "Шестой герой")):
            owner = self.store.create(name, "male", 100 + seed)
            self.keys.append(_owner_key(owner))
        realm = self.store._realm
        for index in range(len(self.keys)):
            self.campaign(index).location = "square"
        realm.interact()
        realm.interact()

        counts = [sum(event.kind == "shared_meeting" for event in self.campaign(index).world.events)
                  for index in range(len(self.keys))]
        self.assertTrue(any(counts))
        self.assertLessEqual(max(counts), 1)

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

    def test_surface_victory_rotates_species_and_post_for_both_owners_after_restart(self):
        first, second = self.campaign(0), self.campaign(1)
        first.location = second.location = "creek"
        kind, post = first._enemy_kind("creek"), first._surface_post("creek")
        first._start_combat(kind, self.clock.now)
        enemy_id = first.world.combat.enemy_id
        first.world.actors[enemy_id].hp = 1
        first.world.combat.choices.update({"hero": "attack", enemy_id: "defend"})
        self.step(6)
        self.assertTrue(any(event.kind == "victory" and event.details["enemy"] == enemy_id
                            for event in first.world.events))
        self.assertEqual(tuple(first.corpses[enemy_id]["position"]), post)
        self.assertEqual(second._surface_generation("creek"), 1)
        self.assertNotIn("creek", {entry["location"] for entry in second._surface_encounters()})
        self.store._save(self.keys[0], self.store._get(self.keys[0]))
        self.restart()
        self.step(SURFACE_RESPAWN_TICKS)
        first, second = self.campaign(0), self.campaign(1)
        for campaign in (first, second):
            self.assertEqual(campaign._enemy_kind("creek"), "reed_viper")
            self.assertNotEqual(campaign._surface_post("creek"), post)
            self.assertIsNone(campaign._surface_claim("creek"))
        self.assertEqual(first._surface_post("creek"), second._surface_post("creek"))

    def test_five_tavern_beds_are_shared_and_a_refused_guest_can_book_after_release(self):
        first, second = self.campaign(0), self.campaign(1)
        self.store._realm.phase.tick = DAYLIGHT_TICKS
        first.npc_jobs["innkeeper"] = "work"
        sleepers = [first, *(independent_campaign(first, member, ADVENTURERS[member])
                             for member in tuple(ADVENTURERS)[:4])]
        for guest in sleepers:
            guest.location = "tavern_upper"
            guest.world.hero.gold = 20
            guest.world.hero.hp = 45
            self.assertTrue(guest._book_tavern_room())
            self.assertEqual(guest.world.hero.gold, 15)
        self.assertCountEqual([guest._sleeping_bed() for guest in sleepers], range(5))
        second.location = "tavern"
        before = second.world.hero.gold
        self.assertTrue(second._book_tavern_room())
        self.assertEqual(second.world.events[-1].kind, "tavern_full")
        self.assertEqual(second._conversation()["npc"], "innkeeper")
        self.assertIsNone(second.travel)
        self.assertEqual(second.world.hero.gold, before)
        released = sleepers[-1]
        bed = released.rest_bed
        released.world.tick = released.rest_until
        released._check_rest()
        self.assertEqual(released.world.events[-1].details["healed"], 15)
        self.assertTrue(second._book_tavern_room())
        self.assertTrue(second._book_tavern_room())
        self.assertEqual(second.travel.tavern_bed, bed)
        self.assertEqual(second._tavern_reservations()[second], bed)

    def test_hospital_selects_an_unoccupied_bed_and_releases_it_when_recovered(self):
        first, second = self.campaign(0), self.campaign(1)
        patients = [first, *(independent_campaign(first, member, ADVENTURERS[member])
                             for member in tuple(ADVENTURERS)[:4])]
        for guest in (*patients, second):
            guest.location = "hospital"
            guest.world.recovery_end_tick = guest.world.tick + 20
            guest._assign_hospital_bed()
        self.assertCountEqual([guest.hospital_bed for guest in patients], range(5))
        self.assertIsNone(second.hospital_bed)
        bed = patients[-1].hospital_bed
        patients[-1].world.recovery_end_tick = 0
        second._assign_hospital_bed()
        self.assertEqual(second.hospital_bed, bed)
        rows = self.store.read(self.owners[0])["shared_actors"]
        outing = next(row["outing"] for row in rows if row["id"] == self.actor_ids[1])
        self.assertEqual(outing["hospital_bed"], bed)

    def test_critical_patient_reserves_a_couch_during_healing_cooldown(self):
        campaign = self.campaign(0)
        world = campaign.world
        campaign.location = "hospital"
        world.hero.hp = 1
        world.healing_ready_tick = world.tick + 20
        self.assertTrue(campaign._recovering_at_hospital())
        campaign._assign_hospital_bed()
        self.assertEqual(campaign.snapshot()["hospital_bed"], campaign.hospital_bed)
        self.assertIsNotNone(campaign.hospital_bed)
        world.tick = world.healing_ready_tick
        self.assertIsNone(campaign.snapshot()["hospital_bed"])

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
