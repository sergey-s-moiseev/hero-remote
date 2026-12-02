# Six slots and a wide catalog - design

## Context
Catalogue: `hero_remote/gear_content.json` version 1 — 64 basics 14 alteration, 72 pairs32 `main_hand`, 17 `off_hand`, 13 `outfit`, 10 `accessory`). Slots: `main_hand`, `off_hand`, `outfit`, `accessory` (`inventory.py:22` `MAX_DURABILITY`, `campaign.py:432` starter kit. Landing keys allow only three slots in regular expression `ITEM_KEY` (`equipment_fit.py:24`). The accessory is worn in three points (`neck`, `belt`, `chest`). The hero card has four lines of equipment (`equipmentSlots`, `play.js:503`). The rules for hiding hair under the headdress are already in MVP-speak.`character-equipment` "The display of hairdresser's cosmetics".

## Goals / Non-Goals
Goals:
- six slots, each with its own silhouette on the character and its own role in the numbers;
- at least 250 pairs in the catalog with the same conveyor of texts and icons;
- growth of the catalog without new mechanics: the same alterations of classes, origin, rank.

Non-Goals:
- Change of the starting set and replacement slots (`REPLACEMENTS` remain for three slots);
- separate wip: cleaning of worlds is already planned gear-constructor, the scheme of saving does not change;
- New types of rules of origin and new characteristics.

## Decisions

### 1. Slots: head and back
- **`head` (head).** The most readable silhouette: a pan-helmet can be seen from any camera. The rules of hiding hair are already in the brew; bone-lock `head` via BoneAttachment.
- **`back` (back).** Cloaks and capes give the biggest change in silhouette and the best source of parodies: cloak tablecloth, guild banner, sack. Fastening to `spine` behind the torso, the flag with a pole.

Rejected: **belt** - intersects with the point of wearing the accessory `belt` and does not give a new silhouette;**shoes** - boots are already the basis of the slot of clothing;**rings** - not read from the gaming camera.

### 2. Reworking.
Continue the logic of "armor layers" of the slot of clothing:

| Remaking. | Slot | power | skill | Classes |
|---|---|---|---|---|
| `hood` | head | 0 | magic | magician, healer (hoods, caps) |
| `cap` | head | 1 | defend | specialist, hunter (helmets, trouts, bandages) |
| `helm` | head | 2 | defend | knight (helmets, pots, pelvis) |
| `cloak` | back | 0 | healing | All (coats, capes, banners, bags) |

Bonus `+1` skill at the rank ≥ 4 and price by rank - like the others. Strength: `head` 36, `back` 44.

### 3. Catalogue objectives: ≥ 250 pairs

| Slot | Now. | Purpose | Add |
|---|---|---|---|
| `main_hand` | 32 | 72 | 40 |
| `off_hand` | 17 | 44 | 27 |
| `outfit` | 13 | 46 | 33 |
| `accessory` | 10 | 48 | 38 |
| `head` | — | 22 | 22 (hood 8, cap 7, helm 7) |
| `back` | — | 16 | 16 |
| Sets (5 × 6 items) | — | 30 | 30 |
| **All-** |**72**|**278**|**206** |

New foundations (~)44 ): head - pan, pelvis, bucket, hat, helmet, treuche, handkerchief, hat, hat, cap, crown of a fake; back - tablecloth, sack, bag, banner, sheepskin, poon, sail, fake wings (a rare joke); hands - chain, sickle, bugor, grip, peste, shovel-scoop, paddle short, harmonic, balalaika; the second hand - hatch cover, pallet, badya, fan, icon-kiot?; clothing - toe loop, robe forge, skirt-fart, sleeveless, vest with badges; accessories - a seal ring, an earring, a handkerchief, a rabbit's foot, a whistle, a mirror, a purse, a ribbon, a tooth of the beast, a button. The final list of bases and pairs is fixed in `content-v2.json`; name and signatures - according to the rules of the section 4.

### 4. Conveyor of content without token growth during implementation
- One author's pass prepares three artifacts: strings `content-v2.json` (name in cases, signature), lines of icons in `icons-prompts` (the same sheet cap) and binding to pools of origin. Text check with the existing tool [text-validation.md](../gear-constructor/references/text-validation.md).
- The new slots are backed up in [content-v2-seed.md](references/content-v2-seed.md): all 38 head and back pairs with names and signatures ready to be transferred to JSON, and lists of expansion ideas for other slots.
- Rules of the name: noun of the subject + signature in quotation marks; humor from everyday life and institutions, without repetitions of motives; for the head, the game “what can be seen from afar” is welcome (a pot with a lid on the top), for the back – “what I wrapped up in” (a tablecloth with a fringe).

### 5. Integration
- `MAX_DURABILITY`: `head: 36`, `back: 44`. `REPLACEMENTS` (emergency replacement) does not expand: there are no new slots at the start.
- The mining already selects among all slots (`tuple(self.equipment)`) - empty head and back will begin to fill immediately; the blacksmith receives two update actions (`SMITH_ACTIONS`: `upgrade_head`, `upgrade_back`).
- `ITEM_KEY`: `head` and `back` are added to the slots list; the clothing wardrobe is unchanged. Anchors: head - bone `head` (cleaning hides hair according to the rules of MVP-specks, the banner on the back - pole to `spine`).
- Hero Card: six lines; spare icons - `helmet` and `cape` in `sheet-icons.svg`.
- The inventory of finds and the "Inscription" grow automatically; the deck of icons - sheets D and E according to 25 (see seed).

### 6. Balance
Full armour grows to maximum 2 (head) and 1 (cloak of rank) 1 ) - Armor layer becomes six instead of four, the average armor of the character to the average level increases by about a third. No compensation: the bands are the same as in life-effects (income and experience) ±10 %), long runs are mandatory; The first to be left behind is power alterations (helm). 2 → 1 at inflection).

### 7. High-level class sets (Sergei 2026-11-30 solution)
Five sets, one per class, six items each (one per slot): a full set covers all uniforms. The set is a collection of pairs in content (`sets`: id, name, class, six pairs, bonuses by number of people worn), not a new catalog mechanics.

**Bonuses by number of items** (counts the server by pairs worn from the id set; numbers are configurable):

| Objects | Bonus |
|---|---|
| 2 | +1 to Set Skill |
| 4 | +1 to Set Skill and +1 Armor |
| 6 | class-specificity |

Class characteristics (only existing characteristics):

| Class class | Seth. | Feature behind 6 |
|---|---|---|
| knight | "Outfit in uniform" | Incoming damage to −1 always |
| magician | "Laboratory regulations" | +2 magic |
| physician | "Sanitary minimum" | 2 regeneration % per minute |
| specialist | "Working invisibility" | Escape of +15 p. p. |
| hunter | "Field form" | +10, damage to +2 animals |

**Extradition.** Set items are always rank 5 and always quality "Legendary" (rolls of rank and quality are not played); fall from the elite, bosses and chests; selection weighted by hero class (60 % of his class, 40 % of any. The boss of the fortress is guaranteed to give the subject of the hero class set. At auction, a rare merchant lot may be the subject of a set (link to landmarks-rework). 0,02 ) is the subject of a hero class set. The blacksmith's shop doesn't get sets.

**"Legendary" at high levels (solution of Sergey 2026-11-30).** From the level of the hero 50 "Legendary" things get out of sets - a small chance, loot and reward:

- **Mining:** at hero level ≥ 50 elite, bosses and chests with a small chance give the "legendary" thing of rank 5 - elite 5 %, chest 10 %, boss 15 % (configurable). V. 10 % of cases is the subject of the set (rule) 60/40 hero class, in 90 % - thing outside the set: a random pair of acceptable slot class, rank 5 "Legendary." Set is very difficult and long: even the boss on the 50 + gives a net thing on average once per ~13 the legendary drops, guaranteed paths - only the boss of the fortress and the "Legendary" arena prize.
- **Orders** level orders 50+ (repeated with increased difficulty from the change of guild-contract-board) with a chance 10% add to the award "Legendary" thing - network or not, according to the same rules.
- The draw is determined by the combat generator of the world; up to the 50 level these sources do not work, the previous table of rarities does not change.

**The level ceiling. 60 (Sergei's decision) 2026-11-30).** The maximum level of characters. 60 (`hero_remote/progression.py:19`, `MAX_HERO_LEVEL` 100 → 60; The line "The hero develops to the 100 -level" in" `mvp-rules.md` before 60 -go. The stripe 50 + becomes final: 50–60 An era of legendary things and repeated assignments of increased complexity; on 60 - I'm not getting any experience, threshold. `next_level_xp` return `None` Heroes continue to live and work.

**The Power Ceiling (Sergei's Decision) 2026-11-30 “Cooler than a set thing, there is no thing in the game.”** The subject of the set is the strongest thing of its slot in the game. A thing outside the set can be equal to it by base numbers (same rank) 5 "Legendary" quality, but not to surpass it.; She doesn't have set bonuses. Class Characteristics for 6 objects - the strongest effect of equipment in the game. Adjusting the balance when going beyond the run strips touches the bonuses of the set last, after the power of the usual alterations.

**The view of the set is “maximum beautiful” with increasing effects** (Sergei's decision) 2026-11-30 ): the objects of the set are ornamented, with the common finishing color and emblem; effects are enhanced by the number of items worn - table in [gear-rarity-look](../gear-rarity-look/design.md) , the "Escalation of the Set" decision. Tasks for icons and sets models - in [imagegen-gear-v2.md](references/imagegen-gear-v2.md).

**Mind and set.** The set bonus is included in the ranking of things in context: finishing a set is a legitimate reason for choosing, the brain sees the progress of the set in the facts of the decision.`gear_choice` and the cause `set_bonus` it is shown in the journal (addition to the closed list of reasons in gear-attachment).

**View.** All items in the set carry the overall finish color and the set emblem in the `StampAnchor` node (reuses the stamp mechanism, the atlas is replenished with five cells). In the first pass without assets, only the overall finish color.

Set compositions with names and signatures - section 7 [content-v2-seed.md](references/content-v2-seed.md); the forms of the sets bases reuse existing (sword, shield, robe, cap, cloak, sign), new models are not required.

## Risks / Trade-offs
- Six slots slow down the full set: mining picks the slot randomly, empty slots more - the first hats will come later. Acceptable: this is the desire for "more gear in the world."
- Headgear conflicts with hairstyles: the rules of concealment are already in the brink, checked on all hairstyles in a live client.
- 250+ pair is a large author pass: it is done once, before implementation, together with icons.

## Default-accepted (controversial)
- Slots are head and back; the alternative belt is rejected.
- Four reworks with power 0/0/1/2; `cloak` one for the entire slot (precedent - `trinket`).
- The goal of 248 pairs with distribution from the table; "3–4 times" = 216–288, the goal in the middle.
- The strength of the 36 and 44; the blacksmith upgrades all six slots.
- The balance is compensated only by running and editing power, without new mechanics.
