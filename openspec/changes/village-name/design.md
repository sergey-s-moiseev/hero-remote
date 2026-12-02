# The village's name is design

## Context
The settlement is the hero’s starting point: the square, the Crooked Nail Tavern, the town hall, the temple, the hospital, the market, the forge and the houses (`hero_remote/campaign_map.py`, `Place(...)` with the `town` zone).

- `hero_remote/static/index.html:75` is the "Enter the City" button.
- `hero_remote/narrative.py:588` - "The Hero Returns to Town"
- `hero_remote/campaign_map.py:40` is the “Fork Outside the City” point.
- `hero_remote/local_quests.py:82, 88, 92, 219, 268, 271, 316` – orders with “near the city”, “city register”, “from the city”, “urban intersections”, “in the city”, “to the city”.

## Goals / Non-Goals
Goals:
- The settlement has the name “Orakulovo” and the type “village”, and the player sees them in the first screens and in the diary.
- the name forms are stored in one place, the code does not declinate;
- The new texts do not call the settlement a city.

Non-Goals:
- renaming of institutions ("City Hall", "City Hospital") and changing their roles;
- Rename code identifiers, music files and Assets;
- The story of the name in the game: who is the Oracle, not told.
- A new interface element for the name.

## Decisions

### 1. Name, Type and Forms - in `hero_remote/settlement.py`
The module is independent of the rest of the game so that it can be imported and diary tests:

| Field. | Meaning |
|---|---|
| `NAME` | Orakulovo |
| `KIND` | village |
| `GENITIVE` | Orakulovo |
| `DATIVE` | oracular |
| `ACCUSATIVE` | Orakulovo |
| `INSTRUMENTAL` | oracular |
| `PREPOSITIONAL` | about Orakulovo (together with the preposition: "about" and not "o") |
| `RESIDENTS` | oracle |

The alternative of swaying a name with a code is rejected: for the sake of a word, it is superfluous logic and a source of error.

### 2. Which lines change
Only those that use the word "city" to refer to the settlement itself.

| File and string | It was. | Stanet |
|---|---|---|
| `index.html:75` | Enter the city | Enter Orakulovo |
| `narrative.py:588` | The hero returned to town. | The hero returned to Orakulovo. |
| `campaign_map.py:40` | Outside town fork | Fork beyond Orakulov |
| `local_quests.py:82` | Now the city has one measure of weight. | Orakulovo now has one measure of weight. |
| `local_quests.py:88` | Check the traffic with the city register. | ...contrast the crossing with the Orakulovo register. |
| `local_quests.py:92` | Remove the extract from the city register at the Market Court | Remove the extract from the Orakulovo statement at the Market Court |
| `local_quests.py:219` | ...who comes from the city. | Who comes from Orakulovo? |
| `local_quests.py:268` | ... at two city crossroads | ... at two intersections of Orakulovo |
| `local_quests.py:271` | ...who's in town for the first time. | Which is the first time in Orakulovo. |
| `local_quests.py:316` | ...to the road to the city. | ...to the road to Orakulovo. |

The unsubstituted portion of each row is saved. In data tables (`local_quests.py`, `campaign_map.py`), the name is written literally: it is final, and formatting thirty tuples for a single word does not pay off. The dynamic diary string (`narrative.py`) is collected from `settlement.ACCUSATIVE`.

### 3. What remains "urban"
"Guardian Hall," "City Hall Board," "City Hospital," "Guardian's report," the line "City Hall starts with a record" (`hero_remote/flavor.py:63`) and the signature of the source "Guardiant Hall" (`hero_remote/static/play.js:620`) -- the names of institutions. Rural Town Hall and "city" hospital in the village are funnier than renaming and do not break anything in errands and tests. If Sergei wants "Rural City Council" -- this is a separate change: the name "Guardon" is included in dozens of errands.

### 4. Identifiers and files are not touched.
`town` zone, `return_to_town` methods, `_town`, `_needs_town_treatment`, `TOWN_BUILDINGS` tables, `TOWN_VISITS`, `TOWN_PROPS`, `Town` class in `godot/town.gd`, track `music/town.mp3`, zone key in `play.js`. Their player does not see; renaming is noise in diff and the risk for a parallel session that rules the same files.

### 5. Narrator and future texts
The name only comes to DeepSeek as a fact of the scene along with the type ("village of Orakulovo"). The origin of the name is not given, so the narrator and the authors of the assignments do not make it up. In the new texts, the settlement is called by name; "the city" is reserved for the future city.

## Risks / Trade-offs
- Tests can compare replaced lines literally, and the performer searches for old lines in `tests/` and updates expectations; no test is turned off.
- Frequent repetition of the name by the narrator becomes boring: the general rule of non-repeat motives applies, a separate limit is not introduced.
- The derivative adjective (“Oraculo’s”) is not used in texts: if necessary, the author of the text adds the form, not the code.

## Default-accepted (controversial)
- The creator button is “Enter Orakulovo”, without the word “village”: on the button shortness is more important.
- The institutions remain “urban” (3).
- The name is not shown in the HUD as a separate line: there is no finished element for this, and a new element for the sake of one inscription is superfluous.
- The name of the inhabitants “Oraculists” is added in reserve; in v1 it is not found in the texts.
