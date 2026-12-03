# The name of the village is Orakulovo

## Why
The launch settlement doesn't have a name. In the texts for the player it is called “the city”: a button on the page of the creation of the hero, a line of a diary about the return, the name of the fork and several errands. The village is planned, and the city will appear later. The player has nothing to tie the hero to, and the authors of the errands and the narrator have nothing to substitute for the replica. Sergey chose the name 2026-11-29: **Orakulovo**.

Status: Speck. Approved by Sergey as a 2026-11-29 direction; implementation has not started.

## What Changes
- The name and type of settlement are stored in one place: `hero_remote/settlement.py` - Orakulovo, the village, the forms of cases and the name of the inhabitants.
- The lines for the player, where the settlement is named the city, are replaced by the list in [design.md](design.md): the hero creation page, diary, one map point, six errands.
- The names of the institutions remain the same: City Hall, City Hospital, Town Hall Board, Rural Town Hall and the village hospital are part of the tone of peace.
- Code identifiers do not change: zone `town`, `return_to_town`, `_town`, `TOWN_BUILDINGS`, class `Town`, file `music/town.mp3`. the player does not see them. - The narrator receives the name as fact and does not invent its origin.

## Impact
Expands `world-content` (settlement name and texts). Includes `hero_remote/static/index.html`, `hero_remote/narrative.py`, `hero_remote/campaign_map.py`, `hero_remote/local_quests.py`, adds `hero_remote/settlement.py`. Saves do not change. Tests that check the replaced lines literally update in the 4 task. `README.md` repository is mentioned in the 5 problem and corrected in the implementation with rereading: this file edits.
