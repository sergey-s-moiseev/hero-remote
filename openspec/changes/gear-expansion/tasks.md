# Six slots and a wide catalogue - tasks

## 1. Slots and alterations
- [x] 1.1 `hero_remote/gear_content.json` (version 2): reworkings of `hood`, `cap`, `helm`, `cloak` with power, skill and design.md classes (solution 2).
- [x] 1.2 `hero_remote/inventory.py`: `MAX_DURABILITY` for `head` (36) and `back` (44); `REPLACEMENTS` is unchanged.
- [x] 1.3 `hero_remote/campaign.py`: `SMITH_ACTIONS` + `upgrade_head`, `upgrade_back`; starter gear unchanged; check the production - new slots are selected along with others.
- [x] 1.4 `hero_remote/equipment_fit.py`: `ITEM_KEY` allows for `head` and `back`.

## 2. Content.
- [ ] 2.1 Bring [content-v2-seed.md](references/content-v2-seed.md) to full tables: case names, all pairs; author pass immediately with icons and pools (design.md, solutions 3–4).
- [ ] 2.2 Extend the remaining slots to the targets: `main_hand` 72, `off_hand` 44, `outfit` 46, `accessory` 48, total ≥ 248 pair.
- [ ] 2.3 Run [text-validation.md](../gear-constructor/references/text-validation.md) on all new texts; report to change gear-constructor.
- [ ] 2.4 Icons: sheets D and E for the head and back; lines for the rest of the new pairs - the same author's passage.

## 3. Client
- [x] 3.1 `godot/equipment_visuals.gd`: head anchor (`head` bone, MVP hair hiding rules) and back (`spine` bone, flag - with a pole).
- [x] 3.2 `hero_remote/static/play.js`, `index.html`: six lines of gear, spare icons `helmet` and `cape` in `sheet-icons.svg`.
- [x] 3.3 Compatible with [gear-rarity-look](../gear-rarity-look/proposal.md): the quality of the view is valid for new slots; the cloak clothes are not scaled.

## 4. Sets (design.md, 7 solution)
- [x] 4.1 `hero_remote/gear_content.json`: `sets` table - five sets of six pairs from [content-v2-seed.md](references/content-v2-seed.md), 2/4/6 bonuses, class features.
- [x] 4.2 `hero_remote/gear_rules.py`: counting the items worn and its bonuses (skill, armor, class feature through existing characteristics).
- [ ] 4.3 Ranking: always rank 5 and "Legendary" from the elite, bosses and chests weighed by hero class (60/40); Fortress boss - guaranteed subject of the hero class set; auctioneer; Arena's 'legendary' prize - the subject of a hero class set; set-forge; hero-level 50 Small chances of the "Legendary" (elite) 5 %, chest 10 %, boss 15 per cent and 10 Percentage of commission reward 50+; of 10 % is the subject of the set, 90 % - the thing outside the set (design.md, the solution "Legendary at high levels").
- [x] 4.4 `gear_choice`: progress of the set in the facts of the decision; cause of `set_bonus` in the closed list of causes (addition gear-attachment).
- [ ] 4.5 Card: Set name and progress "3/6" at each item of the set; bonuses in the hint; Atlas of +5 stamps of cells with emblems of sets, in the first pass - the overall color of the finish.
- [ ] 4.6 Tests: counting items and bonuses on 2/4/6; removal of the item removes the bonus; class-weight; fortress-boss; The set in the ranking does not take the thing out of the dominance strip; the subject of the set is no weaker than any thing of the same slot outside the set (the ceiling of power); low-probability 50 + do not apply until 50 level, determined by seed and given in 10 percentage; level 60 - ceiling.

- [ ] 4.7 Icons of D-G sheets on [imagegen-gear-v2.md](references/imagegen-gear-v2.md) (38 new slots + 30 sets) and sheets of sets models for Meshy – Sergey generates; assembly of satin and models by conveyor-constructor.
- [ ] 4.8 Set escalation in the client by [gear-rarity-look](../gear-rarity-look/design.md), solution 3a: stages 1/2/4/6, class pictures, flash and a column of light when collecting a full set, accounting for "Less Motion"; budget measurement (+2 call, +0,5 ms).

- [x] 4.9 Level Ceiling: `MAX_HERO_LEVEL` 100 → 60 in `hero_remote/progression.py` and “up to 60-th” in `mvp-rules.md`; on 60-m `next_level_xp` – `None`, existing worlds older than the 60-th level are limited to boot.

## 5. Acceptance
- [x] 5.1 Tests: slots six; mining and blacksmith work with head and back; catalog ≥ 278 pairs and is revealed from content; landing keys accept new slots.
- [ ] 5.2 Long runs: Armour and revenue in ±10 bands %; six slots filling rate and full set assembly measured and recorded.
- [ ] 5.3 Live client: pan-helmet on all hairstyles (hair hidden by the rules), tablecloth-coat on six bodies, flag with a pole; six lines in the card; inventory shows new silhouettes; Set items have the name of the set and progress "3/6", with four - a bonus in the hint. Screenshots to the task.
- [ ] 5.4 `openspec validate gear-expansion --strict`, full unittest, lean-review by diff.

Exit criteria: Strict check passes; unittest passes; catalog ≥ 278 pair; 5.3 frames attached; 5.2 runs in bands.
