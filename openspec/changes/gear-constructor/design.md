# The Builder of Things - Design

## Context

Now the thing is a catalog record. `CATALOG` (`hero_remote/equipment.py:144` ) assembled `_make_item()` (`:130` ) family, level and finishing; The save stores the record ID, and the copy stores three parallel dictionaries on the campaign: `equipment` (slot → identifier), `durability`, `equipment_rarity` (`hero_remote/campaign.py:363-366`, `__init__` ), plus a backpack of `Stack` (`hero_remote/inventory.py:50`). Numbers read `WEAPON_DAMAGE`, `OUTFIT_ARMOR`, `SHIELD_ARMOR` and `item_bonuses()` (`inventory.py:17-29`, `:66` They're being carried to the hero. `_sync_equipment_bonuses()` (`campaign.py:4803`). He's throwing the booty. `_drop_loot()` (`campaign.py:2899` ) `Random(f"equipment-v1:…")` The blacksmith's stock. `_smith_stock()` (`:4589` ) `smith-v1:` Gift from above. `_apply_sign_effect()` (`:1311` ) `gift-v1:`. Characteristics apply `World.attack_damage()` (`hero_remote/world.py:302` ) and heal `_healing_gain()` (`:613`). Classes allow forms through `gear_types` (`hero_remote/progression.py:48-70` in `gear_allowed()` (`inventory.py:75`). Conservation versions - constants in `hero_remote/store.py:13-15` The envelope collects `_envelope()` (`hero_remote/session.py:102` ), the discrepancy of versions throws the world into `_restore_session()` (`:284`).

Client: `EquipmentVisual.build()` (`godot/equipment_visuals.gd:16` ) load `gear/<shape>.glb` or constructs an object procedurally (`_weapon`, `_offhand`, `_armour`, `_accessory`, `:110-278`); `HeroAvatar._apply_equipment()` and `_update_generated()` placing objects (`godot/assets/hero_avatar.gd:165`, `:288`), `CatalogHero.wear()` (`godot/assets/catalog_hero.gd:123` ) puts on clothes from the wardrobe. Interface: `renderEquipment()`, `renderBackpack()`, `renderShopStock()` (`hero_remote/static/play.js:537`, `:729`, `:876` ) draw a line `sheetRow()` (`:480` ) with a pictogram `gearIcons` (`:442`).

The uncommitted edits to the fitting room are in the tree. Links with row numbers for `godot/assets/hero_avatar.gd`, `catalog_hero.gd`, `meshy_hero.gd`, `godot/view.gd`, `hero_remote/static/play.js`, `hero_remote/game_server.py` are given by HEAD `ec8dcc5`, so they will be seen by the performer after the 0 phase; for the remaining files, the working tree is the same as HEAD. The function names are named next: the numbers are shifted.

Architecture of the plan`openspec/changes/README.md` section 3 ) is mandatory and not subject to revision. The requirements of this amendment are added to the existing requirements. `character-equipment`; Requirement "Procedural catalogue of equipment" (1000 note-book 40 families) with the implementation of this change ceases to operate. Content-- [content-v1.md](references/content-v1.md) And the models. [models-v1.md](references/models-v1.md) - Icons. [icons.md](references/icons.md) , texts - [text-validation.md](references/text-validation.md).

## Goals / Non-Goals

Goals:
- thing = base × rework × origin × rank, with a stable identifier and an instance with traces; 72 content pair v1;
- Seven types of rules of origin count server, the dictionary tags cover all enemies.
- extraction and shop by origin, first finds according to the scenario, prices and strength as before;
- models from the designer on common materials, compatible with the keys of the fitting room;
- Icon card, text check, vape, and new namespaces.

Non-Goals:
- memory, attachment, memory, dominance rule, and brain choice – [gear-attachment](../gear-attachment/proposal.md); this includes only the pure function of evaluating the rule on which it can rely;
- sets of movements in combat, caste and throw of the object - [combat-presentation](../combat-presentation/proposal.md); here only projectile files and dictionary flags;
- the moment of discovery, the "Inventory of finds" and the sign at the selection - [item-journal](../item-journal/proposal.md);
- appearance of NPCs and adventurers (except for linking their starting gear to recipes), models of opponents, ammunition.

## Decisions

### 1. Content: JSON in a package, logic – code

Table v1 is in `hero_remote/gear_content.json` (copy) [content-v1.json](references/content-v1.json) unchanged); `hero_remote/equipment.py` read it when importing and build reference books. One source reads the server, text checking tool, model script and icon conveyor. The alternative is Python dictionaries, as now: Blender scripts and Node tools would have to import a server package. JSON can be read by any tool and gets into the image along with it. `COPY hero_remote/`.

### 2. The catalogue is revealed from the content

Each base × rework pair exists with any of the nine origins in five ranks: 72 × 9 × 5 = 3240 recipes. Identifier: `recipe_id(base, conversion, origin, tier)` ,line `door.guard.archive.3`. Starting things are described by the same table with outdated identifiers `rolling_pin`, `pot_lid`, `starter_outfit` , without background or rank; obsolete `fine_rolling_pin`, `ironbound_rolling_pin`, `fine_outfit`, `guard_outfit` (`inventory.py:10-23` ) are not issued or left out of nowhere. Characteristics of the recipe: `damage = power + tier − 1` for the right hand, `armor = power + tier − 1` for the second hand and clothing, `power` - at the makeover.; skill-plus `+1` at the rank ≥ 4 (now) `bonus` it finishes. `_make_item()`, `equipment.py:138`); The quality bonus goes into the same skill as in `item_bonuses()`. Weapons 7–9 by alteration (`slash` 9, `thrust` 7, `blunt` 8, `polearm` 9, `two_handed` 9, `ranged` 8, `cast` 8 ), armour 0–2 (`cloth` 0, `padded` 1, `light` 1, `heavy` 2, `guard` 1, `focus` and `trinket` 0 ) is the old curve. The alternative is to list the recipes with your hands: 3240 lines that cannot be checked with your eyes.

### 3. The copy is as it is now, plus traces.

Slots and backpacks do not change the device: the slot contains a recipe ID. `durability` and `equipment_rarity` remain; add `campaign.equipment_scars` (slot → list of up to three track identifiers) and `Stack` field `scars` (The motorcade, by default empty). All the readers. `_gear_rating()`, `_is_upgrade()`, `_equip_upgrade()`, `_equip_spare()`, `_sell_spares()`, `gear_price()` - continue to work with the ID. The alternative is a single class `Item` with the instance fields: every reader and save format would have to be rewrote for the sake of beauty, without a new feature. There is no instance identifier: traces distinguish things in the card, and the attachment to the instance will keep its key in the gear-attachment.

### 4. Compatibility with the class is determined by the alteration

`gear_allowed(item, specialization)` looks at the reworking classes.`classes` in content); No class, starting things and accessories are allowed everything. Movement sets and classes are from the plan. `gear_types`, `LIGHT_ARMOR`, `FIGHTER_ARMOR` (`progression.py:45-70` ) thereafter have no readers and are deleted. Two-handedness`occupies_both_hands()` ), firing (`_fire_ammunition()`, `campaign.py:4735` ) and the ammunition specifies the recipe: `hands` crafted `polearm` and `two_handed` basic `bow`, `crossbow`; `ammo` - at the base `bow`, `crossbow`, `sling` (`AMMUNITION_BY_SHAPE` leaves). Starting things are available to any class and after its selection - as it is now.`entry is None` into `gear_allowed()`).

### 5. Rankings

`sell_price = 3 + 2 × tier` (5...13; now `3 + 2 × level + finish index`, `equipment.py:140`), the store is three times more expensive (`shop_price()`), the price, taking into account strength and quality, is the former `gear_price()`. The starting things have the price of 2. The alternative is the price from origin: doubles the table and is not read by the player.

### 6. Durability and repair of `smith` origin

The slot capacity is the same.`MAX_DURABILITY`, `inventory.py:19`); rule-of-thing `sturdy` it's one and a half times bigger.48, 60, 60, 72). Function `max_durability(item)` readout `MAX_DURABILITY[slot]` into `_sign_effects()` (`campaign.py:1254`, `:1294`), `_repair_gear()` (`:4524`), `_learning_context()` (`:1364-1366`), `_smith()` (`:4612`, `:4645`), `snapshot()` (`:506` and `gear_price()` (`inventory.py:119`). Repair at the blacksmith now - two points for gold (`cost = ceil(missing / 2)`, `restored = cost × 2`); for `sturdy` — `cost = ceil(missing × 3 / 8)`, `restored = min(missing, cost × 8 // 3)`. The alternative is a multiplier by price: breaks the integer “two points for gold” scheme.

### 7. Random properties of the instance

Each specimen gets random properties. Origin is responsible for where it's found and what it's designed. The number of properties depends on the quality. The gray and white objects don't have any, the green, blue, violet and legendary ones have one to four, respectively. The mechanics inside the object don't repeat. The state of the specimen stores the properties selected. When you load the old preservation, the properties are selected by the quality and the identity of the item.


`hero_remote/gear_rules.py` holds a type table (`on_quest`, `in_place`, `sturdy`, `wounded_heal`, `vs_tag`, `at_night`, `when_guarding`), customizable values (`RULE_VALUES`: +1, +2, ×1,5, 25) and a single function `rule_bonus(item, context) → {damage, armor, bonus, healing}`. The rest uses it:

- **Contextual rules** (`on_quest`, `in_place`, `at_night` ) change the characteristics of the thing while the condition is in effect. `Campaign.advance()` at the beginning of the tact considers the context key (guild assignment accepted: `self.quest` or `self.side_quest` status `accepted`; coaster `coast_road`, `sea_pier`, `trade_port` or go there.; `world.night_ticks_left`); when the key is changed, `_sync_equipment_bonuses()` and the rules are included in `hero.damage`, `hero.armor`, `hero.skill_bonuses` along with the usual characteristics. The world still doesn't know about equipment.
- **Rules of the moment** (`vs_tag`, `when_guarding`, `wounded_heal` ) depend on the enemy, the action of the round and health, so they cannot be counted simultaneously. `_sync_equipment_bonuses()` near the characteristics of the `world.gear` changeless `GearModifiers(vs_tag: {tag: bonus}, guard: int, heal_low: int)`. `World.attack_damage()` add `vs_tag` by the enemy's tags to the hero's strength and takes `guard` when the hero chose to defend or flee (new titled argument) `guarding` He's serving. `_resolve_round()` near `defending`, `world.py:388`); `_healing_gain()` add `heal_low` When your health is below half. The field is not saved: the derivative is restored when loaded through `_stow_incompatible_gear()`.
- The alternative is a world-to-campaign backlash: the world becomes dependent on the campaign, and for five solo worlds, it's easy to forget to tie it up when you download it, and the data in the world is simpler and numerically verified.

The ranking of the thing for solutions (`equipment_rating()`, `inventory.py:89`) rule does not take into account: "rating in context" is the subject of gear-attachment. The card receives a list of `special_properties` with a sign of activity of each property.

### 8. Tag Dictionary - a separate module

`hero_remote/enemy_tags.py`: `ENEMY_TAGS` - for each 19 species `ENEMIES` (`world.py:29-34` ) tuple of tags, the first is the main; `TAG_NAMES` Russian names of six tags in nominative and genitive. The dictionary reads the rule `vs_tag` , card and future inventory. The alternative is to keep tags in `world.py` There are numbers of battle, and the dictionary is needed for both storytelling and things.

### 9. Mining: origin by location

`_drop_loot()` it still works, the source of the thing is changing. Namespace. `equipment-v2:{seed}:{delve_id}:{tick}:{location}`. Origin gives a place: Archive (`DUNGEON`) → `archive` , fortress`FORTRESS_ROOMS`) → `smith` - quarry`quarry`, `quarry_upper`) → `quarry` , the training field `tavern` Everything else (including the Old Cellar and Hunting Grounds) `forest`. The pair is selected from the origin pool: the slot is random, as it is now.`rng.choice(slots)`); If there is no pair of this slot in the pool, any pair of the pool; later `rng.choice` pairs and previous decline in rank (`rng.randrange(4)`). For the source `source=None` (only supplies) the generator is not called, the drawing in the group goes the same way. `rng` as it is now (`campaign.py:2927`). The alternative is a pool in the appearance of the enemy: nine origins are already tied to places, and the types of enemies are repeated between them.

### 10. First finds

There are two remaining fields in the campaign: `scripted_finds` (0…3 and `archive_find`. Ordinary drop (not the elite, not a chest, not a mimic) `scripted_finds < 3` replace `scripted.first_finds` content, in order, quality `white`; The meter grows when it drops. Guarantee on the training field remains: fight with stuffed to the third find and at the level ≤ 2 he always gives a thing (now only with a roller in his hand). `campaign.py:2903`). In the group, the find does not play out and falls to the hero. For adventurers (solo-world) the scenario is turned off.

"Spare exit": In the Archive, while `archive_find` is `False`, the first chest is `blue`, and the first drop of `blue` or higher from any source is replaced by `door.guard.archive.<rank>`; the flag is raised. So the first rare drop in the Archive is always this door, and normally it comes from the chest. In the group, the hero.

### 11. Blacksmith sells urban origins

`_smith_stock()` : namespace `smith-v2:{seed}:{trips}:{level}`; for each of the four slots (`SMITH_ACTIONS`, `campaign.py:248` ) - list of pairs of urban origin (`smith`, `guild`, `hospital`, `temple`, `tavern`, `port` ) suitable for the slot and hero class; If the list is empty, there is no offer (as now with the `if families[slot]`); otherwise `rng.choice` origin, `rng.choice` couples, former rank decline. The quality of the store stuff. `white` At night, the stock is hidden - as it is now. The alternative is only the blacksmith's things: the hospital, the temple and the guild have no territory, their things are otherwise unattainable.

### 12. Gift from above and the starting set of adventurers

The gift of `gift_gear` changes the namespace to `gift-v2:` (the same directory generator - the plan lists only two, but the stream is a third), takes the origin of all nine and puts things on the trail of `gift_ribbon`. `STARTER_FAMILIES` and `item_id()` in `solo_adventures.py:19-23`, `:49-56` replaces the table of `adventurers` content: the visual identifier → the recipe of the second rank; the hunter without a small arms is issued `hunter_fallback`.

### 13. Traces: When put

The trace is placed on the worn thing of the hero at the time of the event, if this trace is not yet and there are less than three of them. One handler. `add_scars(campaign, events)` sparkle `Campaign.advance()` on new developments (`campaign.py:1550`); two direct places - transfer of the thing in the card lot (`guild_cards.py:131`, `add()` s `scars=("card_crease",)` and a gift from above`gift_ribbon`). Event. `gear_broken` there is no trace: the thing has already died.

| Event | Slot | Conditions | Track. |
|---|---|---|---|
| `victory` | `main_hand` | The main tag of the defeated species: `beast` → `fang_mark`, `vermin` → `claw_mark`, `undead` → `bone_scratch`, `construct` → `dent`, `bureaucrat` → `ink_stain`, `mimic` → `mimic_bite`; species `forge_sentinel`, `furnace_keeper` → `forge_scorch` | tagged |
| `gear_repaired` | fixer | before the repair, the strength was less than a quarter of the capacity | `semen_patch` |
| `quest_reward` | `outfit` | — | `surrender_stamp` |
| `defeat` | `outfit` | — | `stretcher_dent` |
| `tavern_drink` | `outfit` | — | `mug_ring` |
| `prayer` | `accessory` | accessory on | `wax_drop` |
| `local_quest_reward` | office-wise | `sea_pier`, `trade_port` → `off_hand` `salt_bloom`; `quarry_office` → `main_hand` `stone_chip`; `west_post`, `forest_camp`, `east_post`, `charcoal_camp` → `outfit` `resin_smear` | office-wise |
| card-part | backpack | thing went to the winner | `card_crease` |
| higher | backpack | — | `gift_ribbon` |

The numerical bonus doesn't give you traces: it's a biography and a sticker on the model. The alternative is a bonus track: a second layer of rules on top of origins that the plan doesn't require.

### 14. Case names and assembly

The name is stored in six noun forms and the title in quotation marks (`content-v1.md` section 1). Assembling `item_name(item, case)` , the origin is added by an unchanged phrase, the trace - by the phrase after "c": `item_full_name(item, scars, case)`. The client does not need cases: in the picture are the name in the nominative, signature, origin, text of the rule and traces.; Cases are used by the narrator on the server. Templates. `narrative.py` (`:537`, `:542`, `:546`, `:609-611` ) the name is no longer framed by quotation marks - quotation marks are already in the title, otherwise "Spare exit shield" would come out. The alternative is to tilt the headline with a code: Russian declination is not about ending.

### 15. Wipe and versions

Team team. `tools/wipe_worlds.py <backup-file>` : Opens the storage as well as the server`create_app()`, `hero_remote/game_server.py:125` : PostgreSQL by `configured_dsn()` or `.bench/worlds.sqlite3` , writes a copy of the existing `SessionStore.backup()` (`session.py:638` ), compares the number of worlds in the copy with the original, then the new `SessionStore.wipe()` strips out `worlds` (settings) `game_balance` it stays) and clears the memory. The server is stopped at this time: on PostgreSQL, the second process will not receive an advisory lock.`hero_remote/postgres.py:20-36`). Versions are up: `SCHEMA_VERSION = 2`, `CATALOG_VERSION = 2` (`store.py:13`, `:15`), `RULES_VERSION` the old. The old world does not pass the reconciliation in `_restore_session()` and unload; There's no migration of things. The alternative is the HTTP route of the vape: removing all worlds over the network does not need any acceptance scenario.

### 16. Models are baked for a couple, materials are common

Script `tools/build_gear_assets.py` in Blender, it collects each base × rework pair into one glb and puts empty nodes into it. `StampAnchor`, `ScarAnchor`, `FastenerAnchor`. Materials in the file are only color, without maps; eight textures 96×96 the client substitutes the surface name from the `gear/materials/*.tres`. Stamp, rune and footprints are squares with common atlases, the client builds them in anchor nodes. Clothing - thirteen silhouettes, each baked in one skinned bag per physique and lies in the second wardrobe `wardrobe/gear_<profile><suffix>.glb`. The alternative is to assemble the item from the parts in Godot during the game: the client receives the assembly table, parts transformations and a second builder implementation.; The files weigh the same amount (the details are repeated in each item). The baking leaves the client with one loader.

### 17. Visual dictionary of the server

`visual()` recipe`describe_item(visual=True)`, `inventory.py:99` ) gives: `shape` (base) `asset` silhouette `<base>_<conversion>`), `level` (rank), `origin`, `grip` (`bow`, `upright`, `shaft`), `two_handed`, `ranged`, `guard`, `color`, `accent`, `scale`, `style` (clothing silhouette) `wear` (`neck`, `belt`, `chest`), `stamp`. The client reads the dictionary and does not output anything himself: lists of forms `SHIELDS`, `UPRIGHT_HAND_GEAR`, `TWO_HANDED_MELEE` and the procedural builders are leaving. Full fields and the grip rule. [models-v1.md](references/models-v1.md) , sections 5–6.

### 18. Card – a line of the list with an icon

"The card of a thing" remains a line. `sheetRow()` in the sections of equipment, backpack and stock blacksmith; It adds fields. Icon - painted silhouette from satin `gear-icons.webp` manifesto `gear-icons.json`; What is not in the manifesto, shows a spare pictogram of the slot. The server sends the cases and rules in the photo (`equipment_details`, `inventory`, `smith_stock` ): these are short strings, not derivative states. The alternative is a separate modal sheet of the thing: a new interface element that is not in the requirements.

### 19. Text check and issuance rule

`tools/validate_gear_texts.py`: structural verification without a model, the DeepSeek editor with one request and the report in `openspec/changes/gear-constructor/reports/`. The issue cannot be closed without a report with a fingerprint of current content and resolved edits ([text-validation.md](references/text-validation.md)).

### 20. Induction: lay down and roll

Editing the fitting room is marked by a separate committ "Add equipment fitting room" (spec equipment-fit, `godot/equipment_fit.gd`, `godot/hero_fitting.gd`, `hero_remote/equipment_fit.py`, `fitting.html` , editing avatars, `view.gd`, `game_server.py`, `play.js`, `admin.html` , tests ?; backup `.bench/notes/equipment-fit-2026-11-29/`. phase 0 they are put off during the work of the designer: `git revert --no-commit` set aside equipment fitting room until gear rework; phase 10 pass back `git revert` sliding committ and translates the dressing room catalog into bases and pairs (`equipment_fit.catalog()`, `hero_remote/equipment_fit.py:113`). The keys don't change: `gender/slot/shape[/model][/stowed]` where `shape` - base, `model` silhouette; regularity `ITEM_KEY` (`:23` ) allows only `[a-z_]` Therefore, prescription identifiers with dots do not fall into the keys. The alternative is to work on top of uncommitted edits: two changes in the same tree cannot be rolled back separately.

### 21. Tests

Existing tests are not turned off. Those that depend on the mining sequence are re-ranked after measurements in long runs; tests with catalog IDs in fixtures are translated into recipes with the same numbers. New tests are only on critical server paths: rule evaluation, seed mining, first finds, strength and repair `sturdy`, WIP. List in tasks.md.

## Risks / Trade-offs

- There are no combat encounters on the coast (`ENCOUNTERS`, `hero_remote/terrain.py:165`): the port rule in combat only applies when ambushes are on shore. The evaluation function honestly returns the bonus on the location and route plan; when the shore receives the fight, the rule will work without edits.
- The ranks of 1 and 2, 3 and 4 differ only in the shade of the fastener: eight plan materials for five different fasteners are not enough.
- Nine pools over 6–13 pairs mean that things of the same place are repetitive; before content is expanded, repetition holds back the diversity of prey.
- The starting gear is available to all classes, but the tavern ladle (`blunt`) is not: the hunter who chooses the class will remove it. This is a consequence of the plan class table.
- The class of adventurer is selected according to his inclinations (`preferred_adventurer_class()`, `hero_remote/progression.py:104`) and may not coincide with the service; equipment that does not fit into the class is not issued - as it is now (`hero_remote/solo_adventures.py:50`).
- Lots of new files: 59 hard models, 13 six-body silhouettes, 10 shells, 12 bases and props. One-team assembly and `verify_gear.gd` validation keep it reproducible.
- Icons depend on ImageGen, which is launched by Sergey: before the atlas is ready, the interface shows spare pictograms.
- `tools/migrate_worlds.py` doesn't check the copy version: importing an old copy after the vape will return to the database worlds that will not load. They are deleted by re-vaping.
- Tree with other people's uncommitted edits: the 0 phase touches only the listed fitting room files and does not commit.

## Default-accepted (controversial)

1. Ranked as 1–2 for iron, 3–4 for brass, 5 for iron and rune, the reason is that the plan has eight materials, and there are no separate steels, silvers, and runes.
2. `thrust` gives the 7 to the weapon curve to cover the entire range of the 7–9 (now 7 for dagger, sling and rod, `equipment.py:25`, `:34`, `:36`).
3. One skill in remaking: `slash` and `polearm` — `strike`, `thrust`, `blunt`, `two_handed`, `ranged` — `attack`, `cast` and `focus` — `magic`, `guard`, `light`, `heavy` — `defend`, `cloth`, `padded`, `trinket` — `healing`. The reason: the thing has one skill, like every catalog entries now.
4. The `padded` rework (liner: lining fabric, 1 armor, all classes) is added to the three dress changes mentioned in the plan class table (cloth, light, any) so that the tavern apron has 1 armor as specified and remains available to the magician and the healer.
5. The blacksmith sells six urban origins, not just blacksmiths, and the reason is that otherwise there's nowhere to get the hospital, the temple and the guild.
6. Origin of mining at the place: Old cellar → `forest`, fortress → `smith`, training field → `tavern`. The reason: these places do not have “their” institution, the nearest ones in meaning are chosen.
7. The `gift-v2:` namespace is added to the two plans named: the gift uses the same directory generator (`campaign.py:1312`).
8. The first chest of the Archives is `blue`, and in the group, the scripted items are left to the hero, not played out.
9. The field warranty is tied to the find counter; the hand slip condition is removed.
10. The trails are put on ten events (the plan calls three tracks), the reason is that dead tracks in the table are useless, and the handler is one.
11. Tags tagging enemies -- my view reading: `dungeon` and `warden` are the only undead, `boss` and `overseer` are the officials, the fortress guards are the constructs. Reason: the dictionary specifies the plan, not the distribution.
12. Tag names: `vermin` - "pests", `construct` - "constructions" (poster tone); the `in_place` rule is active both on and on the way to the shore.
13. The tracks are stored next to the strength, without an instance ID, and the reason is simpler, it distinguishes things in the card.
14. Delay editing the fitting room suggests revert an individual commit, not stash: reversible, visible in history and independent of the stash list. Reason: reversible without commit and stores the exact state.
15. `RULE_VALUES` and the threshold "below a quarter" for the patch are customizable; there are no numerical bonuses for the tracks.
16. Icons: 96×96 cell, 8×10 atlas, WebP ≤ 120 KB; pilot - 15 icons with one sheet of 5×5.
17. Text check: one DeepSeek request for the entire table; you can only reject the edit with Sergey’s confirmation of the task.
18. Versions: `SCHEMA_VERSION` 1 → 2, `CATALOG_VERSION` 1 → 2, `RULES_VERSION` unchanged.
19. Repair of the thing `smith`: `ceil(missing × 3 / 8)` gold, recovery `cost × 8 // 3` - the same scheme "two points for gold" with a quarter discount.
20. The scripted finds are off for the adventurer's solo worlds.
21. The outdated `fine_rolling_pin`, `ironbound_rolling_pin`, `fine_outfit`, `guard_outfit` are removed along with the models. The reason is that after the vape, there is nowhere to get them, readers are left only in tests with fixtures.
