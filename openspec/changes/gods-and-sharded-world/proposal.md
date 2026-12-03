## Why

The Wayward needs a player identity that matters in the world, heroes who can draw on years of personal experience, and a shared world that remains lively as its population changes. The current guest identity, short learning window, and single outdoor simulation limit those goals.

## What Changes

- Introduce email OTP sign-in, unique public God names, and a three-month inactivity transition to Limbo.
- Rework hero creation around a required backstory and a scene-based appearance editor. Use the backstory to inform the hero's starting outlook. Show a character's patron alongside their class.
- Make devotion, personal trust, public reputation, and active God age visible through autonomous choices.
- Give new and returning characters current world knowledge based on actual quest activity. Preserve personal memories and plans across restarts and shard moves.
- Split local simulation into shards with one world economy and shared story state. Balance occupancy, service congestion, and encounters using staging measurements.

## Capabilities

### Modified Capabilities

- `player-session` covers authenticated ownership, public God identity, and Limbo.
- `web-platform` covers onboarding, the appearance editor, and patron names.
- `character-memory` covers long-term recall, consolidation, and a persistent chronicle.
- `agent-decisions` covers autonomous goals, selective learning, and reactions to gods.
- `world-content` covers quest-derived knowledge and spatial placement.
- `simulation-runtime` covers shard assignment, migration, and world-wide settlement.
- `gameplay-loop` covers balance measurements and economy invariants.

## Impact

This change extends [character-learning](../character-learning/proposal.md), [localization](../localization/proposal.md), and [level-cap-rebalance](../level-cap-rebalance/proposal.md). Its requirements take precedence over the MVP's guest-only ownership, personal-world assumptions, and creation fields where they overlap. Existing intervention controls, personal autonomy, and the ban on replaying server downtime still apply. Historical specifications document their original scope.
