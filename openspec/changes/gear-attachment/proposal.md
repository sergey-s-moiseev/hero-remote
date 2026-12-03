# Attachment to things: memory, taste and choice by mind

## Why
Today, the hero chooses a thing with one number: `_gear_rating()` into `hero_remote/campaign.py` compares the ratings, that's all. The thing leaves no trace in memory or in character: the hero does not remember what pan he helped out, does not prefer anything and does not feel sad selling an old roller. In this case, the owner requires the reverse order: the characters are attached, prefer types of things and remember them – but do not wear their favorite pan. 3 - of the highest rank, having an epic thing. 5 - in the inventory. We need a mechanism where the feeling is visible and audible, and the decision is left to the characteristics, the class and the style.

## What Changes
- **Selection of equipment.** The character himself wears the thing with the maximum rating in the current conditions. Equality takes into account quality, strength, affection and taste.
- **The attachment of** to an instance of a thing grows from events and falls from breakdowns. It influences choice when things are of equal practical value.
- **Taste** - weights by domain, material, origin and set of movements; start from character traits and life priority, change from experience.
- **Memory**: No more than one former attachment ≥ 15 remains in the backpack instead of selling; you can not wear it over the best one.
- **Memory and replicas**: events of the thing are recorded in the mind of the character; the narrator receives the fact of the thing at the appropriate event; there are author's spare replicas.
- Same for all adventurers.

## Impact
Expands `agent-decisions` (selecting), `character-memory` (memory, taste, attachment), `character-equipment` (recipes and memory items), `narrative-humor` (replicas about things). Depends on [gear-constructor](../gear-constructor/proposal.md) (recipes and rule evaluation).
