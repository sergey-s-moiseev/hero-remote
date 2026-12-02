# Demo world for the fortress - design

## Context
Entrance to the fortress requires a level 30–50 and permanent effect "Key to the Dvorf fortress": checks of the level and key at the gate `hero_remote/campaign.py` line 655–700 and 2691–2710 The key is given on the fifth change at the same time. 3277–3279 The effect itself is described in `hero_remote/status_effects.py:53-58`. Experience curve ×1,5 maker 30 - level unattainable in practice. The full autonomous passage of the fortress is covered with a dough `tests/test_fortress.py` (around lines) 105–162 ) - from there a way is taken to force the hero to go to the fortress.

Administration is already available: `GET /api/admin/heroes` (list), `DELETE /api/admin/heroes/{hero_id}`, `GET/PUT /api/admin/balance`, Basic-authorization protection of the administrator (`hero_remote/game_server.py:135-145`, routes near 312–345).

## Goals / Non-Goals
Goals:
- for one operation on the stand to get a hero who will go into the fortress himself;
- not to change the rules of the game, the curve of experience and alien worlds;
- The demo world is different from the usual and is removed normally.

Non-Goals:
- pass the fortress to ordinary players, debugging cheats in the player interface, change the balance of the fortress;
- Teleport inside the fortress and pass floors: the hero passes it by its usual rules.

## Decisions

### 1. One clear action instead of changing the rules
`POST /api/admin/heroes/{hero_id}/demo/fortress` with the body of `{"confirm": "<same hero_id>"}`. The alternative - to lower the requirements of the fortress or add a cheat to the game - is rejected: the first changes the game for everyone, the second is visible to the player.

### 2. What's doing?
The `prepare_fortress_demo()` campaign method brings the hero’s world to a “fortress ready” state:

- 30 level, progress within the level starts from zero, the thresholds of the previous levels have already passed;
- The key effect is the same as the effect on the fifth change.
- health full, 10 potions, 200 gold;
- c each slot is the best class-permissible thing 5 rank from the current catalog (after changing the gear-constructor - the best recipe 5 rank); the current thing remains if it is better;
- The hero stands at the gate of the fortress with a personal unit and a ready crossing, checked by the usual route. Five key orders are marked with completed, so the same conditions of entry apply as in `test_fortress.py`. If the night in a separate demo is less than two minutes or the night has already come, the sortie begins at the next dawn, so that the squad does not immediately go to look for shelter;
- The magazine records the event `demo_world` with the text "Demonstration World: Fortress Open".

The alternative is to sleep the hero inside immediately – rejected: the internal state of the foray is connected with the gate, and bypassing the door would break the very thing that needs to be seen.

### 3. Only on the stand.
The route is recorded only at `HERO_REMOTE_DEMO_WORLDS=1`; without the variable, 404 responds as if it were not there. In the compose file, the variable is added to the application environment; in the sold builds, it is not displayed.

### 4. Protection against accidental use
The action is irreversible for this world (no need to return the level back: the world is demo) So: environment variable, explicit `confirm` with hero ID, re-calling for the same hero responds to 409 "already demo-world." The action does not concern any other world: the choice of the hero is made by the operator in the administration list.

### 5. Mark of the demo world
The `demo_world` event stays in the hero's log, and the optional `fortress_demo` tag in the save envelope survives log trimming and restart, eliminates reuse, and separates the demo from the surface, and the administration list shows it as "demo," and the existing `DELETE` deletes.

### 6. Button
On the administration page next to each hero is a "Fortress Demo" button, visible only when the variable is turned on (a sign is given along with the list of heroes), and a click asks for ID confirmation and causes an action.

## Risks / Trade-offs
- A 30-level hero with a 5 rank can pass the fortress too easily: it is a demo, the balance is not evaluated by it.
- The method depends on the equipment catalog: after changing the gear-constructor, the choice of the “best thing” is rewritten into recipes; the task is in both specks.
- Demo worlds are included in the statistics of the stand: the operator deletes them after viewing.

## Default-accepted (controversial)
- The level is exactly 30 (lower bound of the fortress), not the middle of the range.
- 200 gold and 10 potions are customizable values so that the hero does not return to the city for shopping.
- Action is irreversible; rollback is to remove the hero and create a new one.
- The missing tag in the old save means the ordinary world, the old version of the scheme.
- The demo saves the story of the chosen hero. For general sorties, combat, induction or hiring satellites, wait until the current action is completed. The personal demo team only uses its own copies of satellites.
