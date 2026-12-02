# Combat: sets of movements, spells and effects

## Why
Attack, "High Strike" and "Domestic Spell" all follow one curve of the hand (`godot/assets/hero_avatar.gd`, `_action_arms`) and one stroke with the body (`godot/actor_performance.gd`, `animate_round`); magic is only blue in the number of damage. The shell is an arrow. The household magician beats with a stick, the doctor ligation does not show, there are no spell effects. The animation library gives clips, the designer of things - sets of movements and household items for throwing; it remains to associate the effects with the actual gameplay.

Status: Speck. Approved by Sergey as a 2026-11-29 direction; implementation has not started.

## What Changes
- The server adds facts to the round event: a set of movements of each participant, the subject with which the spell is cast (selects and writes the server), the type of bandaging.
- Each set of movements (`slash`, `thrust`, `blunt`, `polearm`, `two_handed`, `ranged`, `cast`, `focus`, `guard`) receives its own clip, the moment of contact and the impact effect; without a weapon, the fist.
- The household spell flies with a household object: a charge at the hand, a flight with a plume, a hit. So does the magician satellite.
- "Urgent bandage" - unwinding bandage and green sparks; potion, protection, flight and distraction get their pictures.
- The library of cartoon effects: arcs, stars, rings, clouds, state icons; the atlas is code-generated; the reactions to hits, falls and rises fill the animation library.
- The last blow is played to the end: the enemy remains until contact and fall, then the hero makes a victory gesture by his character (shows, examines the prey or wipes his forehead).
- Mobs do not disappear: each group of enemies has displays of defeat, "shows off" after the hero's flight and escape at the break of battle; telegraphs of the guard, boar and facial expressions are implemented here.
- Flashes upon hit and cartoon splashes with blots; the Blood switch replaces them with dust and stars.
- Eight new sounds procedurally generated; the rule is that NPC work loops don't become cacophony.
- A little camera shaking with a "Less Motion" switch; 2D mode shows the same facts in text.

## Impact
Expanding. `combat-presentation` (new capability) and `simulation-runtime` (round facts). Depends on [animation-library](../animation-library/proposal.md) (clips, reception contact) and [gear-constructor](../gear-constructor/proposal.md) (sets of movements in the visual dictionary, ten base shells, props). Touching. `hero_remote/world.py`, `hero_remote/campaign.py` (Round and Assistance Event) `godot/actor_performance.gd`, `godot/view.gd`, `godot/assets/hero_avatar.gd`, `godot/encounter_model.gd`, `hero_remote/static/play.js`, `hero_remote/static/play.css`, `tools/build_audio_assets.py`. The pilot of mobs (guard, boar, mimic) has already been described in `hero-remote-mvp` There is only a general library of effects for it.
