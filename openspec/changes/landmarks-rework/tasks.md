# Market Square, Guild, Outposts and Port - Tasks

## 1. Auction
- [x] 1.1 `hero_remote/auction.py`: reception of lots, hourly sessions in the daytime, up to three lots and three buyers per lot, price steps to the limit of desire, total with the commission 10%, return of unsold; on the general surface (design.md, solution 3).
- [x] 1.2 Hero Lots: the brain's decision to "take trophies and stocks to auction or sell to a blacksmith"; lots of adventurers from spare gear and trophies (`solo_adventures.py`); rare lots of merchants.
- [x] 1.3 Buyers: residents and traders in need and taste, adventurers - if the improvement and gold is enough, other heroes - by the decision of the brain with a limit of gold.`shared_world.py`).
- [x] 1.4 Critical path tests: seed session determinism, commission, return of unsold, buyer's gold limit, no doubling of gold and things, closing at night.

## 2. Merchants and square
- [x] 2.1 Five merchants in `NPCS` with a simple brain: stall during the day, sessions at the platform, tavern or house in the evening; replica; purchase of potions and ammunition through a trade offer (decision) 2).
- [ ] 2.2 Area in the client: a platform with a bell and a lot board, five shops, scales, price board, benches, lanterns; display of the current lot, crowd at the session, hammer strike, sparks sold (solution 1).

## 3. Guild, outposts, port, roads
- [ ] 3.1 Guild-complex: gate with wall and coat of arms, training yard with gallery, enclosures, board canopy, bell tower, flags, queue marking, barrel (solution 4).
- [ ] 3.2 Ensembles and cordons on the table solution 5; coordinates and radii in `LANDMARKS`.
- [ ] 3.3 Port: crane, boxes and barrels, frames for nets, weight platform, office with window and arrival board, warehouse with ramp, lighthouse with light, ship and boat, seagulls (solution 6).
- [ ] 3.4 Roads and village: signposts, poles, fences, lampposts, bulletin board, linen ropes, roadside altar (solution 7).
- [ ] 3.5 Ensemble rule and conclusions without inscriptions - throughout the field (solution 8).

## 4. Production and acceptance
- [ ] 4.1 Fourteen types and twenty tasks on the model from [imagegen-landmarks.md](references/imagegen-landmarks.md) - Generating Sergey; Meshy models on concepts, utility items procedurally; One Blender process at a time.
- [ ] 4.2 Measurement: Each ensemble ≤ 40 render calls; assembly +≤ 4 MB; frame on the area with a session +≤ 1,5 ms.
- [x] 4.3 Long run: The economy with auction and adventurers’ spending – the hero’s income and experience within ±15%.
- [ ] 4.4 On the stand: auction session with the lot of the hero and the stakes of three; merchants behind the benches; the square in the evening closed; the guild on top and inside; three outposts; port at night with a lighthouse. Attach recording and footage.
- [ ] 4.5 `openspec validate landmarks-rework --strict`, full unittest, lean-review by diff.

Exit criteria: Strict check passes; unittest passes; 4.4 record and measurements are attached.
