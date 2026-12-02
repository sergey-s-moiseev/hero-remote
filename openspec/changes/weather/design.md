# Weather - design

## Context
Client: `CLOUD_COVER` - eight values, `WEATHER_INTERVAL = 480` tics, the slot is counted from tick, rain - `smoothstep(0.68, 0.98, clouds)` (`godot/surface_atmosphere.gd:5-6`, `:44-54`). The weather doesn't touch the server. Game day. `DAY_CYCLE_TICKS` (600 real-time seconds, `hero_remote/world.py:17` :: the game hour lasts 25 seconds. The night already affects the fight and fatigue.`_night_scale` ), praying and resting.

## Goals / Non-Goals
Goals:
- Weather is a server fact, the same for all viewers and for the narrator.
- Notable but not blocking effects on behavior and cues.

Non-Goals:
- Changes in damage, protection and chances of fighting from weather
- Seasons, snow and rainfall with flooding;
- weather in dungeons and interiors (there is always no);
- Weather forecast for the player.

## Decisions

### 1. Model
`hero_remote/weather.py`: `weather_for(seed, tick)` → `(kind, since_tick, next_tick)`. Slot — 4 game hours (100 seconds of real time). At the beginning of the slot with the probability of 60 % view is preserved, otherwise played out: clear 0,45, cloud 0,25, rain 0,18, fog 0,08, thunderstorm 0,04. Generator — `Random(f"weather:{seed}:{day}:{slot}")`. The first slot of the new world — clear or cloud — under the weather, the background is considered to be the number of the interior.

### 2. Influence on behavior (numbers customizable)
- Speed of the path on the surface: rain ×0,85, fog ×0,9, thunderstorm ×0,7.
- Facts to the brain: `weather` is included in the observation of travel, hunting, choosing occupation and return; in the tavern and guild, the weight of conversational classes increases in rain and thunderstorms, on a clear day - forays.
- The hero and adventurers in a thunderstorm prefer to stay in the safe zone if there is no assignment with a deadline; the decision is made by the brain - the server only gives the fact and the modifier.
- NPCs respond with the simple brain to changes in `npc-life`: in rain, fog and thunderstorms, those not engaged in the service go home or to the tavern; the dutymen remain.
- Fight: No change.

### 3. Remarks
The narrator gets `weather` by the fact of the scene. Author's lines (two in appearance), the rule of non-repeat is general, no more than one line about the weather at game hour per character:

| species | Remarks |
|---|---|
| clearly | "Okay. Work is possible, no excuses." "Heaven is no comment today." |
| cloudily | "The sky is like an unwritten form." "Cloud. Not in the weather record." |
| rain | "It's raining on schedule. It's going to be reported tomorrow." "Wet means it worked." |
| fog | "Fog. You can see worse, but no one can see that the hero is wet." "In the fog, each sign reads twice." |
| storm | "Thunder. Don't argue with the sky." "Thunderstorm. The event is being postponed." |

### 4. Showdown
The client removes `CLOUD_COVER` and draws from the picture `weather`: clear and cloudy - cloudy sky, rain - existing rain, fog - light fog on the surface (visibility about 60 m), thunderstorm - rain in 1,6 times denser and rare flashes (off at "Less Motion"). The transition between species - smooth in 10 seconds.

### 5. The reaction of the environment (Sergei 2026-11-30 addendum: “weather phenomena do not affect the environment in any way”)
One `w` "humidity" from 0 to 1 drives the entire environment: it grows to 1 in 20 seconds of rain or thunderstorm (the fog gives 0,2), dries to zero in 60 seconds after. It acts only on the surface.

- Wet earth and stone: the color darkens to 30%, roughness drops from 0,9 to 0,35, there is a shine. The materials of the surface package take the humidity parameter.
- Meadows: 40 points by seed on roads and squares; with `w ≥ 0,6`, reflective planes with a water shader appear in them, disappear as they dry out.
- Drop from the eaves: 20 points on the roofs, trickles of drops during rain.
- Wind: the sweep of the trees, grass, signs and flags of the arena - 0,2 in clear weather, 0,4 in cloudy, 0,6 in rain, 1,0 in thunderstorms.
- Thunderstorm: flash of scene light at 120 ms and thunder through 1–3 seconds (new `thunder` sound, procedural); with "Less Motion" thunder remains, flash no.

The alternative is wet copy textures for each material: doubles the surface packet.

## Risks / Trade-offs
- The slot in 100 seconds changes the weather several times per session: a smooth transition and rare replicas keep it from intrusive.
- Slowing down the path into a thunderstorm delays orders: the brain can wait, the order period remains the responsibility of the player through signs.
- Before changing `npc-life`, NPC reactions do not work: the task is dependent.

## Default-accepted (controversial)
- Five species and their probabilities; saving the view in the next slot with probability 60 %.
- 4 slot game hours.
- Fighting is not weather-dependent.
- Thunderstorm flashes are turned off along with "Less Movement."
