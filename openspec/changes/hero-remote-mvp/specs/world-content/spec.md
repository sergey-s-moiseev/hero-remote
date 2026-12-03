# Peace and content

## Purpose
A connected game world with city roundabouts, trails in the training area and an extensive dungeon.

## ADDED Requirements

### Requirement: The Starting City
The world SHALL contain 3–4 dwellings, a tavern, a town hall, a hospital, a temple, a Market Court, a forge, and a barbershop. In a tavern, a hero rests and buys potions. There's an auction of ordinary trophies in the Market Courtyard; in a blacksmith, a hero buys, sells and repairs equipment; the guild and locals issue errands; the hospital receives the hero after defeat and offers a paid dressing; the temple prayer restores health and prana.

#### Scenario: The city after the hike
- **WHEN** the hero returns with prey and damage
- **THEN** sale, rest and receipt of the following order are available

### Requirement: Hospital in the city
The city SHALL have a passable hospital building with a sign, a ward, a couch, a dressing table and a registered physician, the hospital is displayed on the map, the hero's server position after defeat is in the hospital.

#### Scenario: Hero reception
- **WHEN** the camera shows the hospital after the defeat of the hero
- **THEN** the player sees the ward and the doctor, and the interface shows that the hero recovers in the hospital.

### Requirement: Training area
The world SHALL contain one map with a field and a forest, low-level opponents and opportunities to try different ways of acting.

#### Scenario: First trek
- **WHEN** undeveloped hero leaves town
- **THEN** he can meet a feasible opponent, gain experience and extraction and return.

#### Scenario: Different Forest Adversaries
- **WHEN** the hero goes on consecutive hikes and visits the forest.
- **THEN** the forest point changes the enemy in a cycle of slugs → wild boar → mushrooms. The beginning of the cycle depends on the seed world, the view is preserved for the entire hike.

### Requirement: Classes between trips
The hero SHALL sometimes choose between continuing errands, hunting, tavern and guild conversation, choosing to take into account the hero's health and resources, his traits and recent occupations, and keeping active and his timer with the world.

#### Scenario: Hunting without a errand
- **WHEN** the hero chooses to hunt in the forest, by the stream or in the quarry
- **THEN** it goes to the chosen location, it can fight the local enemy, collect the loot and return to the city.

#### Scenario: A pause in town
- **WHEN** hero chooses ale in a tavern or a conversation in a guild
- **THEN** he goes to the table in the tavern or at the guild board, stays on stage, and then returns to his usual business.

### Requirement: Table maintenance
The tavern and the guild SHALL have waiters, and when you see the room, every waiter walks down the aisles between the counter and the tables with a tray of mugs.

#### Scenario: A visible room with tables
- **WHEN** camera shows the tavern or guild hall
- **THEN** the waiter stops at the tables for a moment and continues to walk around.

### Requirement: The available surface
Open areas SHALL include off-road areas; the area, the field and the forest clearing allow routes over the open surface; buildings, walls and major obstacles limit traffic; and in the dungeon, the rooms' connections pass through accessible passageways.

#### Scenario: The path across the square
- **WHEN** the hero walks on the other side of the open square.
- **THEN** the route may cross the passable part of the square outside the marked road

#### Scenario: The Way Through the Forest
- **WHEN** A tree or fence blocks the straight path to the goal.
- **THEN** the hero passes on the accessible surface around the obstacle or receives the status of an inaccessible target.

#### Scenario: Crossing the river
- **WHEN** the waterway lies between the hero and the land target
- **THEN** the route uses a traversable crossing, and the map and the 3D scene show the channel and the bridges.

### Requirement: Choosing hunting sites
The hero and self-employed mercenaries SHALL choose hunting sites based on health, the presence of opponents and the employment of the target. The trail along the stream, the Meadow Burrows, the Old Cellar, the Abandoned Garden, the Birch Edge and the Coastal Stones are available for hunting.

#### Scenario: Alternating Surface and Dungeon
- **WHEN** after a few superficial attacks, the character is looking for the next target.
- **THEN** the old cellar is given priority if it is free and healthy to fight, and other suitable surface targets are available.

### Requirement: Level of surface inhabitants
The level of the enemy on the surface SHALL be equal to the average level of the hero and all the adventurers of this world, rounded to the nearest whole.

#### Scenario: The emergence of a common enemy or key patrol
- **WHEN** the enemy appears on the surface.
- **THEN** it gets a general level of peace. The health and damage of ordinary opponents increases with the level. The effigy training keeps the learning parameters.

### Requirement: The procedural old cellar
The old cellar SHALL generate two to four battle rooms behind a separate descent, and the size of the rooms and corridors depend on the foray.

#### Scenario: Preservation in the Old Cellar
- **WHEN** A hero or self-employed mercenary descends into the Old Cellar
- **THEN** the level of the opponents is the level of the one who entered at the time of entry, and the preservation in the middle of the sortie restores the same map, the rooms traveled and the level of the opponents.

### Requirement: The threat of the Old Cellar
The health and damage of the Old Cellar's inhabitants SHALL scale to the hero level at the entrance, and at the same level, the occupant of any cellar room should have less health and do less baseline damage than a regular guard in the Archive's hallway.

#### Scenario: Hero of the Eighth Level
- **WHEN** the hero of the eighth level compares the opponents of two dungeons
- **THEN** in the Old Cellar, opponents have 37–45 health and 4–7 baseline damage, and the Archive Hallguard has 56 health and 8 baseline damage.

### Requirement: Forklifts in and out of town
The world count SHALL have multiple paths to one goal: In the city square, Market Yard and Printers' Lane, the main places are connected by loops; from the learning field to the forest, you can walk directly or through a path along a stream; to the entrance to the dungeon, there is a direct road and a roundabout through the quarry.

#### Scenario: Choice at the fork
- **WHEN** the hero has a straight path and a side path to the same goal.
- **THEN** it's autonomously choosing the path, and you can see the selected areas in the hero's motion and on the map.

#### Scenario: The usual way on the surface
- **WHEN** he is healthy, does not retreat, and repeated one path in the last two or three known passages through the same fork.
- **THEN** it reevaluates both routes, and the less conventional option gets more weight if the expected intelligence benefits justify the extra time and risk.

### Requirement: The Way to Goal on the Surface
The hero and the self-adventurer SHALL navigate the surface to the target, including local errands, hunting, return to the city, and visits. The planner connects the open sections of the graph into a continuous trajectory between the mandatory stops and straightens it on the passable surface, keeping shelters at known enemy posts. The plan contains length, expected time, fraction of the open path, crossing points and reasons for stops. Street, square and fork can be transited.

#### Scenario: From the coal-burning camp to the port
- **WHEN** nelia directs the heroine for bags to the port warehouse and a faster trekking path is available with comparable risk.
- **THEN** the heroine chooses this path without stopping in the center of the fork, in the square and at the forge, and passing by the place does not generate a visit, a greeting or a record of arrival.

#### Scenario: Stop on the way
- **WHEN** planned purchase, meeting or other mandatory stop
- **THEN** the character visits the place, and the log indicates the reason for the visit, and after an intermediate action, the character can continue on to the original goal.

#### Scenario: Bypass and ambush
- **WHEN** shortcut closed or straightening would take the character out of hiding next to a famous post
- **THEN** the planner eliminates the closed nodes and keeps the road sections at the post, and if the enemy does intercept the character while en route, the current plan is canceled.

#### Scenario: Obstacle, crossing and entrance
- **WHEN** a straight line crosses a wall, water, closed passage or building boundary
- **THEN** the route crosses the river only in the open corridor of the bridge, and when you visit, the character enters the building through the door, portals and stairs use separate passages.

#### Scenario: Recalculation and Recovery on the Road
- **WHEN** the world loads in the middle of moving to the target
- **THEN** the movement continues from the saved location on the trajectory, the active area and the remaining stops are saved.

### Requirement: A significant route selection through Jev
The server SHALL build and verify the routes it is passing. With Jev enabled and an available budget, a new meaningful choice between acceptable routes is made by a single request. Jev receives path identifiers, expected time, known risks, useful stops and selection-related experiences. The server executes the selected path as long as conditions allow.

#### Scenario: A short trail or a safe road
- **WHEN** for errand or hunting, the path on roads is longer at least on 6 ticks, and the proportion of open terrain on short track is higher at least on 10 percentage points
- **THEN** Jev chooses from proven paths to the same target with the same mandatory stops. Normal turns, transit points, night traffic and retreat do not cause requests

#### Scenario: The obvious or familiar path
- **WHEN** have a single, or clearly better, route or have a proven habit in comparable conditions
- **THEN** the server selects a path locally without accessing Jev.

#### Scenario: Jev's answer is unavailable or out of date
- **WHEN** no budget, no response on time or no chosen path is available
- **THEN** the server rechecks the options. If the Jev you asked for fails, the character with 75% health and above chooses a short path, and with less health chooses a more sheltered path.

### Requirement: Repeated instructions from local NPCs
After the first assignment is given and the local NPC reaches the third level, it SHALL offer the hero and the independent adventurers repeated errands according to their level. The character assesses the path, health, reward and status. The new foray can be postponed twice until the next hike. The next errand appears after the surrender and respite between forays.

#### Scenario: Different quest-makers
- **WHEN** the character has passed a repeated assignment and several questoresters are ready to offer a job.
- **THEN** the next order is offered to the NPC, which the character has not given a job for the longest time, and all registered residents with jobs, including the guild, patrol posts and the port, are in line.

#### Scenario: Each SPC has its own instructions
- **WHEN** the character is suitable for the level and it is the turn of the working NPC
- **THEN** every resident has at least two repeatable errands, and the receipt and delivery take place at his or her workplace, and the patrol and forest workers are visible at their posts before the opening of the Mountain Shutter.

#### Scenario: An assignment on the way
- **WHEN** the game loads the save with a accepted repeat order
- **THEN** the questor, the identifier, the level, the testimonials and the order of the next sentences are saved.

#### Scenario: Another business and a trip to the archives
- **WHEN** prepared another sortie to the archive and the hero has not yet accepted the next local assignment
- **THEN** the new local errand gives way to the campaign, and once you've given a local errand, the way back to the city is considered the end of the trip.

#### Scenario: Town Hall commissions up to 26 level
- **WHEN** town Hall picks up an assignment for a character under the 26 level
- **THEN** savva can instruct to check weights at the Market Yard, to check the magazine at the ferry booth or to check the boundary marks at the upper output.

#### Scenario: A new assignment to an experienced adventurer
- **WHEN** adventurer 28 level looking for a job and the board was left unaccepted assignment of the third level
- **THEN** the clerk proposes a 28-level assignment with several stages. From 26-level, he chooses from a summary of two outposts, a check on coal supplies and a coordination of the passage for healers. The level and progress of the accepted assignment are maintained as the level rises and the world is loaded.

#### Scenario: Return for the award
- **WHEN** hero completes town hall work outside the city and returns to the safe zone
- **THEN** it keeps the target until it's delivered at the town hall, and the loading of the world restores the current target, the deadline for the next sentence, and the queue of city assignments.

#### Scenario: Cross-border reconciliation
- **WHEN** hero takes off board commission to cross
- **THEN** he gets a statement from the market, then checks it against the shipping log, and he goes back to Sava.

### Requirement: Businesses and Discoveries on the Surface
The surface map SHALL include a creek crossing, a quarry, a lakeside and a mountain pass, each site has buildings and props, NPCs, opponents, errands and foot links to other locations, and the client shows buildings, NPCs and opponents before interacting with them.

#### Scenario: Missing sign at crossing
- **WHEN** the hero learns in the tavern about the missing sign of a safe ford and meets the caretaker at the ferry booth and the fishing canopy.
- **THEN** he can scout the ford, walk ashore around the nest of the coastal rats, and report to the caretaker, and once the sign is restored, the short path to the forest remains available in the following forays.

#### Scenario: The change log in the quarry
- **WHEN** the master of the service asks to bring the change magazine
- **THEN** the hero can follow the magazine on the upper path, or clean the bottom of the production of mushroom mobs and open the stash. The wagonettes and the canopy of the master are visible on the ground. You can take the magazine and replenish simple supplies from the master.

#### Scenario: Lost buoys by the lake
- **WHEN** boatwoman at the dock and boat shed asks to find thwarted buoys
- **THEN** he explores the cane banks, can walk around the nest of shell crabs along the shore and returns the buoys to the boathouse.

#### Scenario: Networks on the far shore
- **WHEN** the coast trail is open and the fisherman at the smokehouse asks to return the carried-away nets
- **THEN** he goes along the lake to the far shore, takes the nets and gives them to the fisherman.

#### Scenario: Signal fire in the mountains
- **WHEN** watchman at the guard hut asks to deliver oil to the extinguished lighthouse
- **THEN** he climbs a short ledge with nests of rock harpy or a long trail past stone tours, and when he returns to the watch, the lighthouse becomes a visible landmark on the pass, and an errand about the missing surveyor is opened.

#### Scenario: Missing surveyor
- **WHEN** watchman directs hero to broken geodesic camp behind lighthouse
- **THEN** he finds the surveyor, picks the available way back, and escorts him to the guard hut.

### Requirement: The Great Sea and the Western Port
The Great Sea coast SHALL run along the western edge of the map. The 3D scene shows surf, Salt Pier, the port office, the warehouse, the lighthouse, and moored ships. The map shows the coast and port. The Salt Trail leads from the smithy to the pier and trading port.

#### Scenario: The Way to the Salt Wharf
- **WHEN** the hero goes from the city to the pier or to the port warehouse
- **THEN** the route is over land and deck, the routes do not cross the open sea, Stepan works on the marina, Martha takes reports at the warehouse.

#### Scenario: Salt in inventory
- **WHEN** character of the appropriate level accepts the port order of Marfa
- **THEN** he checks the seals with Stepan at the marina, corrects the number on the warehouse sheet, and gives the job to Marfa, and the commission keeps the check going and gives the reward once.

### Requirement: Barber in the city
The city SHALL have a street-accessible hairdresser with a recognizable sign, a working room and a personalized NPC hairdressers. In the room you can see a chair, a mirror, tools for hair and beard, paints for drawings on the body and a set for makeup. [Rules for changing appearance](../character-identity/spec.md).

#### Scenario: Visit to the hairdresser
- **WHEN** the hero chooses a visit and comes to the barbershop
- **THEN** it goes from the entrance to the workplace, interacts with the barber and after service returns to his business.

### Requirement: Underground
The surface SHALL have a stone gatehouse with a staircase, and the opening takes the 5–25 level hero into a separate Archives scene with his own mini-map. The plan for a new approach depends on the world's seed and the call number. The direct path to the commander and the detour through the repair manhole retains connectivity. The Archives have two epic and two legendary enemies.

#### Scenario: The hero returns from the Archives
- **WHEN** the hero goes through the stairs, including after exceeding the entry limit
- **THEN** the ladder brings it back to the surface, and the level requirements are checked on the new descent.

#### Scenario: The Fog of War
- **WHEN** the hero walks through an unknown corridor.
- **THEN** the map and the stage gradually open the passageway and the nearest room.

#### Scenario: Inspection and combat
- **WHEN** hero approaches room with mob group
- **THEN** mobs are visible before the fight, each occupying a separate place and staying there after defeating the next mob.

#### Scenario: Cleaning up Archives after completing the goal
- **WHEN** the group has fulfilled the purpose of the order and can continue the day trip
- **THEN** it goes to the remaining adopted targets, and then it picks the room next to the aisles, where the opponents are left, and the fighting, the open passages, the states of the chests are all in the same plan, and when the opponents are gone, the group goes to the exit.

#### Scenario: Continuing the march
- **WHEN** player returns to the saved trek
- **THEN** the plan, the open geometry, the still-living enemies match the current foray. The next time we approach, the exploration starts anew. Hall sizes, corridor lengths, and lateral connections can change.

### Requirement: Chests and facial expressions
The storeroom, the vault, the cistern SHALL have chests. If there are hostile mobs in the room, the interaction is waiting to be cleaned. Every chest in the cleaned room visited, the hero walks up to it and opens it before moving to the next room. The appearance of a regular chest before opening does not give a facial expression. The outcome is determined by the seed of the world, the number of call and the room.

#### Scenario: A common chest
- **WHEN** the hero finished approaching the ordinary chest
- **THEN** the open chest model and available prey are retained in the current approach.

#### Scenario: A disguised facial expression
- **WHEN** hero finishes inspection of chest-familiarism
- **THEN** the chest is where the facial expressions appear and the fight begins.

### Requirement: Clearing a quest location
A clearance objective SHALL count enemies that are defeated or flee from the location. It SHALL become ready for turn-in when the last enemy leaves. Enemy flight does not award combat loot or experience. Separate item recovery objectives still require the item.

#### Scenario: All enemies flee the pump room
- **WHEN** the last surviving enemy flees the pump room
- **THEN** the room is clear and the objective is ready to turn in, including when every enemy fled.

#### Scenario: The hero leaves enemies behind
- **WHEN** the hero retreats and enemies remain in the room
- **THEN** the objective remains active, and the remaining enemies are present on return.

#### Scenario: An enemy flees during an unrelated hunt
- **WHEN** a forest enemy flees and the hero has no active clearance quest for the forest
- **THEN** the encounter ends without completing a quest objective.

#### Scenario: A save already records the room as clear
- **WHEN** the hero continues an expedition whose accepted clearance objective is still active for a room already marked clear
- **THEN** the objective becomes ready to turn in with no additional encounter.

### Requirement: Bodies of defeated opponents
The body of the defeated opponent SHALL appear after the combat animation is completed at the site of the fight, the time of his presence is counted from the victory and stored during the reboot.

#### Scenario: The body disappears
- **WHEN** after the victory, the 40 active time ticks expire.
- **THEN** the body disappears from the stage. The countdown stops.

### Requirement: Limited composition
MVP content SHALL include significant urban and guild NPCs, common adversaries of all kinds, and four rare adversaries. The characters use a common decision mechanism and personal state. The hero, five guild seekers, and named NPCs use [personality profile](../character-identity/spec.md) and [Personal Memory](../character-memory/spec.md).

#### Scenario: A Normal Monster
- **WHEN** beginning a battle with a normal opponent
- **THEN** the opponent gets his own profile and chooses from the actions available to him or her in the current state.

### Requirement: Characteristic rules of opponents
Pilot opponents SHALL have discernible habits and at least one reason to change the hero's approach: the Bone Guard holds a post, the boar prepares a jerk, the facial expression opens when interacting with the chest. The hero takes into account the available observations, terrain and capabilities of his equipment. The characteristic actions retain the current rules of reward and exit from battle.

#### Scenario: Exiting the Guard Zone
- **WHEN** the hero successfully goes abroad post bone guard
- **THEN** the guard stops pursuing and returns to his post, an event considered a way out of battle without victory or prey.

#### Scenario: The hero notices the preparation of the jerk
- **WHEN** the boar is preparing for a jerk and the hero may notice it.
- **THEN** the hero can choose to defend, retreat, or take other actions with risk in mind.

### Requirement: The Adventure Guild
The guild SHALL have a board with errands and group searches, tables and a waiting area, a magician, a healer, a warrior, a paladin and a hunter, a guild with a separate training area with a coach, and the availability of their ads varies from hike to hike.

#### Scenario: Preparing for a group hike
- **WHEN** hero has a contract in the dungeon and published an announcement of a free adventurer
- **THEN** the hero can look around the board and choose to hike alone or in a group.

### Requirement: Self-directed searchers
The free seeker SHALL periodically leave the guild on his own route, picking errands, fighting, receiving awards, resting in the common tavern hall and may pray to his patron, and his campaign condition, personal supplies and development are preserved.

#### Scenario: The Seeker on the Road
- **WHEN** seeker leaves the guild for his sortie
- **THEN** he's temporarily out of the recruiting pool, and you can see his route on the surface, and the searcher's personal dungeon is separated from the hero's map.

### Requirement: Personal file of the seeker
The self-adventurer SHALL have a long-term goal with a personal motive and an immediate step. Training, equipment and errands can help advance a cause when they give the right skill, information, resources or support. The seeker can change the plan after a failure or a new finding. The goal, the steps passed and the confirmed results are preserved.

#### Scenario: Preparation after the ambush
- **WHEN** lada failed to make the coast trail and sees another path to her goal
- **THEN** she can prepare, find a roundabout, or call someone she knows, and the card shows what she wants and what she's going to do next.

#### Scenario: Transition from solo outing to squad
- **WHEN** the searcher joins the hero's squad or the world loads after the restart
- **THEN** the individual goal, the immediate step, and the history of the confirmed results are preserved.

### Requirement: General history of the city
The base game SHALL involve multi-stage cases with a set, development and denouement. The stage can open up a new lead, path or possibility of action. The hero and the seekers can participate in the same case for different reasons. The confirmed consequences of the denouement are visible in the world and diary. Access to the story chains is part of the base game.

#### Scenario: One find, two goals
- **WHEN** in the case of “extinguished lighthouse” Lada and Klim learn about one find on the shore
- **THEN** lada can use it to find a safe trail, and Klim can use it to find a caretaker.

#### Scenario: Hero was absent at the denouement
- **WHEN** the case was completed during the absence of the player.
- **THEN** when you return, you see the outcome and the contributions of the seekers, and the consequences are available in the world.

### Requirement: The Dvorf Fortress
The Mountain Shutter SHALL complete five key details and hero level assignments from 30 to 50 inclusive, each task leads from its questor to the route of the ground patrols that the hero clears with the group, the delivery of the last order collects the key.

#### Scenario: Passage to the next floor
- **WHEN** the hero with a key enters the fortress and overcomes the guards of the floor
- **THEN** the fortress contains barracks, foundry and rune strongholds with separate maps of passageways, floor, open rooms and progress are preserved.

### Requirement: Identity in Revival
The hero, the mercenaries, the name NPC and the boss SHALL preserve the actor_id and personal memory. The profile of the mercenary is used in both the self-driving and the hero's group. The usual monsters, when they reappear, get a new actor_id and personality; the previous experience of the hero about the type of creature is preserved. The boss receives a new encounter_id on the go, preserving his identity. The defeat of the hero concludes the approach as an exit.

#### Scenario: Boss's replay
- **WHEN** hero enters a new set
- **THEN** boss remembers past meetings, but rewards refer to new encounter_id

### Requirement: Updating Zones and Knowledge
Ordinary field/forest opponents SHALL recover only when they start a new march out of town and only outside of active combat. The prey stays until the end of the current hike/set, then is removed. Open geometry is stored on the map of the current call. The new set drops the fog of war, the state of the chests and groups.

#### Scenario: A New Hike
- **WHEN** the hero cleared the field and returned to the city.
- **THEN** the next campaign creates new opponents; the former personalities do not copy and do not appear enemies on top of the current battle.

### Requirement: Two-storey tavern
The tavern SHALL have a two-story facade, a common hall with a bar and a staircase to five beds. The bottom is served by a tavern. There is a errand and a fight in the common hall. Players and free adventurers share the same beds and get the same rest effect. Paid sleep begins at night, when there is enough time for all the rest before dawn.

#### Scenario: Rest upstairs
- **WHEN** hero chooses paid rest
- **THEN** the hero chooses a free bed, walks to it through the stairs and bedroom, pays 5 gold and restores to 15% maximum health through 30 active seconds at standard balance.

#### Scenario: All seats are occupied
- **WHEN** all five beds have guests.
- **THEN** the innkeeper reports that there are no vacant seats, the gold remains with the visitor, the vacated bed is available for new armor.

#### Scenario: Dawn is coming
- **WHEN** the hero wants to rest during the day or the night will end before the paid rest
- **THEN** the hero is considering the available treatments.

### Requirement: Illustrated Book of Instructions

The magazine SHALL show illustrations for errands on the roads, at the guild, in the archive and at the fortress, names of known destinations and delivery should open a map with a tag, for the not yet open room of the archive, a reference to a known entrance should be shown.

#### Scenario: Switching between orders
- **WHEN** player opens another order
- **THEN** the cover is updated with the task, the square thumbnails in the list are kept in shape, and when you load the image on the site, you see the assignment icon.

#### Scenario: Transition to the place of delivery
- **WHEN** player clicks on the name of the place of delivery
- **THEN** the card with a mark on the place of delivery is opened, and the order and the route of the hero are saved.
