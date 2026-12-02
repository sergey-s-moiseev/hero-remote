# The moment of finding, inventory and choice of equipment - tasks

## 1. Inventory
- [x] 1.1 `hero_remote/campaign.py`: field `discovered`, record the first time you take a silhouette thing in your hands (selection, purchase, win, reward), event `item_discovered`; reading old saves without a field.
- [x] 1.2 Include `item_journal` and `item_journal_total` in the snapshot
- [x] 1.3 `hero_remote/static/index.html`, `play.js`, `play.css`: the Inspection tab, grid, record card, dark silhouettes for the unfound.

## 2. Moment of discovery
- [x] 2.1 Server: `showcase` flag in the `loot` event according to the design.md rule (1 solution), `loot_showcase` counter.
- [x] 2.2 Client: display of the find by design.md (2 solution) - gesture of the upper half of the body, a thing in the raised hand, a card, sound; in 2D mode, a card without a gesture.
- [x] 2.3 After changing the animation-library, replace the temporary gesture with clips of the lift and display from the library (names in `clip-set.md` of that change).

## 3. Choice of equipment
- [x] 3.1 immediately put on the best allowable item or leave the wearable. When downloading the save, allow incomplete selection.
- [x] 3.2 Remove the selection window from the intervention panel. Show the solution in the tape and diary with the cause, quality color, icon and author's cue.
- [x] 3.3 Check selection, retention of the wearable, normal sign effect and download save with the old window.

## 4. Acceptance
- [ ] 4.1 On the stand: find the item "Unusual" - gesture and card; open the "Inventory" - the entry on the spot, sell the thing - the record remained; find the "Epic" and confirm the immediate selection and line of tape; attach the 3D and 2D frames.

Output Criterion: `openspec validate item-journal --strict` passes; unittest passes; stand shows all three scenarios on frames.
