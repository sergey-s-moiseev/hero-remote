# Impulses of Induction: See the World and Feel Like a Hero

## Why
During the game, the player has four impulses — "Beware," "Hurry," "Look around," "Breathe" — and all four are useless. Sergey: "Look around" never works, the hero finds nothing and only gets offended; the other three don't like it — you need to be more interesting. God moves to see the world, beauty and generally feel like a hero; in the universe there is usually no danger, so the combat impulses are out of place.

Reasons in `hero_remote/possession.py`:

- **Pay for the attempt, not the result.** Any click immediately debits random 5–15 trust. If the impulse does not apply, it ends as "bypassing" - trust has already gone.
- **Narrow invisible windows.** "Beware" and "Hurry Up" only work if the hero is behind the scenes. 12 look around is only applicable in six places, and only in the first or last second and a half of the trip, Breathe only when the hero himself has decided to rest.
- **Tiny effects and about the fight, not about the world.** No impulse helps to see the world and does not give the hero a voice.

Status: Speck. Approved by Sergey as the direction of 2026-11-30 (Sergei's clarification: find - with a chance not to be farmed; no impulse "Come" is necessary, no control of the camera; added a pulse "Hunting" with "Fury" and the release of God). Implementation not started. Numbers are customizable.

## What Changes
- Four impulses: three about the world and the hero - "Look", "Look", "Spread", and "Hunting": the hero throws everything and breaks down to the nearest hostile mob with "Fury", and the god throws out of the body.
- “Look around” works everywhere: shows what you noticed and the thought of the hero, and finds a thing with a chance – once a game day at a point.
- "Look" tells of the nearest remarkable object in front of the hero; "Scatter" is a small pleasure in place, from a pancake on the water to a postcard in the diary.
- The price is only for the applied impulse and only for the prana; trust changes only from the outcome and never from the conversion itself.
- The expenditure of prana on indwelling is redistributed in favor of action; the total supply and replenishment of prana do not change.

## Impact
Expanding. `hero-possession`; replace the three requirements of the amendment `hero-remote-mvp` (Influence on Hero Choice, The Consideration and Price of Impulse, Hidden Treasures) Depends on [animation-library](../animation-library/proposal.md) (Inspection, petting the beast, a couple of pas, admiring), [conversation-context](../conversation-context/proposal.md) (short talk) [item-journal](../item-journal/proposal.md) (Diary card) [weather](../weather/proposal.md) (Chance of finding in bad weather). Touching. `hero_remote/possession.py`, `hero_remote/campaign.py`, `hero_remote/world.py` ("Fury" in battle), `hero_remote/narrative.py`, `hero_remote/static/index.html`, `play.js`, `play.css`, `godot/view.gd`. Related to [combat-presentation](../combat-presentation/proposal.md) The glow and status icon are taken from there.
