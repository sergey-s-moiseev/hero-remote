# God’s Word is beautiful, heard, and understood.

## Why
Sergey about the signs: the influences are ugly and practically not felt by the hero - he does not draw conclusions or at least does not write about them; it is good if after the intervention he gives a phrase; the intervention should definitely interrupt sleep and generally affect the hero's brain - you can immediately after the intervention send to Jev and DeepSeek for analysis, what the hero did this or that did not do and what led to the intervention of God.

Like now:

- **View.** A sign is a colored unlit primitive on 0,72 seconds: ring-torus, for "lightning" four boxes-piece, seven flying rods or coins (`godot/sign_visuals.gd`).
- **The hero's reaction.** The hero chooses the interpretation of the code.`_react_to_sign()`, `hero_remote/campaign.py` ) and it changes its trust with the cause code in the record. `divine_attitude` (`_remember_sign()`). There is no phrase attached to the sign.; There's no diary.
- **Sleep.** Paid rest interrupts only the effect of "lightning"`campaign.py:1238-1241`); The rest of the signs the sleeping hero misses.
- **Brain.** After the sign, the hero only restarts the current intention.`hero_policy.interrupt()`); There's no understanding of what happened.

Status: Speck. Approved by Sergey as a 2026-11-30 direction; implementation has not started.

## What Changes
- The new visual language of the characters is playful: the good sign is a column of warm light with moths and a ring on the ground, the bad sign is a small cloud with cartoon lightning, the sign effect is the second layer of its color, the hero bodily reacts: straightens up and looks up or flinches.
- After each sign, the hero says a phrase appropriate to the effect, the situation, and his character; it remains in the diary.
- Any sign wakes up the hero; the underutilized portion of the paid holiday returns.
- Brain analysis: immediately after Jev interprets the reason for the intervention, the fairness of the sign and the conclusion-rule, DeepSeek writes the hero’s phrase and entry in the diary; the conclusion remains in memory, affects the decisions of the day and is recalled in conversations.

## Impact
Expanding. `divine-intervention` (Species of the sign, reaction of the hero, awakening, analysis) and `character-memory` (sign lesson) Depends on [combat-presentation](../combat-presentation/proposal.md) (Atlas of Effects, “Less Motion”) and [animation-library](../animation-library/proposal.md) (reactions). Touching. `godot/sign_visuals.gd`, `godot/view.gd`, `hero_remote/campaign.py`, `hero_remote/world.py`, `hero_remote/decisions.py`, `hero_remote/narrative.py`, `hero_remote/journal.py`, `hero_remote/static/play.js`. Two additional references to models on the sign; signs are rare (measuring: two signs for 5,5 hours).
