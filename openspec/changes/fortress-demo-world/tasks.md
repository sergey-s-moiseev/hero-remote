# Demo-world for the fortress - tasks

## 1. server
- [x] 1.1 `hero_remote/campaign.py`: `prepare_fortress_demo()` method by design.md (2 solution), with the `demo_world` event logged.
- [x] 1.2 `hero_remote/game_server.py`: the `POST /api/admin/heroes/{hero_id}/demo/fortress` route is administrator-authorized, `HERO_REMOTE_DEMO_WORLDS=1` only; `confirm` check, 409 response when re-called. The hero list gives a "demo" mark and a sign of the mode on.
- [x] 1.3 In the compose file, throw the `HERO_REMOTE_DEMO_WORLDS` setting of the application. For a separate demo stand, the `1` value is used.

## 2. Administration page
- [x] 2.1 The button "Fortress Demo" for each hero with an ID confirmation and a "demo" mark in the list.

## 3. Verification
- [ ] 3.1 On the stand in a separate browser window, create a new hero, apply the action, make sure that the hero enters the fortress and passes the first floor by the usual rules; attach frames of the gate, floors and boss.
- [ ] 3.2 Check that without a variable environment, the route responds to 404 and the button does not; that the action does not change other worlds (compare the list of heroes before and after).
- [ ] 3.3 Remove the demo hero with the existing action and make sure the world is removed.

Exit criterion: `openspec validate fortress-demo-world --strict` passes; on the stand, the demo hero himself enters the fortress; without variable environment, the route is absent; frames are attached.
