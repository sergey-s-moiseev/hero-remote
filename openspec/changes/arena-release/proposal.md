# Arena in this release

## Why
The player can interrupt the hero’s current occupation and send him to a separate arena after a short search for an opponent. Call rules and prizes are described in [playground](specs/arena-duel/spec.md).

## What Changes
- The arena module on the server: call eligibility check, selection of a comparable adventurer or individual sparring partner, atomic match launch, 1 fight on 1 with the usual rules of the round, the result, return, recovery after restart.
- Prize: Gold always; with a chance 0,15 - "Epic" thing, with a chance 0,02 - "Legendary", with a trace of the arena.
- The Send to Arena button is after the Inhabitation button and is available with 75 Prana stock. The block width and frame are saved.
- The hero stops at the scene of the call, and the search effect lasts four seconds, and then the hero is transported to the arena.
- Each match is played in its own copy of the arena, like a dungeon trip: there can be all kinds of simultaneous matches, without a queue and a state of "busy." The ring on the common map is the entrance and the place in the village. Two heroes whose search crossed, fight each other.
- The Flush Circle is a surface point above the guild, behind the road, closer to the mountains; six new models: a circle, a fence, flag posts, benches, a referee table, a gate, for the match, up to twelve spectators from free NPCs and residents.
- Diary and Memory: One episode per match; hero and opponent remember the outcome.

## Impact
Expanding. `arena-duel` and `divine-intervention` (button in the intervention block). Depends on [animation-library](../animation-library/proposal.md) and [combat-presentation](../combat-presentation/proposal.md) for the show of battle, from [npc-life](../npc-life/proposal.md) for the audience, from [gear-constructor](../gear-constructor/proposal.md) for a prize thing and a new trail. Touching. `hero_remote/terrain.py`, `hero_remote/campaign_map.py`, `hero_remote/world.py`, `hero_remote/campaign.py`, `hero_remote/session.py`, `hero_remote/store.py` new `hero_remote/arena.py`, `hero_remote/static/index.html`, `play.js`, `play.css`, `godot/terrain_view.gd`, `godot/view.gd` new `tools/build_arena_assets.py` and `godot/assets/arena/`.
