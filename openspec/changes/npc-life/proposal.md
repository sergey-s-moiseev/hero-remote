# NPC: Simple Brain, Regularity and Villages

## Why
Twenty named NPCs currently cycle between work and breaks, with a provider decision every 120 ticks (`npc_jobs` and `_npc_routines()` in `hero_remote/campaign.py`). They have no evening or night routine, tavern visits, or sleep. The villagers in `godot/street_life.gd` exist only on the client and act as scenery during possession. Give each NPC a simple independent policy for daytime work, nighttime rest, and occasional tavern visits. Villagers can walk around even when they give no quests. Animals keep their functional behavior.

Status: Speck. Approved by Sergey as a 2026-11-30 direction; implementation has not started.

## What Changes
- Simple NPC brain on the server without reference to the model: schedule by game clock, needs, role, weather and presence of the visitor; the result is the `activity` field for the client.
- Schedule: day – work, break and lunch; evening – tavern for sociable, home for others; night – sleep at home; tavern service works in the evening; one of the watchmen patrols at night.
- The ISP is routinely removed: the model is left only for prominent NPC solutions.
- Ten residents without errands appear on the server with the same simple brain: day business in the village, evening tavern or house, night sleep; the client leads their models by server positions.
- The animals remain on the client: functional logic on the facts of the picture - they sleep at night, hide in the rain.
- NPCs move on foot between home, work and tavern; the customer shows the transitions.

## Impact
Expanding. `character-activity` (new values and schedule), `world-content` (inhabitants and animals), `agent-decisions` (Simple brain instead of conversions). Depends on [animation-library](../animation-library/proposal.md) (clips of sleep, walking, sitting and working loops) and [weather](../weather/proposal.md) (weather reactions). Related to [conversation-context](../conversation-context/proposal.md). Touching. `hero_remote/campaign.py`, `hero_remote/shared_world.py`, `hero_remote/store.py`, `hero_remote/session.py`, `hero_remote/actor_appearance.py` new `hero_remote/npc_brain.py`, `godot/view.gd`, `godot/street_life.gd`, `godot/town.gd`.
