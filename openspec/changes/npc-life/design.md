# The Life of NPC - Design

## Context
`NPCS` into `hero_remote/campaign.py` it lists twenty names: name, place of work, house. `npc_jobs[actor]` keeper `work` or `take_break`; `_npc_routines()` every `NPC_SHIFT_TICKS = 120` builds a “routine/manage_duties” surveillance and asks the provider.`_routine_observation`, `campaign.py` near 1948–1970). NPC Place: Work or Home (Place of NPC)`_npc_location(actor, shop, home)`); The client places them in positions inside the buildings.`NPC_INTERIOR_POSTS`, `godot/town.gd`). Residents with baskets and herbs, a cat, a dog and a chicken. `godot/street_life.gd` : routes and habits on the client, on loops `STREET_LOOPS` (`hero_remote/terrain.py:89`). Game hour. 25 real-time seconds.

## Goals / Non-Goals
Goals:
- Each NPC has a clear schedule without cost of modeling.
- The village is alive day and night and night.
- What the player sees in the universe is the same as what the server knows.

Non-Goals:
- assignments from residents, trade with them, their names and biographies;
- animal brains;
- Removal of memory and model from NPCs: These remain for notable solutions.

## Decisions

### 1. Simple brains: rules without models
`hero_remote/npc_brain.py`: `decide(npc, context) → activity`. Entrances: game hour, role, sociability (`Outlook.sociability` Every NPC already has its own needs, the weather, the presence of the visitor in the workplace, and its own needs (fatigue and sociability rise and fall with the time of day). The way out is one of `work`, `break`, `meal`, `walk`, `tavern`, `home`, `sleep`, `patrol`. Function deterministic: the evening choice plays out `Random(f"npc-brain:{seed}:{actor}:{day}")`. The alternative is to leave the provider: about 6 The percentage of Jev calls went to routine, and the schedule model is not needed.

### 2. Schedule
| Time. | Main roles | Tavern Service (Agata, Mira, Timon) | Watch (Ulyana, Efim, Valya) |
|---|---|---|---|
| 7–8 | lunch at home, way to work | job | shift |
| 8–18 | work; one break of 20 minutes of play if no visitor | job | job |
| 18–23 | tavern for sociable (sociable ≥ 50) three evenings out of seven, otherwise house | job | One of the three patrols takes turns, the others are free as main patrols. |
| 23–7 | sleep | sleep | Night patrol for one, sleep for the rest |

During the day, in the rain, fog and thunderstorm, the break takes place at home, not on the street. The doctor Domna and the caretaker of Luke Temple are on duty: at night at home, but at the event of the hospital or prayers are counted on the spot.

### 3. Needs
Fatigue grows on 1 during the game hour, falls to zero in sleep; when 90 is tired, NPC goes to sleep off schedule; sociality grows alone and falls in the tavern; high sociability increases the chance of a tavern, low at home. Values are stored in preservation.

### 4. Walking
Between home, work, tavern and post, the NPC walks: `activity = walk` with `from`, `to` and progress; the path is a straight distance between the points, the speed is the same as the hero. The client drives the model through the street loops. While the NPC is on the way, he is not "in the workplace": `_npc_at_office()` returns the lie.

### 5. Residents
`VILLAGERS` - ten residents without assignments: `villager_1…10` appearance `street_looks(seed)` role `villager`. During the day - business in the village (well, market, pier, yard): alternate `walk` and `break` point-by-point; In the evening, half in the tavern, the rest of the houses.; Sleep at night. In the picture. `extras` (appearance, `activity` , the place, the transition. The client stops leading residents along its routes and shows the server positions. Replicas of residents - author's, up to sixteen lines, one at a time when the hero passes nearby (2 (m) not more than once per hour of play per inhabitant; Hero decisions are not triggered.

### 6. Animals
The cat, the dog and the chicken remain the client's functional logic, and the responses to the facts of the image are added: they sleep at fixed points at night (porch, booth, chicken coop), they hide in rain and thunderstorms, they walk in the day like now, the hunter's pets - unchanged.

### 7. Where you can see it.
The `activity` field for NPC and residents expands the `animation-library` change list; the client shows sleep, walking, sitting in a tavern and work loops. At night, the tavern is occupied with free seats at tables with the hero and adventurers; when there are shortages of seats, the resident stands at the counter.

### 8. The model is only for the noticeable
Named NPCs retain the mind, memory and call to the provider at existing points: conversations about errands, reaction to the visitor, mark score. `_npc_routines()` is removed.

## Risks / Trade-offs
- The NPC is not on the way: an errand that cannot be handed over because the clerk is going home is a behavior, not a mistake; the 18–23 window of the evening has already made that possible.
- More characters in the picture: thirty records in several fields.
- Residents without names can look faceless: they are read by appearance, occupation and lines.

## Default-accepted (controversial)
- Ten residents; evening in the tavern three out of seven for sociables.
- 50 social threshold; 90 fatigue for off-scheduled sleep.
- Night patrol one watchman in turn.
- Domna and Luka are on duty, not round-the-clock.
- The replicas of the residents are author's, without DeepSeek.
