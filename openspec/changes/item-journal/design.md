# The moment of discovery, inventory and choice of equipment - design

## Context
- Prey picking: `_collect_loot` in `hero_remote/campaign.py` near 5372 asks the brain to "take or leave" and immediately puts on the improvement; the `loot` event hits the tape where there is already a special coloring for rare things (`hero_remote/static/play.js` near 339).
- Hero Card: tabs `sheet-gear-tab`, `sheet-bag-tab`, `sheet-skills-tab`, `sheet-party-tab` and panels with the same names (`hero_remote/static/index.html:382-436`).
- Signs: `campaign.intervene(kind, request_id, now)` (`hero_remote/campaign.py:1215`) invokes `world.intervene` with a set of additional contextual effects (`_sign_effects`, `:1244`), interrupts the hero's politics and thereby forces him to reinterpret the intention. Price, break and trust - on the specter of divine prana; the indwelling blocks the signs.
- Round event, tape and 2D mode receive the same facts from the server.

## Goals / Non-Goals
Goals:
- The find reads as an event, not a string.
- The player has a visible list of found that is going through a sale.
- The film shows what the hero chose and why.

Non-Goals:
- awards for filling out the inventory, selling things from the inventory, exchange between players;
- any new sources of prana or changes in price and break of the mark;
- screensaver or zoom camera on finding: the surveillance camera remains.

## Decisions

### 1. What is considered a find for display
The full display is a piece of clothing that the hero wears after comparing it to his current gear, and if the character leaves his own piece, the comparison and the find don't appear in the tape or the summary, and the piece is left in the backpack and inventory according to the usual rules.

### 2. The moment of discovery is just a show.
Event client `loot` flag-headed `showcase: true` plays on top of the movement of the upper half of the body: tilt after thing and gesture “show” (clips of lifting and display from the animation library); While they are not present - existing procedural hands - the thing is visible in the raised hand 1,5 c (configurable), the card is next to the hero 5 (c) or (c) before the scaling. Sound - existing `loot.wav` and `rare_loot.wav`. The server doesn’t expect anything: the flag only tells you that the find is worth showing.

The card shows the same thing as the card of the thing from the gear-constructor: name, quality, rank, characteristics, rule, origin, traces, signature.

### 3. "Findings inventory" -- data
- The unit of inventory is a silhouette: a base × rework pair. Ranks and origins do not create new records; found origins and traces are marked inside the record.
- The recording appears when the hero first takes the piece of this silhouette in his hands: picks up the prey, buys, wins the cards, receives the reward. Left on the ground and the mining of satellites do not count.
- Stored in campaign data (`discovered: {silhouette: {first_tick, first_place, origins, scars}}`) and saved; old fieldless saves read like a blank inventory.
- The server gives `item_journal` (record list) and `item_journal_total` (how many silhouettes are in the directory) in the image; records the event `item_discovered`.

### 4. "Findings inventory" - interface
The fifth tab, "Invention," in the hero card after "Equipment," "Backpack," "Skills," and "Squad," grid icons by base domains; unfound icons by dark silhouette of the same silhouette without a caption. Hovering or tapping opens the card: name, signature, where and when found, stamps and traces collected. Icons from the change-constructor atlas; while the atlas are not in effect. This is DOM markup, so 2D shows the same work.

### 5. Choice of equipment
The hero immediately compares the permissible things by rating in the current environment. When you change or save the item after finding the server writes `gear_choice` with the chosen item and the reason. The tape and diary show the colored name, the icon and the short author's replica. The characters have normal functions. Save with the old unfinished selection immediately overestimates the things in the slot.

### 6. Counters.
The server reads: `item_discovered`, `loot_showcase` (how many finds got the flag).

## Risks / Trade-offs
- The display of the find on top of the movement may not coincide with the fact that the hero has already left: the gesture is played only by the upper half of the body.
- The tab "Inscription" before the appearance of icons looks poor: pictograms are a temporary measure, the task of accepting icons is in a gear-constructor.

## Default-accepted (controversial)
- The threshold for a full screening is “Unusual” and not “Rare”: otherwise, the screening will be rare.
- The inventory is written on a silhouette, not a recipe: otherwise the inventory will swell up to hundreds of almost identical lines.
- The abandoned mining is not considered a find.
- There's no reward for filling out the inventory.
