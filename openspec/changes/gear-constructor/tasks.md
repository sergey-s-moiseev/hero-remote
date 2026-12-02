# The constructor of things -- tasks

The phases go in order. Links to the strings go to design.md; function names are required, numbers move.

## 0. Tree.
- [ ] 0.1 Find the "Add Equipment Fitting Room" and postpone it for the duration of work: `git revert --no-commit` set aside equipment fitting room until gear rework; return to his phase 10 (design.md, decision) 20).

## 1. Content and handbooks
- [ ] 1.1 Copy `references/content-v1.json` to `hero_remote/gear_content.json` unchanged.
- [ ] 1.2 `hero_remote/equipment.py`: reading JSON when importing, reference books, `recipe_id(base, conversion, origin, tier)`, disclosure of the catalog 72 × 9 × 5 (solution 2); start things with outdated identifiers.
- [ ] 1.3 `hero_remote/inventory.py`: `gear_allowed()` in the alteration classes, `occupies_both_hands()` and prescription ammunition (solution) 4), `sell_price` by rank (decision) 5), `Stack.scars` and `campaign.equipment_scars` (decision) 3). Remove readers `gear_types`, `LIGHT_ARMOR`, `FIGHTER_ARMOR`, `AMMUNITION_BY_SHAPE`, `item_id()`.
- [ ] 1.4 Names: `item_name(item, case)`, `item_full_name(item, scars, case)`; remove the quotation marks from the `narrative.py` templates (14 solution).

## 2. Rules and tags
- [ ] 2.1 `hero_remote/enemy_tags.py`: `ENEMY_TAGS` for all 19 species, `TAG_NAMES` (solution 8).
- [ ] 2.2 `hero_remote/gear_rules.py`: table of seven types, `RULE_VALUES`, `rule_bonus(item, context)` (solution 7).
- [ ] 2.3 `Campaign.advance()`: Context Key and Re-Sync when it is changed; `_sync_equipment_bonuses()` puts `world.gear` (`GearModifiers`); `World.attack_damage(..., guarding=)` and `_healing_gain()` read it (7 solution).
- [ ] 2.4 `max_durability(item)` and repair `sturdy` in all readers of `MAX_DURABILITY` (solution 6).

## 3. Mining, shop, finds
- [ ] 3.1 `_drop_loot()`: `equipment-v2:` namespace, origin by place, selection of pairs from pool (9 solution).
- [ ] 3.2 First finds: `scripted_finds` and `archive_find` fields, scenario by solution 10; warranty on the training field by counter.
- [ ] 3.3 `_smith_stock()`: `smith-v2:`, urban origin (11 solution).
- [ ] 3.4 Gift from above: `gift-v2:`, trail `gift_ribbon`; starter set of adventurers on the table `adventurers` (solution 12).
- [ ] 3.5 Traces: `add_scars(campaign, events)` from `Campaign.advance()`, transfer in the card lot, event table (solution 13).

## 4. Wipe and versions
- [ ] 4.1 `tools/wipe_worlds.py`: backup of `SessionStore.backup()`, world number reconciliation, `SessionStore.wipe()` (15 solution).
- [ ] 4.2 `SCHEMA_VERSION = 2`, `CATALOG_VERSION = 2` in `hero_remote/store.py`; the old world does not load.
- [ ] 4.3 Wipe on the stand according to the instructions from the tasks: stop the server, command, start. Backup save out of the repository.

## 5. Tests
- [ ] 5.1 Translate fixtures with catalog identifiers to recipes with the same numbers; obsolete `fine_*`, `ironbound_*`, `guard_outfit` to be removed.
- [ ] 5.2 New tests for critical paths: evaluation of seven rules, mining by seed and place, first finds, strength and repair of `sturdy`, vape, class compatibility.
- [ ] 5.3 Run long multi-work runs (at least 8 seeds, ≥ 6 hours of game time) before and after; outstrip expectations of sequence-dependent tests (`tests/test_fortress.py` and found by run). No test to disable; change expectations to show Sergey.

## 6. Models.
- [ ] 6.1 `tools/build_gear_assets.py`: 59 rigid pair models, 13 silhouettes of six-body clothing (`wardrobe/gear_<profile><suffix>.glb`), 10 shells, props for [Zmodels-v1.md](references/models-v1.md); anchors `StampAnchor`, `ScarAnchor`, `FastenerAnchor`; eight textures of `gear/materials/*.tres`.
- [ ] 6.2 `tools/verify_gear.gd`: Each directory pair has a model, materials are common, the folder size of `godot/assets/gear/` is not larger than 7,4 MB.
- [ ] 6.3 Old `godot/assets/gear/*.glb` Meshy and models of obsolete things to remove.

## 7. Client
- [ ] 7.1 `godot/equipment_visuals.gd`: download by `visual.asset`, form lists and procedural builders remove; stamp, rune and traces in anchors (solutions 16–17).
- [ ] 7.2 `HeroAvatar` and `CatalogHero`: visual dictionary of the server, grips `bow`, `upright`, `shaft`, clothes from the second wardrobe.
- [ ] 7.3 Item Card: Origin fields, `special_properties` list, footprints and signatures in `sheetRow()`; Atlas icons with spare pictogram ([icons.md](references/icons.md)).
- [ ] 7.4 `play.js` and `play.css`: `gearIcons` pictograms are replaced with atlas; 2D mode shows the same fields.

## 8. Icons
- [ ] 8.1 render reference models for pilot 15 silhouettes and prepare the task list ImageGen ([icons.md](references/icons.md), section "Pilot").
- [ ] 8.2 Sergey: generate icons; performer collects the `gear-icons.webp` atlas and the `gear-icons.json` manifesto, checks by acceptance criteria.
- [ ] 8.3 When adding icons, specify their actual sources according to [to replenish the registry](../../../LICENCES.md#updating-the-register).

## 9. Texts
- [ ] 9.1 `tools/validate_gear_texts.py`: Structural Verification, DeepSeek Editor, report in `openspec/changes/gear-constructor/reports/` ([text-validation.md](references/text-validation.md)).
- [ ] 9.2 Run to `gear_content.json`; edit to JSON and regenerate `content-v1.md`; Rejected edits - only with Sergey's confirmation.

## 10. Approximate
- [ ] 10.1 Return the "Add equipment fitting room" commit via `git revert` rollback commit of 0 phase; transfer the fitting room directory to bases and pairs (`equipment_fit.catalog()`); keys do not change (solution 20).
- [ ] 10.2 Check the landing in the fitting room and in the game by the list of poses; save the basic entries in `hero_remote/equipment_fit.json`.

## 11. Documentation and acceptance
- [ ] 11.1 Update the requirement for “Procedural Equipment Catalogue” in `openspec/changes/hero-remote-mvp/specs/character-equipment/spec.md` (re-read before editing).
- [ ] 11.2 On the post-wipe stand: the first three finds from the script, "Spare exit" from the first chest of the Archive, cards with origin and traces, a blacksmith with six origins, things on the heroes of both sexes and three physiques; attach footage.
- [ ] 11.3 `openspec validate gear-constructor --strict`, full unittest, lean-review by diff.

Exit criteria: strict check passes; unittest passes; Wipe made with backup; folder models no heavier than 7,4 MB; report on texts with a content print is attached; frames of the stand are attached.
