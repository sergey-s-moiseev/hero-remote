# Market Square, Guild, Outposts and Port

## Why
Sergey: We need to remodel and improve the guild, gatehouses, port and other buildings on the map; especially the auction and trading floor – now it’s just a tent even without NPC.

Like now:

- **Market yard** - one tent with a sign "Auction" ("Auction")`godot/town.gd:106-108`). The auction in the code is invisible: the hero surrenders up to five trophies 8 tics, at the end a deterministic premium 0–2 gold`_run_auction()`, `hero_remote/campaign.py:4861`). No auctioneer, no buyers, no other people's lots.
- **Guild** - one hall with a roof and five points inside (reception, board, training hall, study, yard of a trainer).
- **Outposts and cordons** - one model per point: the outpost - one gatehouse, the coal-burn camp - one oven, the forest cordon - one tent, the signal tower - one tower`LANDMARKS`, `hero_remote/terrain.py:63`).
- **Port** - a berth, office, warehouse, lighthouse and two vessels separately, without mooring life.

Status: Speck. Approved by Sergey as 2026-11-30; no implementation started. Numbers are customizable.

## What Changes
- **Market Square:** Auction Platform with a bell and a lot board, five shops with goods, scales, price board, benches and lanterns.
- **Five merchants** with names, stalls, work loops, replicas and evening schedule; the auctioneer conducts the auction.
- **Auction - real general auctions:** lots from the hero, adventurers and traders; sessions during the day; buyers - residents, traders, adventurers and other surface heroes; the hero puts by the decision of the brain; commission 10%.
- **Guild - complex:** gate with a wall, main hall, training yard with a gallery, trainer's yard, canopy over the errand board, bell tower, flags of the guild flowers.
- **Outposts and cordons - ensembles:** each point has its own set of the main structure, three or four utility items, earth, night light and guild sign.
- **Port - working:** crane on the pier, boxes and barrels, frames for networks, weight platform, lighthouse with light, gulls.
- The **ensemble rule** for each point of the map and the task for ImageGen for all new types and models.

## Impact
The new capabiliti `market-auction` (bidding) `landmark-ensembles`; expand `world-content` (Plaza, merchants, ensembles), `character-activity` (table and sessions), `agent-decisions` (Hero Betting) `visual-direction`. Depends on [interior-layout](../interior-layout/proposal.md) (village plan) [surfaces-and-biomes](../surfaces-and-biomes/proposal.md) (materials) [npc-life](../npc-life/proposal.md) (simple brains of merchants), [gear-constructor](../gear-constructor/proposal.md) (lots from the new catalogue), [animation-library](../animation-library/proposal.md). Touching. `hero_remote/terrain.py`, `hero_remote/campaign_map.py`, `hero_remote/campaign.py` (`_run_auction()`), `hero_remote/solo_adventures.py`, `hero_remote/shared_world.py` new `hero_remote/auction.py`, `godot/town.gd`, `godot/terrain_view.gd`, `godot/place_details.gd`, `godot/view.gd`.
