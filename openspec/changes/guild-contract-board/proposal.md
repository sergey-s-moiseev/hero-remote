# Always a non-empty guild board

## Why
Now the scribe's rotation consists of two launch errands and Archive rooms (levels 5–25). After the 25 level, the guild has no valid contract left: the hero stops entering the reception room, the 25–30 strip is empty, and the Dvorf fortress (30–50) with the experience curve ×1,5 is almost unattainable. The mercenaries develop on their own, and their pumping is not connected with the guild. The guild should be useful at every level, and develop the hero, it always offers work.

## What Changes
- The guild board is never empty: each level of the hero is offered a 2–3 contract with a level in the ±3 window.
- The pool of contracts is divided into levels: urban and superficial affairs (1+), cellar (3+), Archive (5–25), surface Hero Level Contracts (25+), fortress (30–50), repeatable with increased complexity (50+).
- After the 25 level, the Archive tasks remain available, but become cheaper and marked as disassembled: you can go in, it is pointless to farm.
- The guild also hires adventurers: contracts for self-driving trips and joint affairs with the hero, the accumulation and level of mercenaries make sense, and the player sees the development of each on the card.

Status: draft, fixed as direction 2026-11-29. Detailed balance, sources of issue and format of contracts are discussed separately, before implementation.

## Impact
Extension of `world-content` (commissioning and rotation of the scribe) and `gameplay-loop` (adventurer occupations) is not required; new simulation mechanics are used: existing local errands, serfdom and repeatable tasks are used, and the impact on the progress curve is measured by individual runs before and after the pool change.
