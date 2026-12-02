# The game cycle

## Purpose
Independent cycle of development, campaigns, combat, extraction, return and recovery after failures.

## ADDED Requirements

### Requirement: Closed-loop
The hero SHALL choose his own errand or target, go on a hike, deal with threats, collect loot, return, sell, heal and prepare for his next hike, and praying in the temple is part of his normal practice according to the rules of divine prana.

#### Scenario: The Complete March
- **WHEN** the hero completes the training assignment
- **THEN** the world supports surrender, sale, rest and next choice without manual command

### Requirement: Reporting in the Guild
The hero SHALL go to the clerk if he is in the guild and has a completed errand, and in the reception room he delivers all completed basic and side errands in one action before moving on to other chores, each change is separately recorded in the journal and accrues its reward once.

#### Scenario: Two reports and a full backpack
- **WHEN** the hero enters the guild with the main and side orders, ready to surrender
- **THEN** both go into one visit and one iteration of the simulation, and gold and experience are awarded on any pack fullness.

#### Scenario: One line for surrender
- **WHEN** in one visit, the clerk receives the ready reports and then draws up the next order.
- **THEN** the clerk says one common line when he turns in, and every report, award, and acceptance of a new assignment keeps a record.

#### Scenario: Surrender at night
- **WHEN** A hero or self-employed mercenary comes with an assignment completed at night
- **THEN** the questor who works as a questor, who is taking a report, and if the questor is gone or absent, the errand remains ready to surrender, and the hero can head to the operating reception or town hall, while in the safe zone.

### Requirement: Fight and Prey
Python SHALL determine the admissibility of actions, health, damage, experience, rewards and cost of items. Combat supports attack, defensive or special action on abilities and escape attempt; the hero chooses actions autonomously.

#### Scenario: Training battle
- **WHEN** hero practises blows on a school stuffed
- **THEN** the stuffed person remains a fixed target and misses the move, the stuffed person has no character, no memory, no decisions, the round is allowed by the hero's decision, escape in a training fight is not available.

#### Scenario: Won
- **WHEN** defeated
- **THEN** the award is tied to a unique event and can be collected once.

#### Scenario: Objects from the opponents
- **WHEN** hero defeats the enemy
- **THEN** the server plays out the quality of the equipment for that opponent separately, and the green and rarer finds appear regardless of the current set.

### Requirement: Quality and bonuses of items
The equipment SHALL have one of six qualities. The server plays quality by the level of the opponent; the higher level increases the chance of green, blue, purple and gold quality. The thresholds and effects are described in mvp-rules.md.

#### Scenario: Bonuses of the Wearing
- **WHEN** heroes wear a green or rarer object
- **THEN** the skill gets a quality bonus. When you take it down or break it, the bonus disappears. Backpack, exchange and retention keep the quality assigned.

#### Scenario: Repeat of the event
- **WHEN** customer repeats confirmation of production
- **THEN** the quantity of money and items does not increase again.

### Requirement: Inventory and Economics
The MVP SHALL have a limited backpack, gold, conventional trophies, medicinal potions, weapons, second-hand shield, armour kit and accessory slot. The hero chooses to buy and equip. The code checks money and capacity.

#### Scenario: Lack of funds
- **WHEN** character chooses an unaffordable purchase
- **THEN** the transaction does not apply, the available options are recalculated

### Requirement: Wear and blacksmith
The server SHALL keep the strength of the equipment worn and removed; a successful conventional or special physical strike wastes the strength of the weapon; the damage incurred wastes the strength of the clothing and shield; change of owner and retention maintain strength.

#### Scenario: Breakdown
- **WHEN** the strength of the wearer drops to zero
- **THEN** the server immediately releases the slot, removes the object and removes the effect. The thing disappears from the 3D scene and the equipment panel.

#### Scenario: Repair and Replacement
- **WHEN** the hero prepares for the next hike with an empty slot or worn-out item
- **THEN** he can put on a whole spare item with its current strength, or get a basic replacement in a blacksmith.

#### Scenario: Sale of removed equipment
- **WHEN** the hero put on the update and kept the old thing in the backpack
- **THEN** he can sell it to a blacksmith or some other adventurer, and the price takes into account the balance of strength.

### Requirement: Exchange between adventurers
The guild SHALL have autonomous trade between the hero and the local adventurers, each partner having their own wallet, potions and slots for the items they receive, the deal being made at the choice of both parties and carrying existing money or things.

#### Scenario: Exchange without gold
- **WHEN** the hero wants a potion, and the free adventurer agrees to take a suitable spare item.
- **THEN** the hero receives a potion, the partner receives a thing with its strength, the wallets save the remains and the deal appears in the diary.

### Requirement: Expecting a self-exit
The free adventurer SHALL walk through the guild halls and return to the errand board while he waits for the day's foray to begin. At the board, he can start a conversation with another free adventurer or guild worker. Timer counts from 65 to 130 active seconds. At the end of the timer, the adventurer completes the current transition and begins preparing his errand. The hero can hire a free adventurer when he meets at the board.

#### Scenario: Tai is waiting for her sortie
- **WHEN** the waiting period for Tai has not yet expired and there is a free interlocutor nearby.
- **THEN** taia walks between the halls and can sit down at the table for a conversation, and when she's due, she goes on her errands if she's not hired by the hero.

### Requirement: Group trek
The hero SHALL go on a routine hike alone or with free companions from the guild. For epic and legendary purposes, you need two to three people with the hero. When recruiting, the missing roles are given priority: the tank, the doctor and the fighter. Satellites follow the hero and choose support in combat rounds. During the day, the purpose of the group raid in the Archives is to clear the dungeon.

#### Scenario: Help in combat
- **WHEN** battle-fight
- **THEN** the doctor can also restore the hero's health, the support is used in the same round, and when you return to a safe zone after a hike or defeat, the group disbands.

#### Scenario: A Hero in Front of a Rare Enemy
- **WHEN** A hero arrives at an epic or legendary goal.
- **THEN** the hero can go back to the bulletin board and assemble a group.

#### Scenario: Hiring and settling with a squad
- **WHEN** seekers agree to go with a hero
- **THEN** each person receives a fee from the hero's wallet. The amount for one is equal to the larger of two values: 12 plus the hero level with the 25 limit, or a fifth of the gold with the rounding up. The hero reserves the cost of a holiday in the tavern. Combat rewards and rewards for the task force executed are distributed among the participants.

#### Scenario: Re-exit with the same satellite
- **WHEN** heroes recruit a group after a general fight
- **THEN** experience and attitude are factored into the selection of candidates among the appropriate companions, the mercenary responds to the invitation himself, the requirements for roles, health and pay apply at each hiring.

#### Scenario: Satellite takes part of impact
- **WHEN** the hero is attacked in every third round or during a crushing blow.
- **THEN** the satellite that supports the satellite takes some of the damage, and its health is taken into account with continued support and recruitment.

#### Scenario: The band has fulfilled its goal in the Archives
- **WHEN** during the day, the group fulfilled the purpose of the order in the Archives, the hero can safely continue the fight and at least one satellite is combat-ready.
- **THEN** the group stays on the current mission, first, it performs the available accepted errands of the Archives, then it cleans the remaining rooms, and the goals are met, waiting for the change in the waiting room.

#### Scenario: Next Archives fight too dangerous
- **WHEN** in a group foray into the Archives, night falls, all satellites are eliminated or for the next battle there is not enough health or suitable equipment.
- **THEN** the group is retreating. The targets already met are available for delivery.

#### Scenario: Throw for the loot
- **WHEN** the lost object is distributed in the group
- **THEN** the hero and each companion are thrown from 1 to 100 without bonuses, the subject is received by the participant with the maximum result, and at an equal maximum, the winner is chosen randomly with equal probability among the participants with this result.

### Requirement: Self-medication
The hero SHALL choose treatment with health, supplies, cost and threat in mind. A hospital dressing costs 1 gold and restores to 5% maximum health. A temple prayer gives up to 10%, and a paid rest in a tavern to 15%. The values in HP are rounded down.

#### Scenario: Paying for the garment
- **WHEN** A wounded hero at a doctor can restore health and has 1 gold
- **THEN** the hospital restores up to 5% of maximum health and charges 1 gold. There is no charge when the hero is at full health, is waiting for healing, or has no money.

#### Scenario: Treatment on the hike
- **WHEN** hero is wounded away from the city and may use a potion, food or healing spell
- **THEN** it can restore health in an affordable way. The prana doesn't change.

#### Scenario: The Break Between Recovery Actions
- **WHEN** he prayed or restored his health.
- **THEN** the next 60 active seconds are not available for repeated prayer, paid rest and treatment from other sources. Trying to start a holiday does not write off gold, trying to use a potion does not waste it.

#### Scenario: Break on the potion cell
- **WHEN** there is a potion in the backpack and there is a break between treatments
- **THEN** the remaining bottles show the total break between treatments for [, the](../visual-direction/spec.md#scenario-recharging-items-in-a-backpack) recharge display. The bottle that you drink is decommissioned immediately. The last bottle releases the cell in the same update that applied its effect.

### Requirement: Special Potions of Local Traders
Each of the five merchants SHALL have their own potion, with a separate illustration, description and base price, and the on-duty merchant shows his product in the local assortment.

#### Scenario: The range of merchants
- **WHEN** character meets a trader at work
- **THEN** you can see the potion and its effect in the range.

| potion | Salesman | Price, anger. | Effect and reason for application |
| --- | --- | --- | --- |
| Millennium-leaf | Kudelya, herbalist | 14 | Treats to 15% for maximum health in severe wounds |
| Oak bark | Terenty, potter | 11 | Reduces incoming damage to 2 for 60 seconds before dangerous combat |
| Coal spark | Semyon, blacksmith | 12 | Increases the damage of attacks on 2 for 45 seconds before dangerous combat |
| Road wind | Glad, the crossing lady. | 9 | Reduces the time of transitions to 18% for 100 seconds, used before a long transition in the open air |
| Clean head. | Agatha, innkeeper. | 7 | Takes off the hangover |

#### Scenario: Self-purchase and use
- **WHEN** the hero or the self-adventurer reaches the third level and meets the seller with free space and sufficient gold.
- **THEN** the character can buy the right potion and drink it in the right situation. The purchase and use appear in the character's diary. There are no more than two self-purchased special potions in the backpack at the same time. Special potions use general recharging. The long-lasting effects of special potions act one at a time.

#### Scenario: The treatment by day
- **WHEN** the injured hero needs to be restored during the day.
- **THEN** he chooses an available potion, a hospital dressing, or a prayer, and the next potion is available during the day.

#### Scenario: Empty wallet
- **WHEN** hero in a safe zone without gold, has at least half of his health and can go camping
- **THEN** he sells available trophies or goes hunting mobs by the creek and sells their trophies when he returns, and if he's seriously injured, he can use free prayer first.

### Requirement: Defeat without a dead end
Defeat SHALL take the hero to the hospital with the usual penalty and memory. Through 60 active seconds, the hero recovers free of charge with 1 HP. Resurrection maintains an effective break between treatments. After returning to consciousness, the hero chooses further recovery.

#### Scenario: No money and no health
- **WHEN** the hero loses and can not pay for the rest
- **THEN** he comes to his senses with 1 HP without debt and can go to the temple for free prayer.

### Requirement: Repeated awards
The rewards SHALL belong to a particular fight, errand or call; the boss is available in new visits, and the first pass reward is given once.

#### Scenario: Boss's replay
- **WHEN** hero defeats boss in new approach
- **THEN** receives the usual re-extraction without repeating the unique first award

### Requirement: Gaming and visual slots
Equipment SHALL have main_hand, off_hand for cover-shield, outfit for a set of shirts, pants and boots and accessory. Outfit is one economics item with three visual components and a landing profile. The kit is removed upon replacement or breakdown. The item is stored in the slot and the entire starter kit removed is available for sale.

#### Scenario: Replacement of the kit
- **WHEN** the hero decides to buy armor or pick up armor better worn
- **THEN** one transaction replaces outfit and its three visual parts; the body is not left without clothes

#### Scenario: Equipment found wearing
- **WHEN** the hero chooses to pick up an improvement and there is a place in the backpack for the removed thing.
- **THEN** the server puts the find on, puts the filmed thing in a backpack, updates the damage or armor, and adds the entries of the find and equipment to the diary.

#### Scenario: Spare gear
- **WHEN** the hero picks up an object equal to the one he wears in character, and there is a place in the backpack
- **THEN** the find occupies a separate cell, and in the city, the hero can sell it.

#### Scenario: Both hands occupied
- **WHEN** in the main hand battle-able bow, crossbow, two-handed axe or halberd
- **THEN** the second hand object is retained, and its characteristics, block wear and display are disabled while the main weapon is in both hands.

### Requirement: Ammunition
The bow SHALL use arrows, the crossbow must use bolts, the sling must use stones. The hero and the satellites are kept separate from the backpack cells. The market court sells 12 arrows for 4 gold, 10 bolts for 5 and stones for 16 for 3. The client shows the rest in the backpack and the weapons, and the market shows the price and size of the pack.

#### Scenario: The Last Projectile
- **WHEN** shooter spends last projectile in resolving attack
- **THEN** the weapon is moved to the backpack when there is space, and when the backpack is full, the weapon remains in the slot without combat bonuses.

#### Scenario: Round without a shot
- **WHEN** shooter defends or the opponent leaves before the shot
- **THEN** stock is not reduced

### Requirement: Backpack and transactions
The backpack SHALL contain 8 cells. The same trophies and potions occupy stacks of up to 5 units. Every piece of equipment occupies the cell and retains strength. With six or more busy cells, the hero in the safe zone unloads the backpack before the new hike. He sells spare gear in the forge, and "Evidence" rents out to a working blacksmith or auctions off according to the rules for the sale of trophies. Outside the safe zone, the filled backpack does not interrupt the hike by itself.

#### Scenario: An important find with a full backpack
- **WHEN** A strong improvement or valuable rare item is found away from the merchant and the hero chooses to take it.
- **THEN** the hero can free the cell with the least valuable trophy or spare item, the potions are not thrown away, the write-off and the receipt of the find occur in one action and are recorded in the diary.

#### Scenario: A common find with a full backpack
- **WHEN** the value of the find does not justify the loss of space.
- **THEN** the hero leaves the find and continues the campaign

### Requirement: The Life Cycle of the Order
The game SHALL lead the main order, the side goal and one accepted order from the tavern in line. The order has a stable identifier, level, rarity and reward. Statuses reflect availability, acceptance, execution and delivery. The client shows current goals and five recent orders submitted.

#### Scenario: Selection of the underground order
- **WHEN** character is suitable for the minimum level, rank and conditions of exit in the dungeon
- **THEN** the guild can commission a search for a document, a sweep of a room, or a victory over a boss, and a new assignment gets a character level.

### Requirement: Permissible level differences
The hero and independent adventurers SHALL take new assignments with a difference of no more than three levels in both directions.

#### Scenario: Level checks when taking
- **WHEN** 12 character of the level receives a rank-permissible order of the 9 or 15 level or sees an outdated sentence of the 8 or 16 level
- **THEN** the assignments of the 9 and 15 levels are accepted. The assignments of the 8 and 16 levels are not accepted.

### Requirement: The queue of the errand from the tavern
The game SHALL keep one accepted errand from the tavern while the main errand is in effect.

#### Scenario: A Tavern Commission
- **WHEN** the hero accepts the offer in the common room with the current main assignment
- **THEN** tavern order is maintained and becomes the main one after the previous one

### Requirement: Local assignments
The hero SHALL receive local errands from the residents and submit them to the specified NPC. The magazine shows the source, purpose, place of surrender and status separately from the guild contracts. The simulation confirms acceptance, execution and reward. Progress is saved when returning home and loading the world. The first case is available after the training assignment. The hero can continue the local business after exceeding the recommended level.

#### Scenario: Local case under a valid contract
- **WHEN** the hero learns about the ford while he has an accepted guild contract, and decides to do the crossing.
- **THEN** the hero can take the assignment from the caretaker and receive the award there, the guild contract retains its status and is again available on the next target selection.

#### Scenario: Continuing after rest
- **WHEN** the hero found the quest object and returned to be treated before the delivery of the local assignment
- **THEN** the subject and status of the assignment are retained, and the next time you visit, the questor accepts the subject and gives you the reward once.

#### Scenario: One-time case after city commission
- **WHEN** the hero has passed a repeated city assignment and a one-time local case is available to him
- **THEN** the hero can choose a one-time case during the pause between repeated orders, if the conditions of the sortie are met and he has not recently postponed it.

#### Scenario: Finding before meeting with the questore
- **WHEN** the hero has already passed orders, fits the level for the local business and independently found the card on the upper working out
- **THEN** the time sheet counts toward the quest. Gleb can accept the result as soon as the hero meets him. Repeated inspection and reloading the world preserve one copy of the item and one reward entitlement.

#### Scenario: A Case With Several Testimonies
- **WHEN** the hero accepted Savva's order for the crossing and took an extract at the Market Court
- **THEN** the order remains active and leads to the log at the booth, and the extract and the order ID are saved after the booth is loaded.

### Requirement: Leads and open paths
The hero SHALL learn about local affairs from conversations and rumors or discover them on the way. Known leads and open routes are saved. Map and diary show discovered goals and open paths. Completed cases can open a route, a service or a new errand.

#### Scenario: Opening the Path after surrender
- **WHEN** hero takes an errand at the crossing and later loads the same world.
- **THEN** the map and diary show an open shortcut to the forest, which the hero can use in his next foray.

### Requirement: Starting Rules of Battle and Development
The balance sheet SHALL use the mvp-rules.md table: health, intervals, damage, ability, experience and price. These are versioned initial values, unproven balance. The reward for the opponent is given once by encounter_id, the defeat deprives the 10% of gold rounded down, but not objects / quest tokens.

#### Scenario: The Defeat of the Poor Hero
- **WHEN** gold is zero
- **THEN** he doesn't get a debt, he wakes up in the hospital and keeps his gear.

### Requirement: After the first boss
The first victory SHALL mark the completion of the demonstration cycle, show a short score and issue a unique award once. The world continues autonomous re-camps / assignments; there is no forced new game and no additional region.

#### Scenario: Replaying the game
- **WHEN** the first boss is already defeated.
- **THEN** heroes can continue their normal activities without a unique reward.

### Requirement: Levels and experiences
The hero SHALL progress to 100 level. The threshold for moving from the current L level is 40 × 1,5 ^(L − 1) rounded up. As you increase, you retain the rest of the experience. From the 20 level, the threshold is calculated for more than a day of active campaign. Skills and maximum health continue to grow according to the rules of development.

#### Scenario: Experience after the old limit
- **WHEN** hero loads with experience accumulated at the previous limit
- **THEN** new thresholds are applied, available increases are counted and the balance is retained

### Requirement: Scaling the sortie
The server SHALL record the level of forays at the entrance. It is equal to the level of a solo hero or a rounded up sum. 75 percentage of the average group and 25 the highest percentage. Archival dungeon available at levels 5–25 Dvorf Fortress - on the levels 30–50. Boundaries are inclusive. Opponents of the Archives get a level of sortie. In the fortress, the level further increases with depth in the range. 30–50. From the level of sorties depend on opponents and prey.

#### Scenario: Elite opponent and boss
- **WHEN** the player meets the enemy in the Archives or Dvorf fortress
- **THEN** the enemy has elite parameters and a mark on the combat card. Health and damage increase with the level of raids. Named bosses have additional health margin and stronger attacks. Special skills and requirements for the group depend on the meeting.

#### Scenario: The hero outgrown the dungeon
- **WHEN** A hero above the zone limit defeats a normal opponent or opens a chest.
- **THEN** winning and opening are counted, and the mining and usual rewards of the zone are not accrued.

### Requirement: Preparation for the descent
Before entering the Archives and Dvorf Fortress, the hero SHALL check the health, reserve for retreat, suitability of weapons and clothing and the presence of at least one potion. Minimum health is 50% for the Archives and 80% for the fortress. The strength of weapons and clothing must exceed 4. Small arms require at least one projectile of the appropriate type.

#### Scenario: Preparation instead of descent
- **WHEN** the hero does not pass the test on the approach to the entrance
- **THEN** he delays his descent, keeping his assignment, and he can treat, trade, run a safe city errand, or get supplies from a health-saving hunt.

### Requirement: Ambushes on the surface

Hostile creatures SHALL wait out of the way. Out of hiding, they attack passing heroes and mercenaries if they see their way to their destination. At night, the radius of detection is greater. In a night attack, the hero chooses to flee to the nearest available shelter. Roads, the city and the guild interrupt the attack and the chase.

#### Scenario: Route interrupted by ambush
- **WHEN** A hero or self-employed mercenary defeats an enemy in a daytime ambush.
- **THEN** he can take the prey and continues on his way to the former goal.

#### Scenario: The Injured Citizen
- **WHEN** the enemy attacks the citizen in the open area
- **THEN** the event is displayed in the diary, the citizen goes to the hospital while he is being treated.

### Requirement: Fighting with bosses
Bosses SHALL be protected by an ally, legendary bosses must be given a stronger shot, epic bosses are treated until the attacking help interrupts treatment.

#### Scenario: Protection from the legendary blow
- **WHEN** boss prepares crushing blow
- **THEN** hero stand or satellite assistance in defense reduces damage ability

### Requirement: Blessings and curses
Prayer SHALL have a 1-in-4 chance to grant one temple blessing for 300 active seconds, replacing the old one. A healer’s ward reduces incoming attack damage by 2 for 180 active seconds. A mage’s focus adds 2 to the hero’s attack damage for 180 active seconds. A boss hit has a 1-in-4 chance to curse the hero if the curse slot is free. Temple, party, and boss effects use separate slots.

#### Scenario: A pause with active effects
- **WHEN** the world is suspended or restarted with effect.
- **THEN** the remainder of the duration is maintained, and the countdown is resumed by active tics.

### Requirement: Pets and Training
A hunter SHALL shoot a bow and can tame a boar, a rat, or a rat. She pays for her guild training from a personal reserve outside the group. Ranks are 8, 16, and 24 gold. For winning a pet, a hunter gets one gold and can buy one rank for her hike. The pet and rank are retained. The rat adds damage, the boar mitigates incoming damage, the netopyr helps to break through defense. The protagonist develops her own class and skills.

#### Scenario: Paid training
- **WHEN** the hunter is free from the group and can pay the available rank.
- **THEN** the value is written off from her stock, and the diary indicates the payer.

### Requirement: Night card party in the guild
The hero and the self-employed SHALL be able to play cards at night at a table in the guild hall. The participant plays no more than one game per night. The game lasts 10 active seconds. It requires a free table, two participants in the guild room and time until dawn.

#### Scenario: Selection of the bet
- **WHEN** two players ready to play
- **THEN** they're betting on 2 gold over their overnight stock, one trophy or a spare piece of equipment of comparable value, they have to have a place to win, and the equipment they wear and the healing potions don't play.

#### Scenario: Winning and draw
- **WHEN** participants draw one card from a common deck.
- **THEN** the big card determines the merit. The winner gets the opponent's bet and keeps his bet. With equal dignity, each keeps his bet. The transfer of equipment preserves rarity and strength.

#### Scenario: Hero is going to the guild
- **WHEN** A healthy hero chooses an early visit to the guild and there is plenty of time before dawn.
- **THEN** the visit is given priority over the voluntary overnight stay, and one freelance mercenary in the room with a suitable bet keeps the opportunity to play with the hero while the visit remains possible.

#### Scenario: Keeping the party alive
- **WHEN** player rereads the journal or downloads a save with a batch
- **THEN** the log shows the participants, both cards, bets and the result, and the re-read and download do not transfer the second time.

### Requirement: Services at night
At night, the hero and self-employed mercenaries SHALL have access to prayer, the sale and repair of equipment from the blacksmith and the dressing with the doctor according to the availability of the place and specialist.

#### Scenario: A blacksmith or a doctor on duty
- **WHEN** the hero or mercenary asks for a favor at night
- **THEN** the blacksmith takes his spare gear and repairs the worn-out equipment while he's in the blacksmith, and the doctor dresses it while he's in the hospital, and when the specialist leaves, the service is unavailable and the gold is not written off.

#### Scenario: The Open Temple
- **WHEN** A hero or mercenary comes to the temple at night with an accessible prayer.
- **THEN** he may pray during the rest of the caretaker.

#### Scenario: Closing of the Market Court
- **WHEN** nightfall
- **THEN** the auction closes before dawn, new lots and bets are not available, existing lots and bids are saved until morning, and trading time does not go at night.

### Requirement: Priorities for independent missions
The hero, the adventurer and the self-employed SHALL prioritize the hunt on the surface, selecting safe hunting spots and bypassing targets already occupied by other hunters, and the hired satellites follow the group's route.

#### Scenario: A routine sortie
- **WHEN** the character is ready to hunt and chooses the next route.
- **THEN** it goes to the surface. After three victories on the surface, it can go to the Old Cellar for a short time, if it's safe to go down there and the target is free. The new countdown begins on the descent.

#### Scenario: Quest of the Great Dungeon
- **WHEN** the character has a large dungeon available, including with an active assignment
- **THEN** for a new foray, you need at least six surface victories after the last entry, sufficient health and supplies. For a group foray, you need satellites. The counter is stored between visits and reset at the entrance.
