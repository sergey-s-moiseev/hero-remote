import json
import unittest
from unittest.mock import patch

from hero_remote.campaign import Campaign
from hero_remote.decisions import Decision
from hero_remote.item_journal import journal_catalog
from hero_remote.journal import recent_feed
from hero_remote.narrative import NarrativeJournal
from hero_remote.store import dump_campaign, load_campaign
from hero_remote.world import SIGN_COOLDOWN_TICKS, TICK_SECONDS


class ItemJournalTest(unittest.TestCase):
    ordinary = "wet_towel.cloth.guild.1"
    variant = "wet_towel.cloth.tavern.1"

    def found(self, campaign, item, rarity="white", *, action="take_loot", scripted=False):
        campaign.loot[campaign.location] = [{"item": item, "rarity": rarity, "scripted": scripted}]
        decide = campaign.decide

        def choose(obs):
            if obs.situation == "loot":
                return Decision(action, "loot" if action == "take_loot" else "travel")
            return decide(obs)

        with patch.object(campaign, "decide", side_effect=choose):
            self.assertTrue(campaign._collect_loot())
        return next((event for event in reversed(campaign.world.events) if event.kind == "loot"), None)

    def test_silhouette_persists_and_accumulates_origins_without_duplicates(self):
        campaign = Campaign(117)
        campaign.location = "forest"
        self.assertIsNone(self.found(campaign, self.ordinary, action="leave_loot"))
        self.assertEqual(campaign.discovered, {})
        first = self.found(campaign, self.ordinary)
        self.assertTrue(first.details["showcase"])
        self.assertEqual(first.details["card"]["item"], self.ordinary)
        second = self.found(campaign, self.variant)
        self.assertNotIn("showcase", second.details)
        self.assertTrue(self.found(campaign, self.variant, scripted=True).details["quiet_gear"])
        campaign._sell_spares(campaign._spare_gear())
        saved = json.loads(json.dumps(dump_campaign(campaign)))
        campaign = load_campaign(saved)
        snapshot = campaign.snapshot()
        self.assertEqual(snapshot["item_journal_total"], len(journal_catalog()))
        self.assertEqual(len(snapshot["item_journal_catalog"]), 278)
        entry, = snapshot["item_journal"]
        self.assertEqual(entry["silhouette"], "wet_towel.cloth")
        self.assertEqual([origin["id"] for origin in entry["origins"]], ["guild", "tavern"])
        self.assertEqual(entry["first_place"], "forest")
        self.assertEqual(campaign.item_journal_metrics["item_discovered"], 1)
        self.assertEqual(campaign.item_journal_metrics["loot_showcase"], 1)
        del saved["discovered"]
        self.assertEqual(load_campaign(saved).discovered, {})

    def test_hero_equips_and_explains_upgrade_in_same_tick(self):
        campaign = Campaign(117)
        campaign.location = "forest"
        campaign._equip_upgrade(self.ordinary, rarity="white")
        tick = campaign.world.tick

        found = self.found(campaign, self.variant, "purple")

        snapshot = campaign.snapshot()
        self.assertNotIn("hesitation", snapshot)
        self.assertEqual(campaign.world.tick, tick)
        self.assertEqual(campaign.equipment["outfit"], self.variant)
        self.assertTrue(found.details["showcase"])
        self.assertIn("Проверим в деле", found.details["_reaction"]["line"])
        choice = next(row for row in recent_feed(campaign.world.events) if row["kind"] == "gear_choice")
        self.assertTrue(choice["details"]["equipped"])
        self.assertEqual(choice["details"]["reason"], "stronger")
        entry = NarrativeJournal().entry(choice, "test")
        self.assertIn("Лучше по характеристикам.", entry["text"])
        self.assertTrue(entry["speech"]["line"])
        self.assertEqual(entry["items"][0]["rarity"], "purple")

        campaign.world.hero.hp = 70
        campaign.world.prana = 80
        sign = campaign.intervene("negative", "accepted", 0)
        self.assertIn(sign.details["effect"], {"lightning", "gold_loss"})
        self.assertIs(campaign.intervene("negative", "accepted", 0), sign)
        self.assertEqual(campaign.world.prana, 55)
        self.assertEqual(campaign.world.sign_ready_tick, SIGN_COOLDOWN_TICKS)
        self.assertEqual(campaign.equipment["outfit"], self.variant)

    def test_keep_better_gear_without_announcement_or_card(self):
        campaign = Campaign(117)
        campaign.location = "forest"
        campaign._equip_upgrade(self.ordinary, rarity="purple")
        found = self.found(campaign, self.variant, "white")

        self.assertEqual(campaign.equipment["outfit"], self.ordinary)
        self.assertTrue(any(stack.item == self.variant for stack in campaign.backpack))
        self.assertTrue(found.details["quiet_gear"])
        self.assertNotIn("showcase", found.details)
        self.assertNotIn("_reaction", found.details)
        self.assertIsNone(NarrativeJournal().entry(found, "test")["text"])
        self.assertFalse(any(row["kind"] in {"gear_choice", "loot"} for row in recent_feed(campaign.world.events)))
        campaign._equip_spare()
        self.assertFalse(any(event.kind == "gear_choice" for event in campaign.world.events))

    def test_legacy_pending_choice_is_resolved_on_load(self):
        campaign = Campaign(117)
        campaign.location = "forest"
        campaign._equip_upgrade(self.ordinary, rarity="white")
        self.assertTrue(campaign._add_pack_item(self.variant, rarity="purple", acquisition="loot"))
        saved = json.loads(json.dumps(dump_campaign(campaign)))
        saved["hesitation"] = {"slot": "outfit", "location": "forest", "until_tick": 100,
                               "uids": [campaign.backpack[-1].uid, campaign.equipment_uid["outfit"]]}
        restored = load_campaign(saved)
        self.assertEqual(restored.equipment["outfit"], self.variant)
        self.assertNotIn("hesitation", dump_campaign(restored))
        self.assertNotIn("hesitation", restored.snapshot())
        restored.world.set_paused(False, 0)
        restored.advance(TICK_SECONDS)
        self.assertEqual(restored.world.tick, 1)
