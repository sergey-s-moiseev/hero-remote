# Attachment to things - tasks

## 1. Rating and streak
- [ ] 1.1 `hero_remote/inventory.py`: Ranking in context (rating plus rule contribution), a function of the `acceptable(candidates)` band, `Stack.uid`.
- [ ] 1.2 `hero_remote/campaign.py`: `next_item_uid`, `equipment_uid`, issuing numbers when selecting, buying, winning and gift; saving and reading.

## 2. Point of decision
- [x] 2.1 Compare the permissible things in terms of rating, quality, strength, affection and taste. Apply the choice immediately.
- [x] 2.2 Write the selected thing and the reason in a journal.
- [ ] 2.3 Call points: after picking up, after buying, when changing the case.
- [ ] 2.4 `hero_remote/solo_adventures.py`: Same points for adventurers.

## 3. Attachment and taste
- [ ] 3.1 Attachment by instance, event table, accounting with equal properties, daytime decline in the backpack.
- [ ] 3.2 `campaign.taste`: Start from traits and priority (6 solution), update on outcomes, start attachment of the find.

## 4. "For a Memoir."
- [ ] 4.1 Logic in `_sell_spares()` and when filling the backpack (solution 7), mark `keepsake_uid`, replicas.

## 5. Memory, learning, storyteller
- [ ] 5.1 `Mind.remember()` with outcomes and tags of things (solution 8); a scene reminder.
- [ ] 5.2 Signs of the registrar context: facets of the thing, increase the version of the features (solution 10).
- [ ] 5.3 Narrator: fact of scene of the thing, spare lines (solution 9), non-repeat.

## 6. Interface.
- [ ] 6.1 Card: signatures "habitual", "favorite", "For memory"; journal: the reason for the decision.

## 7. Tests and acceptances
- [ ] 7.1 Check the rating, limit of the thing on memory, immediate selection and reasons in the journal.
- [ ] 7.2 Counters: `gear_choice` by resolution method, `keepsake_set`, `keepsake_sold`, `item_omen`.
- [ ] 7.3 On the stand: the hero changes the thing with the reason in the magazine; leaves it as a memory; sells the thing as a souvenir when filling the backpack; a replica about the thing appears and does not repeat; attach frames.
- [ ] 7.4 `openspec validate gear-attachment --strict`, full unittest, lean-review by diff.

Exit criteria: Strict check passes; unittest passes; 7.1 tests are green; stand frames attached.
