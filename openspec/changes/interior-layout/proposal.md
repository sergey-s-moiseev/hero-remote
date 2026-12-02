# Spacious interiors and rooms

## Why
The premises in the village are cramped and one-room: tavern 7,3 × 5,2 with four seats, at home near the 3,8 × 3,4 town Hall. 5,0 × 3,75 m`TOWN_BUILDINGS`, `hero_remote/terrain.py:43`); inside only external walls - partitions and rooms there, at the top of the tavern there is one room. With evenings in the tavern, ten residents and spectators changing `npc-life` twenty-somethings in the room, and they are in the midst of the; Sergey: the premises need to be enlarged, walls and rooms at the top of the tavern and in general rooms in the houses, now they seem to smear NPCs and characters.

Status: Speck. Approved by Sergey as 2026-11-30; no implementation started. Dimensions are customizable.

## What Changes
- New dimensions of buildings and the plan of the village: buildings diverge by at least four meters, streets and roads are intertwined.
- Each interior has rooms with partitions, doorways and stairs: in the tavern there is a hall for thirty seats, a kitchen and a hall below, a corridor and three rooms upstairs; in the houses there is a common room and a bedroom; in the hospital there is a room and a dressing room; in the town hall, temple and forge - two rooms.
- Capacity of each room and personal space: the characters occupy marked points, stand no closer than a meter to each other, NPCs do not circumvent the hero.
- Navigation inside: characters walk through doorways rather than walls; in the first person, the camera collides with walls.
- Three tasks for ImageGen on the types of new interiors.

## Impact
Expanding. `visual-direction`, `world-content` (village plan, capacity) and `character-activity` (where one stands and sits). Depends on [npc-life](../npc-life/proposal.md) (Evening audience), [surfaces-and-biomes](../surfaces-and-biomes/proposal.md) (wall and floor materials), [animation-library](../animation-library/proposal.md) (sitting, sleeping, walking) Touching. `hero_remote/terrain.py` (`TOWN_BUILDINGS`, `STREET_LOOPS`, `ROADS`), `hero_remote/campaign_map.py` (seat coordinates), `godot/town.gd`, `godot/view.gd`, `godot/street_life.gd`. Correcting the coordinates of the places will shift the tests depending on the plan: they are re-exposed after measurements.
