# Designer of things (gear-constructor)

## Why

Equipment catalogue. 1000 notes40 families 5 level 5 finishing`hero_remote/equipment.py:20-61`, `FAMILIES`, `_make_item` ) is distinguished only by numbers and twenty common signatures. The client draws 38 models, the finish does not change anything, the level shifts the color to 3 % (`godot/equipment_visuals.gd:19`, `:77`, `build`, `_finish_item` The clothing of ten families differs only in the style of the tunic ()`SHAPE_STYLES`, `godot/assets/hero_avatar.gd:47` ), in the interface - a handful of common pictograms (`gearIcons`, `hero_remote/static/play.js:442`). The thing has no origin, no biography, no rule, so the hero has nothing to choose and nothing to remember. Sergei's solution: the thing = the basis × rework × origin × rank, with traces of events on the instance.

## What Changes

- Model of the thing: a recipe with a stable `base.conversion.origin.tier` ID and a copy from the recipe, strength, quality and up to three traces. The 1000 catalog of records goes away, the starting three things remain under the same identifiers and names.
- Content table v1: 64 Basis, 14 Reworkings, 9 Origins, 5 Ranks, 72 Pairs with Russian Names in Six Cases and Signatures, 17 Traces, 9 Pools of Mining.
- The server plays out the particular properties of the instance in quality and counts the effects of seven mechanisms; the vocabulary of opponent tags covers all 19 types of enemies.
- Mining by place and origin, blacksmith stock by urban origin, price by rank, first finds according to the scenario: three things tavern and "Spare exit" from the first chest of the Archive.
- Class compatibility is defined by alteration, not form; ammunition by base.
- Models: constructor of mixes of bases, general parts of alterations and nine stamps on eight common materials; clothing of eight removable parts; the same library gives the props of the NPC and ten projectiles of spells. The landing keys of the fitting room are preserved.
- One Wipe of all worlds team with backup and upgraded version of the scheme; seed namespaces - `equipment-v2:`, `smith-v2:` and `gift-v2:`.
- Card of the thing in the interface: icon from the ImageGen atlas, signature, origin, texts of lost properties, rank, traces.
- Text-checking tool for things: structural verification and DeepSeek editor with a report in the repository.

[equipment-fit](../equipment-fit/proposal.md) - suspended, rolled after the designer: the adjustments of the fitting room are postponed to new models and returned in a separate phase on them.

Status: Speck. Approved by Sergey as a 2026-11-29 direction; implementation has not started.

## Impact

Capabiliti: `character-equipment` (model of things, content, rules, mining, models), new `enemy-tags`, `web-platform` (card, icons, wiping, fitting room catalog), `narrative-humor` (Text checkers) Touching. `hero_remote/equipment.py`, `inventory.py`, `campaign.py` (`_drop_loot`, `_smith_stock`, `_apply_sign_effect`, `_sync_equipment_bonuses`, `_repair_gear`, `advance`), `world.py` (`attack_damage`, `_resolve_round`, `_healing_gain`), `progression.py`, `store.py`, `session.py`, `solo_adventures.py`, `narrative.py`, `equipment_fit.py`, `static/play.js`, `static/play.css`, `godot/equipment_visuals.gd`, `godot/assets/hero_avatar.gd`, `godot/assets/catalog_hero.gd`, `tools/` and `tests/`. Requirement "Procedural equipment catalogue" changes `hero-remote-mvp` it stops acting. Memory, attachment, and choice by the brain [gear-attachment](../gear-attachment/proposal.md); sets of movements in battle and casting spells. [combat-presentation](../combat-presentation/proposal.md); The moment of discovery and "Inventory of finds" - [item-journal](../item-journal/proposal.md).
