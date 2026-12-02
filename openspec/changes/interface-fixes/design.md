# Three interface edits - design

## Context
- Replica frame: `#scene-dialogue` in `hero_remote/static/index.html:311-323`: portrait of `#dialogue-portrait`, name `#dialogue-speaker`, under it `#dialogue-character` with the badge of class `#dialogue-class` and level `#dialogue-level`. For NPC `play.js`, near the line 1638 writes in the name of the line of the form "Name, type" as a whole.
- Goods: `details#smith-stock` in the series of HUD icons (`index.html:201-209`) with the hammer or bow icon; `renderShopStock()` (`play.js:876`) fills `#smith-items` with the lines "name × quantity · price." The player buys nothing: the purchase and repair is commanded by the hero (`_smith()` in `hero_remote/campaign.py`).
- Fog: `godot/surface_atmosphere.gd` leads the sky and rains the surface; `background_mode = BG_COLOR` (`:64`) is the dungeon; there is no fog anywhere; room light is `Lighting { SURFACE, INTERIOR, DUNGEON }` in `godot/view.gd`. Renderer Compatibility: maintains mist depth (`Environment.fog_mode = FOG_MODE_DEPTH`), volume mist and `FogVolume` is Forward+ only.

## Goals / Non-Goals
Goals:
- The same signature for NPC and adventurers
- Products where the player is already looking.
- You can't see anything outside the dungeon walls.

Non-Goals:
- new controls, purchase by the player, filters and sorting of goods;
- a high wall or reconstruction of dungeons;
- Fog on the surface (weather - change `weather`).

## Decisions

### 1. NPC's signature as an adventurer
In `#dialogue-speaker`, only the name is written for NPC. Type ("smith," "guild scribe," "port watchdog") is shown in `#dialogue-character` in a small line - in the same line where the adventurer has a class icon and level; there is no icon and level for NPC. Type comes from `NPCS` already in the speaker's line today; server shares name and type in the picture (`speaker_name`, `speaker_role`), the client does not disassemble them. For the hero and adventurer, the type does not change.

### 2. Goods next to the event tape
The trader opens a block with a portrait, a name, an occupation, a greeting and a line of things, and each line has an icon, a title, a short description and a price, and the list scrolls inside the block, and the card of the item shows its details, the offer folds when the hero leaves, and the purchase event enters the log.

### 3. The deep fog
In the dungeons (`Lighting.DUNGEON`), `Environment.fog_enabled` is activated with `fog_mode = FOG_MODE_DEPTH` and background darkness. Two profiles: the infestation is thick (visibility is about 9 m), the observation is light (about 26 m: the current room and the adjacent corridor are read, the far rooms are extinguished). The profile switches when entering and exiting the infoz affects the background (`fog_sky_affect = 1`), so the far geometry and surface dissolve in the background color. Alternative: hide from the existing visibility mechanism by hiding from the existing room by the opening and the second mechanism.

### 4. What we don't touch
The height of the walls, the arrangement of the rooms and the surveillance camera remain, the surface, the interiors of the city and the fortress are unchanged (the fortress has the same profile, it was built by the same builder).

## Risks / Trade-offs
- A thick fog in the universe can eat torches nearby: visibility is customizable, checked by the eyes in the client.
- The trade offer can be rolled up to the header to make room on the game screen.
- Until the designer is ready, the line of the thing remains the same (name and price in the hint).

## Default-accepted (controversial)
- Visibility of 9 m in the universe and 26 m from the surveillance camera are customizable.
- The greetings are author's, one per merchant; DeepSeek does not write them.
- The icon from the HUD series is removed, not hidden.
