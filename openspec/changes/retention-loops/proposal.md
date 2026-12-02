# Holding Loops: Digest, Holidays, Honor Board and Story Quarters

## Why
Kach to Kap now occupies a year of the life of a continuously going world.[level-cap-rebalance](../level-cap-rebalance/proposal.md) ), and the level became a background, not a hook. Sergey: the player can get bored with the same type of swing for more than two weeks; You have to keep fast loops. Four loops and story quarters are agreed (2026-11-30 I like everything, including 5 point - very cool"): digest absence, seasonal holidays of the city, the board of honor of the guild as a race with adventurers, plot quarters with an end that changes the city. The fifth element, “the hero asks for a sign,” is inscribed in the [sign-impact](../sign-impact/proposal.md).

Calendar support: game day - 10 minutes, so real day ≈ 5 of game months, game season ≈ 15 of real hours, game month ≈ 5 hours. Server works around the clock (VPS).

Status: Speck. Approved by Sergey as 2026-11-30 direction; implementation not started. Duration and numbers are customizable.

## What Changes
- **Digest of absence.** After 6 + hours without a player entry starts with 3–7 the lines "what happened while I was gone" - finds, fights, promises, changes in the city.
- **Seasonal Holidays.** Four holidays for the game year (each ≈ 15 real hours): harvest festival, foreign cargo fair, ship arrival and night map tournament. NPC classes, errand board, auction lots, replicas and scenery of the square change.
- **The guild's honor board.** Seasonal race in the office of the petty officer: points for handed over errands, victories, finds and arena among the hero and all adventurers of the world; The results of the season - diary entry and reputation.
- **Story quarters.** One stage story for a real quarter: 4–6 stages with an end that forever changes the city (a plaque, a new shop, an NPC left or returned). The first is the “Extinguished Lighthouse” from the base speck.
- **"The hero asks for a sign."** At a real fork, the hero freezes on 60–90 seconds and waits for a sign; He decides without a sign (in sign-impact).

## Impact
The new capability `retention-loops`; expand `world-content` (holidays, honor boards, neighborhoods), `player-session` (digest) and `narrative-humor` (repeats of holidays and stories). Depends on [npc-life](../npc-life/proposal.md) (NPC classes), [landmarks-rework](../landmarks-rework/proposal.md) (Plaza and Guild), [life-effects](../life-effects/proposal.md) (States of the holidays), [conversation-context](../conversation-context/proposal.md) (topics) [level-cap-rebalance](../level-cap-rebalance/proposal.md) (annual pace). Touching. `hero_remote/session.py` (`last_activity_at` , digest, `hero_remote/campaign.py` (events, board), `hero_remote/shared_world.py` (adventurer's glasses) `hero_remote/narrative.py`, `godot/town.gd`, `godot/view.gd`, `hero_remote/static/play.js`, `play.css`.
