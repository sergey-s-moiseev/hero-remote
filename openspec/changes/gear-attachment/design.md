# Attachment to things - design

## Context
- Character intelligence is `Mind` in `hero_remote/decisions.py`: five traits of `Traits` (bravery, greed, curiosity, vanity, stubbornness, 0–100), `Outlook` (lifetime priority of seven, sociability, caution), `remember(event_id, outcome, tags, important=…)` with replay protection, `observe()`, local heuristics of `prior_scores()` and `choose()`.
- Item pick: `_gear_rating()`, `_is_upgrade()`, `_equip_upgrade()`, `_equip_spare()`, `_sell_spares()` in `hero_remote/campaign.py`; backpack from `Stack`; adventurers change gear in `hero_remote/solo_adventures.py` through the same techniques.
- Character Training ([character-learning](../character-learning/design.md)): The episode recorder writes the decision (observation, scores, prior scores, context) and outcome (`follow_quest` → `settle`), Jev puts labels, signs are displayed in the diary; records with the previous version of the features are quarantined.
- The narrator receives confirmed facts; repetitions of motives are counted by the history of the impressions (`narrative-humor`).

## Goals / Non-Goals
Goals:
- The character immediately chooses the best acceptable thing.
- The character has a visible taste and memory of things that affect the lines, the choice in a draw and what he will leave in memory;

Non-Goals:
- Wear the worst thing for the sake of feelings, bonuses from attachment to characteristics, crafting and improving favorite things;
- The NPC of the citizens to the working tool;
- Trade between characters for the sake of exchanging favorites.

## Decisions

### 1. Rating in context
The rating of the item takes into account the basic characteristics for the class and the rules in force. The hero compares the class-acceptable items with the strength, the appropriate grip and the available ammunition. On an equal rating, he compares the quality, the balance of strength, attachment and taste. At full equality, he retains the wear. The `rating ≥ best − max(1, round(0.08 × best))` band is used to assess how old the spare item is.

### 2. Copy numbered
`Stack` gets `uid`, an increasing campaign number (`campaign.next_item_uid`, saved); the clothes are stored in `campaign.equipment_uid`. The attachment is stored by the number: `campaign.affection[actor_id][uid]`. The numbers of the missing items are deleted. Alternatively, the attachment to the recipe: all pans are indistinguishable, the history of the "the one" is lost.

### 3. When the hero makes a decision
The hero evaluates things when selecting and buying, and when changing availability or rating of spare gear, the selection is performed in a simulation without a network request.

### 4. Recording of decision
The `gear_choice` event stores the selected item, slot, change sign and reason.

### 5. Attachment
−10 range...+30 Events and values (configurable):

| Event | Δ |
|---|---|
| found | +1 |
| first-time | +1 |
| Rule Resulted: Bonus Rules Acted in Winning Battle | +3 |
| The thing withstood defeat (naught, hero defeated) | +1 |
| broken | −3 |
| smith-repaired | +1, another +1 with Seed patch |
| trail | +3 |
| card-winning | +2 |
| freed | +2 |
| omen: the hero left with ≤ 5% health or found the "Epic", the thing is worn | +5 and flag omens |
| day-pack | −1 |

Attachment is counted for equal rating, quality and strength. Signature thresholds in the card: 15 - "habitual", 25 - "favorite".

### 6. Taste.
vector `campaign.taste[actor_id]` edges: domains (domains)7 ), materials (8 ), origin (9 ), sets of movements (9 ) - values −1…+1 stepwise 0,01. Start - from the traits and priority: greed → port, guild; vanity → brass, fabric, blade; Curiosity → kitchen, house, spell; bravery → two-handed grip, pole, weapon; Stubbornness, forge, iron. Priority adds: debt - guild, archive; craft - forge, quarry, temple; training - hospital, forge; hospitality - tavern, kitchen; Independence - forest, port; Solidarity - hospital, tavern; Opening - forest, house, office. Every link makes a difference `0.3 × (trait − 50) / 50` or `0,2` for priority. Update: Won the fight with the worn thing +0,02 edge-to-face; defeat −0,03. Taste sets the starting attachment of the new find (`+3 × preference sum` within −2…+3).

### 7. "For a Memoir."
When selling spare gear, the character can keep one previously worn item with attachment ≥ 15 if they cannot wear it at the time and have no stronger item equipped in its slot. The backpack marks it as a keepsake. Equipping the keepsake or a stronger item in its slot clears the sale protection. A stronger equipped item also prevents the character from marking the old item as a keepsake at the next sale.

### 8. Memory.
`Mind.remember()` outcomeally `item_found`, `item_equipped`, `item_rule_helped`, `item_scarred`, `item_broke`, `item_repaired`, `item_sold`, `item_keepsake`, `item_omen`; tagging `item:<recipe>`, `base:<id>`, `origin:<id>`, `moveset:<id>` ,the place. Important (lasts longer to remember): `item_rule_helped`, `item_scarred`, `item_omen`, `item_keepsake`, `item_broke`. Reminder of the scene: meeting the same recipe, the enemy who left the trail, repairing the blacksmith, selling.

### 9. The Narrator
The fact of the scene contains the event, the short name of the subject, the origin, the traces and the age of the moment. In conversation, the usual words like "jacket", "pan" and "door" are used. The tape, the diary and the card show the full name. The short name is used to substitute `{item}` in the author's replicas.

| Event | Remark |
|---|---|
| find | "We'll check it out first." |
| find | "Not by description, but by hand." |
| rule | “I’ve finished my line in the card today.” |
| trail | "The mark is still there. So there was a case." |
| repair | "He patched the seeds. He'll still work." |
| breakdown | "It's a shame, but it's a good description." |
| memory | "You can sell. Your hand doesn't lift." |
| memory-stuff | "I had to. There's no rubber in the backpack." |
| sign | "This is a lucky thing. The match is recorded." |
| sale | "I left the inventory. No complaints." |
| draw | "Both are good. This one is more common." |
| superior | "It's different in class. It's different." |

### 10. Journal compatibility
Old decision logs and wear outcomes are read when the world loads.

### 11. Reasons in the journal
A record of new gear or keeping something on after finding it indicates why. For example, a bonus is now in effect, a thing is more class-appropriate, has better characteristics, is better preserved or more familiar with equality. The magazine shows a short line of the hero.

## Risks / Trade-offs
- Taste and attachment are new stored fields: reading old saves is empty meanings (after the vape is irrelevant).
- The narrator is choking with things: general non-repeat works, important events are rare.

## Default-accepted (controversial)
- 8 % or 1 point is configurable; it is chosen so that the item does not pass to the rank below.
- The 15 memory threshold, one thing at most.
- A sign is a flag event, not a separate rule of character.
- The taste starts from the features on the table solution 6; the coefficients 0,3 and 0,2 are customizable.
