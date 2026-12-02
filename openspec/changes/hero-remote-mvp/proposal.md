# The Wayward - Basic MVP

## Why
To see if it's fun to watch a self-identified character with a recognizable character and memory in a satirical 3D zero-player RPG. The player only gives the name and gender, then watches the hero and can send one of two usual characters. In the next iteration, a separate arena challenge is added to the same block: To check the cost and quality of DecisionProvider with personal habits and DeepSeek for storytelling before the world expands.

## What Changes
- The main DecisionProvider is Jev; DeepSeek Flash is a storytelling and backup solution without constant double queries.
- 13 closed the audit: the rules of simulation, memory, economy, sessions, migrations and budgets are agreed in mvp-rules.md.
- It creates a personal world with a two-story tavern, a hospital, a temple, a field, a forest, and a procedural dungeon with four bosses. Local affairs begin at the creek and in the quarry. The lake, the pass, and the barbershop are part of the surface expansion plan.
- All characters make new meaningful decisions through DecisionProvider; plans and personal habits save appeal.
- The hero chooses goals, equipment, style and class.
- Hero, mercenaries, and personalized NPCs are given character, life priority, personal memory, and relationships, and the hero separately develops trust in the deity through observation, signs, and adventure outcomes.
- For the next playtest, an autonomous duel with a local adventurer and a conscious prayer based on the hero’s personal motive are described.
- The short-term introduction into the hero with a first-person view, the effect of sleep and contextual impulse is described.
- DeepSeek captures important events and cues from the fact of the scene and the speaker's personal experience. The simulation determines the consequences.
- Godot Web shows the world, Python has simulation and AI integrations.
- Cost measurement, retention and reproducible verification scenarios are added.
- It's a cartoon style, a camera on top, and a HUD overhead with hints in the scene and an open diary, and it's a visual reception on the game footage.
- The original appearance of the hero is assembled in six interchangeable parts, ten variants of each type for each of the two profiles. The hero sometimes updates the appearance in the hairdresser's shop, the result is saved between sessions.

## Capabilities

### New Capabilities
- `simulation-runtime`: Order of tics, combat rounds and asynchronous decisions.
- `visual-direction`: Cartoon parody 3D graphics, single heroes / world / HUD, camera, combat and local references.
- `character-equipment`: Universal bodies without built-in clothing and modular parody equipment with a verified fit.
- `player-session`: Create a single hero, observe and save the session world without direct control of the characters.
- `world-content`: A connected world with city bypasses, local errands on the surface and an extensive dungeon.
- `gameplay-loop`: The self-contained cycle of development, hiking, combat, extraction, return and recovery from failure.
- `character-identity`: Individual personality, changeable experience and independent choice of specialization by each hero.
- `character-memory`: Limited memory of facts, personal conclusions, and important relationships without sending a full diary to AI.
- `agent-decisions`: Event autonomous decision-making by all characters with continuation of plans and repetition of personal experiences.
- `divine-intervention`: Two impact buttons, 15 effects and revisit actions after the sign.
- `arena-duel`: The challenge with the expenditure of prana to an autonomous duel with a local adventurer.
- `hero-possession`: A first-person view with prana consumption, a risk to trust, and the ability to influence the hero's immediate choice.
- `narrative-humor`: Contextual Russian-language replicas and comic diary based on real-life game events.
- `web-platform`: A browser-based Godot client and authoritative Python backend with server-side AI integrations and limited Asset production.
- `observability-evaluation`: Measure autonomy, behavior quality, and cost before scaling content and player numbers.

### Modified Capabilities
No: the project is new, there are no realized opportunities yet.

## The dominion

Balance, four pulses and hidden treasures are described in [ ](specs/hero-possession/spec.md) Induction Specification. Sleep receives a separate tariff, since rest in the tavern takes 30 seconds by default. The impulses are processed in the existing game cycle without additional request to AI.

## Impact
New Godot client, Python backend, storage, event contracts and DecisionProvider/DeepSeek adapters: Generating base bodies without equipment through Meshy, mandatory preparation and fitting of individual assets in Blender, animation through Mixamo, music through Suno. GPT and Kimi are development tools, not mandatory services of game runtime.

Outside of MVP, there are multiplayer, server downtime calculation, direct control, player text commands, crafting, construction, free chat with NPC and generation of game mechanics model.

Status: offer basic TK. Documentation does not mean implementation. New technical solutions are listed in design.md as recommendations or open questions.
