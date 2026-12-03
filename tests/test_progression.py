import json
import unittest
from collections import Counter

from hero_remote.campaign import ADVENTURERS, Campaign
from hero_remote.campaign_map import FORTRESS_SUPPLY_ROOMS
from hero_remote.decisions import Traits, decision_options
from hero_remote.flavor import PEER_TRADE_LINES
from hero_remote.inventory import Stack, gear_allowed
from hero_remote.progression import MASTERY_THRESHOLDS, RESPEC_COST, RESPEC_SECONDS, allocate_aptitudes, starting_vocation
from hero_remote.solo_adventures import advance_outings, independent_campaign
from hero_remote.store import dump_campaign, load_campaign
from hero_remote.world import ROUND_TICKS, TICK_SECONDS, World


def copy_save(campaign):
    return json.loads(json.dumps(dump_campaign(campaign)))


class ProgressionTest(unittest.TestCase):
    def test_new_adventurers_share_the_hero_start_and_restore_saved_progress(self):
        campaign = Campaign(42)
        saved = copy_save(campaign)
        del saved["adventurer_stock"]["party_zlata"]
        for world in (campaign, load_campaign(saved)):
            self.assertEqual(world._surface_level(), 1)
            for member, adventurer in ADVENTURERS.items():
                with self.subTest(member=member):
                    solo = independent_campaign(world, member, adventurer)
                    hero = solo.world.hero
                    self.assertEqual((hero.level, hero.xp, hero.hp, hero.max_hp), (1, 0, 100, 100))
                    self.assertEqual((hero.gold, hero.potions), (world.world.hero.gold, world.world.hero.potions))
                    self.assertEqual(solo.equipment, world.equipment)
                    self.assertEqual(solo.equipment_rarity, world.equipment_rarity)
                    self.assertEqual([stack.item for stack in solo.backpack], ["potion"])
                    self.assertIsNone(hero.specialization)
                    self.assertIsNone(world._adventurer(member)["class"])
                    self.assertEqual(hero.guild_training, 0)
                    self.assertFalse(hero.skill_experience)
                    self.assertFalse(hero.learned_spells)

        solo = campaign.solo_worlds["party_zlata"]
        solo.world.hero.level = campaign.adventurer_stock["party_zlata"]["level"] = 7
        solo.world.hero.specialization = "class_knight"
        solo.world.hero.guild_training = 2
        solo._equip_upgrade("sword.slash.guild.2", rarity="green")
        restored = load_campaign(copy_save(campaign))
        view = restored._adventurer("party_zlata")
        self.assertEqual((view["level"], view["guild_training"]), (7, 2))
        self.assertEqual(view["equipment_details"]["main_hand"]["rarity"], "green")

    def test_hidden_stash_grows_from_real_wins_and_chests(self):
        campaign = Campaign(42)
        world = campaign.world
        hero = world.hero
        hero.specialization = "class_trickster"
        hero.skill_experience["hidden_stash"] = MASTERY_THRESHOLDS[0] - 1
        initial_gold = hero.gold
        for kind, cap in (("training", None), ("forest", 0), ("forest", None)):
            campaign.location = "field" if kind == "training" else "forest"
            campaign.surface_claims.clear()
            campaign._start_combat(kind, 0)
            fight = world.combat
            self.assertNotIn("distract", world.combat_options("hero"))
            fight.reward_level_cap = cap
            world.actors[fight.enemy_id].hp = 1
            fight.choices.update(hero="attack", **{fight.enemy_id: "defend"})
            start = len(world.events)
            world._resolve_round(0)
            for event in world.events[start:]:
                campaign._apply_combat_event(event, fight.enemy_id)
        self.assertEqual(hero.gold - initial_gold, 2)
        self.assertEqual(campaign._class_rules()["mastery"]["rank"], 1)
        restored = load_campaign(copy_save(campaign))
        restored.location = next(iter(FORTRESS_SUPPLY_ROOMS))
        restored.delve_level = 5
        restored.chests[restored.location] = {"state": "approaching", "approach_until": 0}
        self.assertTrue(restored._check_chest(0))
        self.assertTrue(restored._check_chest(0))
        self.assertEqual(restored.world.hero.gold - initial_gold, 6)
        self.assertEqual(restored._class_rules()["mastery"]["experience"], MASTERY_THRESHOLDS[0] + 1)
        finds = [event.details["source"] for event in restored.world.events if event.kind == "hidden_stash"]
        self.assertEqual(finds, ["victory", "chest"])

    def test_active_mastery_improves_the_effect_in_combat(self):
        world = World()
        hero = world.hero
        enemy = world.actors[world.start_combat("forest", 0)]
        enemy.armor = 5
        hero.specialization, hero.damage = "class_knight", 12
        strike = world.attack_damage(hero, enemy, "strike")
        self.assertGreater(strike, world.attack_damage(hero, enemy, "attack"))
        hero.skill_experience["strike"] = MASTERY_THRESHOLDS[-1]
        self.assertEqual(world.attack_damage(hero, enemy, "strike") - strike, 6)

        hero.specialization = "class_mage"
        guarded = world.attack_damage(hero, enemy, "magic", True)
        self.assertLess(guarded, world.attack_damage(hero, enemy, "magic"))
        hero.skill_experience["magic"] = MASTERY_THRESHOLDS[-1]
        self.assertGreater(world.attack_damage(hero, enemy, "magic", True), guarded)
        self.assertEqual(world.attack_damage(hero, enemy, "magic", True), world.attack_damage(hero, enemy, "magic"))

        hero.specialization, hero.hp = "class_healer", 40
        initial_healing = world.first_aid_health()
        hero.skill_experience["first_aid"] = MASTERY_THRESHOLDS[-1]
        self.assertEqual(world.first_aid_health() - initial_healing, 9)
        world.combat.choices.update(hero="first_aid", **{enemy.actor_id: "attack"})
        incoming = world.attack_damage(enemy, hero, "attack")
        world._resolve_round(0)
        details = world.events[-1].details
        self.assertEqual(details["ability_guard"], incoming // 2)
        self.assertEqual(hero.hp, 40 + initial_healing + 9 - (incoming - incoming // 2))

    def test_initial_class_varies_across_seeds_after_melee_practice(self):
        classes = Counter()
        for seed in range(80):
            campaign = Campaign(seed)
            hero = campaign.world.hero
            mind = campaign.minds["hero"]
            mind.preferences["melee"] = 70
            hero.level = 3
            vocation = starting_vocation(seed)
            hero.aptitudes = allocate_aptitudes(mind, hero.level, hero.aptitudes, vocation=vocation)
            observation = campaign._observation("hero", "class_choice", "specialize",
                                                {**hero.aptitudes, "vocation": vocation}, campaign._class_options(), ())
            classes[campaign.decide(observation).action_id] += 1
        self.assertEqual(set(classes), {"class_knight", "class_mage", "class_trickster", "class_healer"})
        self.assertLess(classes["class_knight"], 48)

    def test_spell_lessons_charge_gold_at_the_instructor_and_survive_a_save(self):
        campaign = Campaign(42)
        campaign.location = "guild_training"
        campaign.npc_jobs["guild_instructor"] = "work"
        hero = campaign.world.hero
        hero.specialization = "class_knight"
        hero.gold = 35
        self.assertFalse(campaign._buy_spell_lesson())
        hero.aptitudes["magic"] = 3
        campaign.location = "square"
        self.assertFalse(campaign._buy_spell_lesson())
        campaign.location = "guild_training"
        self.assertTrue(campaign._buy_spell_lesson())
        self.assertEqual(hero.gold, 21)
        self.assertEqual(hero.learned_spells, ["flint_spark"])
        self.assertFalse(campaign._buy_spell_lesson())

        legacy = copy_save(campaign)
        del legacy["world"]["actors"]["hero"]["learned_spells"]
        self.assertEqual(load_campaign(legacy).world.hero.learned_spells, [])
        restored = load_campaign(copy_save(campaign))
        self.assertEqual([spell["ready"] for spell in restored._class_rules()["spells"]], [True, False])
        restored.world.set_paused(False, 0)
        restored.npc_jobs["guild_instructor"] = "work"
        restored.world.hero.gold = 24
        self.assertTrue(restored._buy_spell_lesson())
        self.assertFalse(restored._buy_spell_lesson())
        self.assertEqual(restored.world.hero.gold, 6)

    def test_personal_preferences_change_class_in_same_guild_situation(self):
        paths = {
            "class_knight": {"melee": 100},
            "class_mage": {"magic": 100},
            "class_trickster": {"cunning": 100},
            "class_hunter": {"cunning": 90, "animals": 95},
        }
        for specialization, preferences in paths.items():
            with self.subTest(specialization=specialization):
                campaign = Campaign(4)
                campaign.location = "guild_training"
                mind = campaign.minds["hero"]
                mind.preferences.update(preferences)
                hero = campaign.world.hero
                hero.level, hero.aptitudes = 3, {}
                campaign._guild()
                campaign._guild()
                self.assertEqual(hero.specialization, specialization)
                restored = load_campaign(copy_save(campaign))
                self.assertEqual(restored.world.hero.specialization, specialization)
                self.assertEqual(restored.minds["hero"].preferences, preferences)

    def test_animal_affinity_can_lead_an_adventurer_to_hunter_training(self):
        host = Campaign(0)
        member = "party_vara"
        host.minds[member].preferences.update(cunning=100, animals=95)
        solo = independent_campaign(host, member, ADVENTURERS[member])
        self.assertIsNone(solo.world.hero.specialization)
        self.assertEqual(solo._usable_weapon(), "rolling_pin")
        solo.location = "guild_training"
        solo.world.hero.level, solo.world.hero.aptitudes = 3, {}
        solo._guild()
        solo._guild()
        self.assertEqual(solo.world.hero.specialization, "class_hunter")
        self.assertTrue(all(gear_allowed(item, "class_hunter") for item in solo._smith_stock().values()))
        self.assertTrue(solo._tame_enemy("rat"))
        self.assertEqual(host.adventurer_stock[member]["pet"], "rat")
        restored = load_campaign(copy_save(host))
        self.assertEqual(restored.solo_worlds[member].world.hero.specialization, "class_hunter")
        self.assertEqual(restored.adventurer_stock[member]["pet"], "rat")

    def test_hero_hunter_adopts_and_trains_own_pet_once_per_trip(self):
        campaign = Campaign(6)
        hero = campaign.world.hero
        hero.specialization, hero.gold = "class_hunter", 90
        campaign.minds["hero"].preferences["animals"] = 95
        self.assertTrue(campaign._tame_enemy("bat"))
        self.assertFalse(campaign._tame_enemy("rat"))
        self.assertEqual(campaign._guild_target(), "guild_kennel")
        campaign.location = "guild_kennel"
        campaign._guild()
        self.assertEqual((hero.pet, hero.pet_rank, hero.gold), ("bat", 1, 82))
        restored = load_campaign(copy_save(campaign))
        restored._train_own_pet()
        self.assertEqual((restored.world.hero.pet_rank, restored.world.hero.gold), (1, 82))

    def test_adventurer_pet_experience_can_lead_to_hunter_class(self):
        host = Campaign(0)
        member = "party_lada"
        solo = independent_campaign(host, member, ADVENTURERS[member])
        solo.world.hero.specialization = "class_trickster"
        solo.location = "creek"
        self.assertTrue(solo._tame_enemy("rat"))
        self.assertEqual(solo.minds["hero"].preferences["animals"], 70)
        solo.location = "guild_training"
        solo.world.hero.gold = 90
        solo._guild()
        self.assertEqual(solo.world.hero.specialization, "class_hunter")
        self.assertEqual(host.adventurer_stock[member]["pet"], "rat")

    def test_completed_solo_outing_also_earns_pet_training_progress(self):
        host = Campaign(0)
        member = "party_lada"
        adventurer = ADVENTURERS[member]
        solo = independent_campaign(host, member, adventurer)
        stock = host.adventurer_stock[member]
        stock.update(pet="rat", outing=True)
        solo.location, solo.world.location, solo.retreating = "forest", "outside", True
        solo._move("square")
        for tick in range(1, 100):
            host.world.tick = tick
            advance_outings(host, {member: adventurer}, tick * TICK_SECONDS)
            if stock.get("pet_expeditions"):
                break
        self.assertEqual((stock["pet_expeditions"], solo.world.hero.trips), (1, 1))
        self.assertEqual(stock["potions"], 1)

    def test_successful_practice_updates_and_persists_skill_mastery(self):
        campaign = Campaign(42)
        campaign.location = "field"
        hero = campaign.world.hero
        hero.specialization = "class_mage"
        hero.learned_spells = ["household_spell"]
        hero.skill_experience["magic"] = MASTERY_THRESHOLDS[0] - 1
        campaign.practice_ability = "magic"
        campaign._start_combat("training", 0.)
        target = campaign.world.actors[campaign.world.combat.enemy_id]
        damage = campaign.world.attack_damage(hero, target, "magic")
        for tick in range(1, ROUND_TICKS + 1):
            campaign.advance(tick * TICK_SECONDS)
        self.assertEqual(hero.skill_experience["magic"], MASTERY_THRESHOLDS[0])
        self.assertEqual(campaign.world.attack_damage(hero, target, "magic"), damage + 1)
        restored = load_campaign(copy_save(campaign))
        [skill] = restored.snapshot()["skill_mastery"]
        self.assertEqual((skill["id"], skill["rank"]), ("magic", 1))
        self.assertEqual(restored.minds["hero"].preferences["magic"], 52)

    def test_backpack_replaces_worn_gear_with_best_compatible_copy(self):
        campaign = Campaign()
        campaign.world.hero.specialization = "class_knight"
        campaign.durability["main_hand"] = 19
        uid = campaign.equipment_uid["main_hand"]
        campaign.backpack = [
            Stack("long_sword.3.4", durability=8, rarity="white"),
            Stack("long_sword.3.4", durability=17, rarity="blue"),
            Stack("wand.5.4", rarity="gold"),
            Stack("full_plate.5.4", durability=0, rarity="gold"),
            Stack("mail.2.0", durability=25),
            Stack("potion"),
            Stack("junk"),
            Stack("junk"),
        ]
        campaign.advance(TICK_SECONDS)

        self.assertEqual(campaign.equipment["main_hand"], "long_sword.3.4")
        self.assertEqual(campaign.equipment_rarity["main_hand"], "blue")
        self.assertEqual(campaign.durability["main_hand"], 17)
        self.assertEqual(campaign.equipment["outfit"], "mail.2.0")
        self.assertIn(Stack("long_sword.3.4", durability=8, rarity="white"), campaign.backpack)
        self.assertIn(Stack("rolling_pin", durability=19, rarity="white", uid=uid), campaign.backpack)
        self.assertEqual(len(campaign.backpack), 8)
        self.assertFalse(campaign._equip_spare())

    def test_guild_assigns_level_points_and_class_grants_only_its_ability(self):
        campaign = Campaign()
        world = campaign.world
        hero = world.hero
        campaign.location = "guild_training"
        campaign.minds["hero"].preferences = {"medicine": 100}
        hero.aptitudes = {"care": 1}
        world.award_xp(120)
        self.assertEqual(hero.level, 3)
        campaign.advance(TICK_SECONDS)
        self.assertEqual(hero.aptitudes["care"], 3)
        campaign.advance(2 * TICK_SECONDS)
        self.assertEqual(hero.specialization, "class_healer")
        hero.hp = 65
        world.start_combat("training", now=1)
        self.assertIn("first_aid", world.combat_options("hero"))
        for incompatible in ("strike", "magic", "distract"):
            self.assertNotIn(incompatible, world.combat_options("hero"))
        self.assertTrue(world.submit("hero", world.combat_token("hero"), "first_aid", 1))
        for tick in range(1, ROUND_TICKS + 1):
            world.advance(1 + tick * TICK_SECONDS)
        self.assertEqual(hero.hp, 83)
        self.assertEqual(hero.potions, 1)
        self.assertNotIn("first_aid", world.combat_options("hero"))

    def test_autonomous_guild_reset_and_24_hour_limit_survive_save(self):
        campaign = Campaign()
        campaign.location = "guild_training"
        campaign.world.event_clock = lambda: 10_000
        hero = campaign.world.hero
        hero.gold = 90
        hero.level = 3
        hero.aptitudes = {"brawn": 3}
        hero.specialization = "class_knight"
        campaign._equip_upgrade("long_sword.3.4", durability=11, rarity="blue")
        sword = campaign._worn_stack("main_hand")
        campaign.backpack = [Stack("staff.3.3", durability=21), Stack("rolling_pin")]
        mind = campaign.minds["hero"]
        mind.traits = Traits(bravery=40, curiosity=40, greed=0)
        mind.preferences = {"medicine": 100}
        campaign.advance(TICK_SECONDS)

        self.assertEqual(hero.specialization, "class_healer")
        self.assertEqual(hero.aptitudes["care"], 3)
        self.assertEqual(hero.gold, 90 - RESPEC_COST)
        self.assertEqual(campaign.world.events[-1].kind, "class_reset")
        self.assertIn(sword, campaign.backpack)
        restored = load_campaign(copy_save(campaign))
        restored.world.set_paused(False, 0)
        restored._equip_spare()
        self.assertEqual(restored.equipment["main_hand"], "staff.3.3")
        self.assertTrue(all(gear_allowed(item, "class_healer") for item in restored._smith_stock().values()))
        restored.world.event_clock = lambda: 10_000 + RESPEC_SECONDS - 1
        self.assertFalse(restored._reset_class({"magic": 3}, "class_mage"))
        self.assertEqual(restored.world.hero.gold, 90 - RESPEC_COST)
        restored.world.event_clock = lambda: 10_000 + RESPEC_SECONDS
        self.assertTrue(restored._reset_class({"magic": 3}, "class_mage"))
        self.assertEqual(restored.world.hero.gold, 90 - 2 * RESPEC_COST)

    def test_legacy_class_save_keeps_incompatible_gear_even_with_full_pack(self):
        campaign = Campaign()
        campaign._equip_upgrade("tower_shield.3.1", durability=12, rarity="green")
        shield = campaign._worn_stack("off_hand")
        campaign.backpack = [Stack("junk")] * 8
        data = copy_save(campaign)
        hero_data = data["world"]["actors"]["hero"]
        hero_data.pop("aptitudes")
        hero_data.update(specialization="class_mage", level=3)
        restored = load_campaign(data)

        self.assertEqual(restored.world.hero.aptitudes, {"magic": 3})
        self.assertIsNone(restored.equipment["off_hand"])
        self.assertEqual(restored.world.hero.armor, 0)
        self.assertIn(shield, restored.backpack)
        self.assertFalse(restored.snapshot()["inventory"][-1]["wearable"])

    def test_trade_speech_follows_the_partner_side_of_each_deal(self):
        for action in PEER_TRADE_LINES:
            with self.subTest(action=action):
                campaign = Campaign()
                campaign.location = "guild_board"
                campaign.backpack = [Stack("guard_outfit", durability=40)]
                campaign.world.hero.potions = 0

                def decide(observation):
                    expected = action if observation.actor_id == "hero" else "accept_trade"
                    return next(option for option in decision_options(observation) if option.action_id == expected)

                campaign.decide = decide
                self.assertTrue(campaign._guild_trade())
                event = campaign.world.events[-1]
                speech = campaign.snapshot()["conversation"]
                self.assertEqual(event.details["action"], action)
                self.assertEqual(speech["npc"], event.details["speaker_id"])
                self.assertIn(speech["line"], PEER_TRADE_LINES[action])
