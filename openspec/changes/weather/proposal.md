# Weather as shared world state

## Why
The weather today is a customer decoration: `godot/surface_atmosphere.gd` rotates a fixed cycle of eight cloudy values over ticks, rain comes from cloudy clouds. The server doesn't know about the weather, so it doesn't affect behavior or cues. Sergey wants weather and external factors to influence the dialogue and behavior of all characters.

Status: Speck. Approved by Sergey as a 2026-11-30 direction; implementation has not started.

## What Changes
- The weather is set by the server: determined from the seed world by slots of four game hours, five kinds - clear, cloudy, rain, fog, thunderstorm. In the picture - `weather`, event - `weather_changed`.
- Behavior: rain, fog and thunderstorm slow down the path on the surface, increase cravings for taverns and guilds, and reduce hunting for for forays; the brain gets weather by fact; NPCs respond by their simple brain (change `npc-life`).
- Remarks: the narrator gets the weather by the fact of the scene; there are author's replicas about the weather with a general rule of non-repeat.
- The client draws what the server said: the previous fixed cycle is removed; fog on the surface and thunderstorms are added.
- The weather and combat characteristics do not change.

## Impact
The new capability `weather`; expand `agent-decisions` (weather in the facts of decisions), `narrative-humor` (weather in lines), `visual-direction` (screening) Touching. `hero_remote/world.py`, `hero_remote/campaign.py`, `hero_remote/solo_adventures.py`, `hero_remote/session.py` new `hero_remote/weather.py`, `hero_remote/narrative.py`, `hero_remote/flavor.py`, `godot/surface_atmosphere.gd`, `godot/view.gd`, `hero_remote/static/play.js`. Related to [npc-life](../npc-life/proposal.md) NPC's weather response is realized by its simple brain.
