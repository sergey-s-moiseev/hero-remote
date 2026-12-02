# The arena in this release - design

## Context
[Speck Arena](specs/arena-duel/spec.md) immediate call with the stock of 75 pranas and interruption of the current occupation. Each match goes in its own copy on the overall map.

## Goals / Non-Goals
Goals:
- A rare, expensive and memorable way to shake up a hero
- A fair autonomous fight that is pleasant to watch.
- a place around which there is life: flags, benches, spectators;
- The button is placed in the existing block without changing the width.

Non-Goals:
- PvP by pictures of other players’ heroes, bets, rating;
- prize items below "Epic";
- Change in price and break of signs.

## Decisions

### 1. Basic speck is mandatory
The challenge and recovery of the match are described in `hero-remote-mvp/specs/arena-duel/spec.md`.

### 2. Numbers (configurable)
- The price of calling 75 prana, the rest of it is left to the hero.
- The challenge debits to 15 available trust points. The win returns to 5 points from the debited.
- Winning prize: always gold `10 + 2 × hero level`; with probability 0,15 is still the "Epic" thing; with probability 0,02 - Legendary: the subject of a set of the hero class (gear-expansion, the ceiling of power).
- Thing-prize: a recipe allowed to the class of the hero, any slot, rank in the level of the hero, as the prey, any origin; things are marked with a trace of the “arena mark” (`arena_mark`, a new trace in the content of the designer: “with the mark of the arena”, “Thing won in the arena.”). Backpack is full – the usual rule of replacement; there is no replacement – the thing turns into gold in the triple size of the sale price.
- Defeat and draw: without a prize, the trust penalty remains, things and health - as it turned out in battle.

### 3. Rival.
Free adventurer of the personal world: not hired, not on a field trip, not recovered, not in another match; level within ±3 from the hero; from the suitable chooses the seeded generator of the world. If the candidate is absent, the match gets a separate sparring partner of the hero level.

### 4. Place - on the map, above the guild, behind the road
The Bulk Circle Arena is a common `arena` surface point, not a separate scene: the center near `(66, 0)`, across the road from the guild, towards the ridge; the map should be above the guild. The point is connected by road to the nearest `(59, 3.3)` and `(71, 4.6)` nodes and is included in the router. The hero comes here by teleport on call, and after the match returns to the guild; you can walk to the point and just like that.

New models (Blender, `godot/assets/arena/` set): a sand circle with a side, a fence of low poles, four pillars with guild flags, two benches for eight seats, a judge's table with a bell, a gate to a circle. A short brief - in design.md applications (section "Brief on models").

### 4a Teleportation: Search and Transfer Effect
The server immediately stops the hero at the call site and starts a four-second search. During the search, the client shows the effect around the hero. After the search, the server transfers the hero to the arena. The client switches the camera to the platform where the fighters are facing each other. When setting "Less Motion", the effect is without flash and uses fewer sparks.

### 4b Match in its own copy
The surface is common: the heroes of all players and one lineup of adventurers walk on the same map (`SharedWorld`, `hero_remote/shared_world.py`; the requirement "Common Surface of the World"). One common ring is not enough for all: the match takes the ring on the 4 search seconds plus up to 12 rounds on `ROUND_TIMEOUT = 3` seconds, on average about 30 seconds, that is, one ring misses about 120 matches per hour.

- Each match is played in its own copy, like a dungeon trip: the same playground, the same teleport route, but a copy for the pair. The number of simultaneous matches is unlimited: the confirmed call always begins after the search.
- The ring on the map is the entrance and the place in the village: the hero leaves by teleport, in the evening there are residents, the flags are always hanging. The alien match from the common map is not visible, as you can not see other people's dungeons (`_can_see_outing`); the viewer of the owner sees his copy.
- Mating two characters remains an optional rule (`arena_pair_heroes`, default included): if there is someone else’s challenge to a hero with a level within ±3 during a four-second search, they fight each other; otherwise, the opponent is an adventurer.
- The audience in the copy are copies of residents and free NPCs, only a spectacle: common actors do not remove from their seats and do not create facts in the general world.
- AI Consumption: The match uses the same decision path as a regular fight, for both participants – there are no additional calls to the provider.

Alternatives are rejected: several physical rings (clutter the map and still finite), a queue with a record (with 500 heroes you wait longer than the fight).

### 5. Audience
When a match is scheduled, it's a copy of up to twelve copies -- free of NPC service and residents as the simple brain sees them (`npc-life` change) -- and the audience sits, and when hit, applauds or laughs in their nature. On the general map, the presiding judge's table without a match, the petty officer or mentor is on duty if they're not busy, and in the evening several residents sit on the benches.

### 6. Fight.
The normal round resolution: both have class, equipment, skills; decisions are made in the same way as in a normal fight, for both participants. The limit is 12 rounds, then a draw. Defeat stops the fight: the loser remains 1 health. Signs, satellites, pets and the habitation during the match is closed. The AI costs of the arena do not add.

### 7. Button and availability
The `#arena` button is located after "Occupy" and it sends a call immediately and shows the reason for the lock when the stock is less than 75 Prana, the status of the search or the current match.

### 8. Diary, memory, display
The arena episode links the challenge, the opponent, the key moment, the outcome, the reward and the trust; the hero and the opponent remember the outcome as an important event. The fight is shown by the presentation of the fight (sets of movements, reactions, falls); the result is the inscription of the outcome above the circle, the audience diverges, the camera returns to watching the hero in the guild. In 2D mode, the call, rounds and the outcome are lined with tape.

### 9. Contract of first pass

- On the shared map, the Bulk Circle is available on foot, the hero can send a call from any location, the fight takes place in a separate copy, the arena button comes fourth after two characters and "Occupy."
- Competitors with a difference of levels up to three and a ratio of the higher rating of equipment to the lower up to 1,50. For comparison, the empty kit receives a rating of 1. The composition of participants and their equipment are fixed at confirmation.
- When you pair the overlapping search for the backup adventurer, you release each hero four seconds after he's called, the fight begins after both arrive, the trust penalty, the call price, and the total sign break are counted in each person's confirmation, and when they return, the hero gets his usual sign break again.
- One draw of a thing for a match won. The values below 0,02 give the legendary 5 thing of the highest rank, the following 0,15 - the epic thing of the calculated rank level with the ceiling 4. The thing is permissible to the winner class. In a draw, both come back without a prize.

## Risks / Trade-offs
- New models and route adjustments: a set of six models is closed.
- Viewers – up to twelve characters in one frame: the limit is twelve and only for the duration of the match.
- The arena specimen is a new boundary of visibility, like that of dungeons: it is checked that someone else's match does not leak to the common map.

## Default-accepted (controversial)
- Chances for the item-prize: 0,15 "Epic", 0,02 "Legendary".
- Thing-prize - any slot and origin, only in the class of the hero; with a trace of the arena.
- Center of the `(66, 0)` arena; if the map is oriented differently on the screen, the dot is moved mirrored so that the arena is above the guild.
- Up to twelve spectators; the judge at the table is a petty officer or mentor.
- Two characters whose searches overlap fight each other if their levels are within ±3 (the rule can be turned off).
- The search effect lasts 4 seconds (16 ticks).
- There is no queue and state "busy": each match is in its own copy.
- The audience in the copy are copies, not common actors.
- The prize is only gold and things, without experience.
- Draw through 12 rounds; the move is closed for the duration of the match; the loser remains 1 health.

## Briefing on the model

All models are large, rounded shapes, matte play-style materials, no small details. Sizes in meters of the game scene.

| Model | What do you see? | Materials |
|---|---|---|
| `arena_sand` | circle with diameter 7 m with low side, footprints | sand (warm ochre), side - tree |
| `arena_fence` | section of the fence fence length 1,4 m, height waist; put in a circle with a gap at the gate | tree |
| `arena_banner_pole` | 3 m column with the guild flag, two colors of the cloth | wood, fabric (two colors) |
| `arena_bench` | four-bench without back | tree |
| `arena_judge_table` | judge-table | wood, brass, paper |
| `arena_gate` | gate to the circle: two doors and a crossbar with a plate | wood |

The flags are slightly wobbly (the cloth shader is already on the signage), each model is a separate glb with common surrounding materials.
