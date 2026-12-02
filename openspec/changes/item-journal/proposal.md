# The moment of discovery, “Inventory of finds” and choice of equipment

## Why
The gear deserves its moment in the game. The finds get a short display and remain in the inventory, and the hero's decisions are visible in the tape along with the cause.

## What Changes
- **Moment of discovery.** Finding a worthy thing becomes a short scene: the hero picks up the thing and holds it up, next to the card with the name, signature, stamp of origin, rule and traces. Just showing, simulation doesn't hold up. In 2D mode, there is one card.
- **"Findings inventory."** The fifth tab of the hero card: a grid of all the silhouettes of things (basis × alteration); found - with the icon, the place and time of the first find and collected stamps; The unfound are dark silhouettes. The record stays after the sale.
- **Selection of equipment.** The hero himself chooses the best suitable thing at once. The tape and diary show the choice, the reason and the short line, with the pictogram of the thing and the color of its quality.

## Impact
Expanding. `player-session` (Installation and card, event of the moment of discovery), `character-equipment` (Inventory Storage) Depends on [gear-constructor](../gear-constructor/proposal.md) (recipe identifiers, icons, card), [gear-attachment](../gear-attachment/proposal.md) (Equipment rating in context) and [animation-library](../animation-library/proposal.md) (clip of the uplift and gesture "show"). Without finished clips and icons, the change works on current poses and pictograms.
