# Six slots and a directory in 3–4 is wider

## Why
Prior to v83, the character had four slots and a 72 pair of "base × rework."

The v83 features six slots, five class sets, 278 pairs and ten models with icons from Blender. Long runs and live acceptance remain open.

## What Changes
- Two new slots are **header** (`head`) and**spina** (`back`).
- Four new modifications: `hood`, `cap`, `helm` for the head and `cloak` for the back.
- The catalogue is extended from 72 to **278 par**, including 30 pairs for class sets.
- Around 40 new foundations: pan, pelvis, cap, bucket, tablecloth, bag, banner, chain, sickle, bumper, grip and others; the starting set does not change - new slots are empty and filled with prey.
- The blacksmith repairs and improves all six slots; the inventory of finds and the deck of icons grow along with the catalog.

## Impact
Expanding. `character-equipment` (slots, alterations, catalog size) and `web-platform` (equipment line, icons). Touching. `hero_remote/gear_content.json` (version) 2), `hero_remote/inventory.py` (`MAX_DURABILITY`, `REPLACEMENTS` it doesn't change. `hero_remote/campaign.py` (`SMITH_ACTIONS` Starting equipment unchanged, `hero_remote/equipment_fit.py` (`ITEM_KEY` - new slots, `godot/equipment_visuals.gd` (head and back anchors), `godot/assets/hero_avatar.gd` (hiding hair under the garment), `hero_remote/static/play.js` (`equipmentSlots`). Relying on [gear-constructor](../gear-constructor/proposal.md) and his vape: separate cleaning of the worlds is not necessary, the scheme of preservation does not change. Related to [item-journal](../item-journal/proposal.md) (description) and [gear-rarity-look](../gear-rarity-look/proposal.md).
