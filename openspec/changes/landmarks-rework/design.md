# Market Square, Guild, Outposts and Port - Design

## Context
The Market Court is the Place `market` (`hero_remote/campaign_map.py:34` ) between the tavern, the square, the forge and the hospital; The hero buys ammunition (without the seller) and surrenders trophies ("Evidence".) `junk` through `_run_auction()`. Adventurers accumulate gold without spending money and do not buy equipment. Guild - circle radius 10,6 with five points. Outposts are one model per point. The surface is common to all heroes.`SharedWorld`).

## Goals / Non-Goals
Goals:
- The market is the most lively place in the village, with people, goods and the sound of bidding.
- The auction gives things a price and characters a way to sell and buy.
- Each key item on the map is read as a place, not as a single item.

Non-Goals:
- Hero trading with a specific merchant manually, the player does not buy;
- barter and price negotiations;
- Trading between players directly;
- new route points on the server, except for the area itself (it is there).

## Decisions

### 1. Market Square
Area of 14 × 12 m around `market`.

| Element | What is it? |
|---|---|
| auction-bed | wooden platform with a canopy, auctioneer's counter, bell, board of the current lot with the price of chalk, a box for paid |
| pottery | counter with bundles of herbs, bottles; sells potions during the day (price of a tavern) |
| shooter-store | quivers, bolts, sling stones; from here the hero buys ammunition |
| fish-staff | squirt |
| pottery | The lids, the pots, the troughs are what shields are made of. |
| green-bird | cabbage, turnips, onions |
| weightboard | large scales at the pole - the subject of the order "Measure of confidence" |
| price-board | What is it, here the "Look at" writes rumors. |
| benches, sheds, lanterns | six benches, sheds over the shops, four lamps on the poles |

The sign with the inscription "Auction" goes away: the names are in the signature of HUD, on the shields are emblems from the atlas of stamps.

### 2. Merchants
Five named NPCs with simple brain (`npc-life`), stall and evening routine (in the day the shop is open, in the evening - a tavern or a house):

| Whoa | Shop | Character and lines |
|---|---|---|
| Gordej, auctioneer | platform | He was quick to knock a hammer, and “Third time... I’m selling!” |
| Potap, shooter. | archer | Make sure the arrow comes back |
| Kudelya, herbalist | potions | He speaks more politely to herbs than to people. |
| Fun, fisherman. | fish-fish | He jokes about freshness and doesn’t answer questions. |
| Terenty, potter | pottery | checks every lid for ringing |

The purchases of the hero are still his decisions (potions, ammunition); in the square they are shown by a sales offer in the stage tape (change interface-fixes).

### 3. Auction - general bidding
The new `hero_remote/auction.py` on a common surface

- **Lots.** Trophies`junk` ) and equipment that is no longer needed: the hero surrenders trophies and stocks by the decision of the brain (the blacksmith - immediately and cheaply, at auction - longer and more expensive); Adventurers - spare equipment and trophies; Traders are rare things to be interested in.
- **Sessions.** Every game hour in the afternoon; in a session up to three lots, 12 ticks per lot. At night, the auction is closed - as it is now.
- **Buyers.** For each lot, up to three people: residents and traders in need and taste, adventurers - if the thing is improving for them and there is enough gold, other heroes of the surface - by their brains. The price rises in steps from the starting (sale price) to the limit of desire; sold to the one whose limit is higher.
- **Total.** Sold - seller gets the price minus 10%, buyer - the thing, auction - commission to the guild's cashier (record, not spent). Not sold - the lot is returned to the owner. Everything is recorded in the journal of both.
- **Show.** On the platform - the current lot with a price; crowd of residents at the session (`activity = market`); hammer; The lot sold flashes sparks.

The alternative is to leave a personal “quiet” auction of the hero: he is the “tent without NPC”.

### 4. The guild is a complex
Outside the gate with the wall and the coat of arms:

- main hall (reception hall, board room on 16 seats, office) - by interior-layout;
- training yard with a covered gallery: stuffed, a weapons stand, a mentor’s platform;
- yard of the trainer with enclosures and booths;
- The scorched lights are on the scorched floor (and in the evening).
- Bell tower-pigeon: convenes adventurers, heard in the square;
- Flags of the guild flowers on the gate and above the hall; the queue to the reception room is marked with paint on the ground; the barrel "Rejected statements".

### 5. Outposts and cordons - ensembles

| Point | Mainstream | Auxiliary | Special. |
|---|---|---|---|
| West Outpost | kennel | gate, lamppost, bench, board with the seal of the guild | reed roof, boat by ford |
| Eastern Watch | stone-basement | gate, fireplace, box of wood | signal-mirror |
| Signal Tower | grill | flagpole with three flags, staircase, firewood | night-time |
| ferry-house | window-box | canopy, mooring posts, drawers, call bell | — |
| The service quarry | dress-board | Crane gates, carts, heaps of stone, scales | — |
| Coal-earcamp | two-storage | sack, dugout, bench | smoke and coals at night |
| Cold oven | cooling-off | ash, buckets | — |
| The far forest cordon | two-tent | squirt, hanging for skins, canopy | mound |
| Archives (entrance to the Archives) | door-house | lamps, stand with blanks | file-sign |
| Mountain gate. | gateway | One guard post on each side, the flag | — |

### 6. Port - working
A pier with a crane on an arrow, boxes and barrels with port seals, frames for drying nets, a weight platform, an office with a reception window and an arrivals board, a warehouse with a ramp for loading, a lighthouse in a strip with light at night, a ship at the dock and a lifeboat on the shore; seagulls above the water (client, functional logic).

### 7. Roads and village
Signs with painted badges instead of letters, verst posts, fences along the roads. In the village: lampposts in the square and streets (light at night), a bulletin board at the town hall, a market canopy, linen ropes (react to the weather changes), a roadside altar at the fork.

### 8. Ensemble rule
Each key dot is one main object, three or four utility sites, a land plot with a biome texture, a source of night light and a sign of belonging (guild emblem at the errands). Signs without inscriptions: letters are poorly read from the game camera, names are shown by a signature. Each ensemble is no more than 40 rendering calls.

### 9. Production and assignments
The main objects are Meshy models by concept tasks; the sub-models are existing assets and simple shapes; materials are a package of surfaces. All tasks for ImageGen are in [imagegen-landmarks.md](references/imagegen-landmarks.md): 14 of "as to become" and 20 of tasks on the model. Ensemble coordinates and obstacle radii are in `LANDMARKS`; the router is updated by interior-layout.

## Risks / Trade-offs
- An auction involving alien heroes is a new common scene: betting only on an explicit decision of the brain, with a limit of gold; everything is determined seed.
- Adventurers are starting to spend gold: the economy is changing, long runs are mandatory.
- Many new models: one Blender process at a time (load rule), acceptance in a live client.

## Default-accepted (controversial)
- The area of 14 × 12 m; five merchants with these names.
- Auction: one-hour session, three lots, three buyers, 12 ticks per lot, 10 commission %.
- The guild cash register takes into account the commission, but does not spend it.
- No signage.
- Port and outposts without new internal premises (except for the port office and gatehouses - one room each).
