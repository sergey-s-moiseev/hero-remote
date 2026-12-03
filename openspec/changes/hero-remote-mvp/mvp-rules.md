# The Initial Rules of MVP

2026-11-27.5: The initials are locally based, and the mandatory invariants are described in capability specs, and the custom keys version changes when the battle balance changes.

## Simulation and combat

Tick of the 250 server ms of active time. The phase order is set in simulation-runtime. One logical choice per character; any answer is validated by choice dependencies, not by equality of global world revision. An extraneous event does not require a new request.

The minimum visual duration of a round of 1,5 is active second; the waiting for all decisions is limited to 3 seconds of real monotonic time, after which the missing decisions are replaced by defense. While one participant is waiting, the whole encounter does not attack; the rest of the world continues to act. All participants' requests use one snapshot and do not see each other's choices. When changing the composition / threats, decisions are rechecked without extending the deadline. The late response does not apply to the next round.

Round order: expended and defended → escape → remaining participant attacks → total damage → simultaneous defeats and rewards. The successful escaper does not do or take damage to this round. A failed escape leaves him vulnerable. Defense reduces damage in the current round on 50%, rounding down. Escape succeeds with the probability of 0,6 over server RNG. Each participant does one action; the last chosen tactic allows several rounds to meaningful change, does not require AI for each stroke.

The protagonist has a 100 HP, 20 gold, 1 level, 8 damage roller, 1 protection cover-shield, basic clothing and one potion. A normal attack falls without an additional throw. After protection and armor, the attack hits at least 1 damage.

| Opponent | Health | The campaign damage |
|---|---:|---:|
| Training stuffed | 30 | 0 |
| Forest slug | 45 | 7 |
| Wild boar | 42 | 8 |
| The grumpy mushroom | 48 | 6 |
| Skeleton scout | 55 | 9 |
| Mimic | 42 | 7 |
| Cave-snack | 33 | 6 |
| Pipe rat | 37 | 7 |
| Printed golem | 50 | 8 |
| Shift boss | 140 | 9 |

The chest gets a visible closed view at the entrance to the room. Through 6 ticks, the hero chooses to open or circumvent. The result of the opening is determined by the seed of the world, the ID of the approach and the room. One of four equally probable branches leads to facial expressions. After victory, the body remains in the scene until the end of the 40 ticks of active time since victory.

The group includes a hero and up to two satellites. For epic and legendary purposes, at least one satellite is needed. The role is determined by the class of the hero or companion. Varya and Myron play with tanks, Klim heals, Tai and Lada do damage. Recruitment takes into account the missing roles. In the round, the satellite may add 2 damage to the enemy1 against the defender) or absorb 1 the unit of incoming damage by hero. The doctor may instead restore to 3 HP before enemy damage. The enemy attack is a minimum. 1 damage. If you successfully escape, support in the round is missed. The enemy chooses actions against the hero, and the satellites provide support.

The potion restores 4% to maximum health and takes action. Training and equipment bonuses can elevate treatment to 5%. In full health, the potion is not available. The ability to use cooldown in 3 completed combat rounds. When you die simultaneously, you first accrue reward for the enemy. Outside of combat, the graph sets the connections of areas and rooms, and the server calculates the trajectory, position and time of arrival.

## Development and specialization

A common enemy is awarded 10 experience, a boss 50. Experience per assignment depends on level and rarity. Hero develops to 60 level. Increase expending the experience threshold and adds 5 to maximum health. Previously accumulated experience is applied to download save.

The hero gets a point of characterization for each level, including the first. The first point is distributed as the world is created. The further allocation takes into account the temperament, experience and initial inclination randomly assigned to the creation. The strong preference developed by experience reduces the impact of this inclination. After reaching the level of 3 or completing three trips, classes associated with his highest characteristic are available. With equality of points, the hero chooses the appropriate class himself. The choice can be postponed twice until the next return to the city.

| Characteristics | Class class | Skill. |
|---|---|---|
| Muscles on the invoice | Call knight. | A heavy blow. |
| A sense of wonder. | Household magician | A household spell |
| Sleight of hand | Loophole specialist | A cache |
| Kindness to the painting | The doctor on the warranty card | Urgent dressing |
| Sleight of hand and experience with animals | Hunter with the beast | Distraction |

Muscles reinforce a conventional attack and a hard punch. Sense enhances the spell. Skill increases the chance of escape. Kindness increases the bandage. Active techniques are restored four rounds to modifiers. Skill is enhanced at first, second and third ranks after 12, 32 and 64 successful applications or findings.

- **A heavy blow.** it depends on the strength of the hero. Ignoring from 2 before 5 units of armor and receives more 1 unit of damage per rank.
- The **household spell,**, is studied in the guild. Against the defense rack, the spell saves from 4/7 to 6/7 the original damage until the armor and defense bonuses are deducted. At the third rank, the rack stops reducing its damage. Each rank also gives the 1 a unit of damage.
- **The cache of** brings the owner of 2 gold for winning the award and 3 for an empty chest. Each rank adds 1 gold. Stuffed up, tame and no-reward meetings are excluded. Each find is visible in the diary.
- **Urgent bandaging** restores 14% to 23% maximum health to increase for Kindheart and Equipment. The baseline with this increase is 28%. In the bandaging round, the damage is halved. Bandaging takes into account the total break between treatments. Ally bandaging adds 2 to health per rank.
- **Distraction maneuver** reduces the damage by a quarter in the round of application. The attack in the next round bypasses the defense rack and adds damage from 2 to 8. From the second rank, the reception is restored three rounds.

The knight wears heavy weapons, shields and armor. The magician wears staffs, wands, magic tricks, grimoires and fabric clothing. The loophole specialist wears light blades, small arms, round shields and light armor. The doctor wears staffs, maces, lanterns and fabric clothing. Accessories and basic handicrafts are available to all.

If the hero prefers a different class, he can redistribute all the performance points in the training room and change the class for 25 gold. Between the dumps must pass 24 hours of real time. Incompatible things go into the backpack with the preservation of quality and strength.

The first boss completes the demonstration cycle: the trek result and the unique 50 gold award once. Then the same offline classes continue. The new region, no game-locked credits and no forced reset.

## Objects and economics

Equipment slots include weapons, shield, clothing kit and accessory. Shirt, pants and shoes count as one set. Replacement retains the kit until a new item is selected.

The backpack contains 8 cells. A stack of identical trophies or potions holds up to 5 units. The removed gear takes up each cell and retains the remainder of its strength. The worn, gold and quest tokens are stored outside the backpack. With six occupied cells in the safe zone, the hero first sells trophies or extras. On the hike, a valuable find can replace the least valuable suitable stack or spare item. Potions are protected from throwing away. The residues exist until the end of the hike.

| Subject matter | Purchase | Selling at full strength | Effect or source |
|---|---:|---:|---|
| A common trophy. | — | 2 at auction before premium | Ordinary victories and chests |
| potion | 10 in the tavern, 7 at the adventurer | 3 in a tavern | Restoring 4% to maximum health before bonuses |
| Starter gear | 6 roller, cover and clothing by 5 | 2 | The first set is given out when you create a hero. The blacksmith replenishes the empty slots. |
| Improved roller-roller | 30 in the forge | 7 | Basic damage to 10 |
| Improved clothing | 30 in the forge | 7 | +1 armor |
| A chopped roller | — | 9 | Basic damage 11 Forest opponents and the pipe-rat |
| The watchman's armor | — | 9 | +2 armor: Skeleton scout, printed golem, boss, facial expression or ordinary chest in the Warehouse of forms |

A grey trophy appears after each victory. Equipment gets quality by a separate throw from 10 000 values. For quality above gray, the threshold from the table is multiplied by the level of the opponent and divided by 5. The level of the stuffed one is equal. 1 slug and boar 2 , mushroom, skeleton and facial expressions 3 , slug and golem 4 rats and bosses 5. For equipment from the chest, a level is applied 4. The test goes from gold to white, the gray result covers the rest of the shots.

| Quality. | Colour | Chance of this quality or higher at 5 level | Skill bonus |
|---|---|---:|---:|
| junk | Grey | 100% | 0 |
| Normal. | White | 50% | 0 |
| Unusual. | Green. | 20% | +1 |
| Rare. | Blue | 5% | +2 |
| Epic. | Purple. | 1% | +3 |
| Legendary. | Gold | 0,1% | +5 |

The weapon adds a bonus to the usual attack, strike and magic. The shield absorbs additional damage when "protection" is applied. The clothing kit increases the treatment with the potion. The bonus acts while the item is on. The enemy level changes the golden chance from 0,02% at 1 level to 0,1% at 5-m.

Green and rarer things come out after a suitable throw, gray and white things come out if they improve gear, or if the sum of seed and the number of hikes completed is multiples of four, the gear is queued for prey before trophies, and the shield lid can come out after defeating a stuffed or a not-torch.

The maximum strength of the weapon is equal 32. The other hand and the clothes. 40 accessory 48. A casual or special physical blow is spent 1 the weapon's strength. Any loss of health from an enemy attack is spent on 1 the unit of strength of shield and clothing. At zero, the object is thrown away and the slot is freed. The basic damage of an unarmed attack is equal to 4. An empty slot of shield or clothing gives 0 armor. Outside of the battle, the hero compares what he wears with a backpack and chooses the best serviceable item for each slot, taking into account the class. When replaced, both things retain quality and strength. A blacksmith repairs objects with one deal with a strength of not more than half, starting with the most worn. Za. 1 gold is reduced to two units of strength. With an empty slot, the blacksmith issues a basic replacement for an available amount up to the nominal price.

Payment for equipment on sale is equal to the sum of face value and quality bonus multiplied by the share of remaining strength, rounded up and a minimum of 1 gold. Every adventurer starts with the same equipment, configured gold, and one potion as a new hero. In one transaction, the blacksmith buys all the spare equipment, the adventurer takes a budget-friendly lot for one item for a free slot, and the innkeeper buys a supply of potions in excess of one. The hero without potions can exchange a spare item worth at least 5 for one potion.

If the innkeeper is there, she talks to the hero about a room in the common hall before climbing. Rest in a room on the second floor of the tavern is worth 5 gold, lasts 30 active seconds and restore to 15% maximum health. Damage or exit interrupts the rest and returns payment once. Defeat takes away 10% gold rounded down. Items and tokens are saved. Through 60 active seconds after the defeat, the hero wakes up free of charge in the hospital with 1 HP. The doctor's dressing is standing. 1 gold and restore to 5% maximum health.

When buying a potion or optionally improving at the blacksmith, the hero keeps 5 gold for rest, and when he has space, he picks up trophies, the first potion, and equipment of rare or higher quality.

The hero leads the main task, can get a side "Print under guard" and keep the accepted tavern order in the queue. A hero and an independent adventurer take a new assignment with a difference of up to three levels inclusive. Underground targets require a minimum level and rank. When issued, the underground target receives the level of the character. The basic award of the main order is 8 the gold and the numerical rank, the side- 18 gold. The underground target adds two golds for each definition level and four for each acceptance level above it. Each of these levels also adds 5 experience. Quest tokens are stored outside of commodity transactions. The scribe accepts all prepared basic and side reports in one visit. Gold and experience accrue whenever the backpack is full.

| Order of assignment | Level of definition | Rareness | Basic experience |
|---|---:|---|---:|
| Fighting a stuffed man | 1 | Normal. | 16 |
| The monster on the edge | 2 | Normal. | 20 |
| Archive extract | 3 | Normal. | 24 |
| Calling the archives chief | 5 | Legendary. | 55 |
| Missing statement | 4 | Normal. | 29 |
| Seal under guard | 4 | Epic. | 38 |
| Warehouse inventory | 3 | Normal. | 22 |
| Remove the guards | 3 | Normal. | 27 |
| Who lives in a cistern? | 4 | Normal. | 29 |
| The pump is silent. | 5 | Normal. | 34 |
| Latest audit | 5 | Legendary. | 52 |
| Candle underwater | 5 | Epic. | 46 |

Repeated local assignments are available starting from the third level after the first surrender in the guild. New cases are assigned to the NPC from different parts of the map. When selecting the next Questor, priority is given to the person to whom the character has not given the job the longest. Every Questor has his last assignment. A Measure of Trust gives him his last assignment 20 experience 7 gold, "Who's been transported." 26 experience 9 gold, "Stones on the Border." 30 experience 11 gold. The Questor assigns the order to the level of the recipient. With local selection, orders alternate, the initial version depends on the seed world. S. 26 The “Two-Fourth-Two-Stop” is available for 72 experience 23 gold, "Coal for the quarries" for 68 experience 22 gold and the "Transfer for Healers" for 78 experience 25 gold. For each level of assignment beyond 26 still 3 experience 1 gold. After the surrender, the hero waits for two completed hikes to the next local assignment. If the ready-made foray has not yet begun, the hero can postpone it twice until the next campaign.

## Personality, memory and habits

Five traits have a 0–100 scale. The traits, the oddities, the sociability and the caution are reproduced from the seed world and the character ID. The initial sociability and caution are in the 25–75 range. The hero's life priority is determined by the seed, the mercenaries and the named NPCs are given in the catalog. The names of the characters do not define the profile. The oddities are selected from the author's list. For example, interest in spoons is factored into the matching tag of the find.

The relationship to each friend is kept separately and begins with 50. The basic change after the joint victory is +6 after defeat −3 and after the hero's retreat −1. The enemy's flight has a basic change 0. If a hero or mercenary completes the victory with a third or less health, the mercenaries who value training will receive a reward. +1 instead +6. For a mercenary who appreciates mutual assistance, his own cover or treatment of the hero gives more. +3 to the evaluation of the overall battle. Confirmed assistance may add +2 to the attitude of the hero once for the kind of help from a particular companion in the bout. Conversation adds +1 , and the conversation when issuing an award or forming a group adds +3. Values are limited by scale 0–100. The relationship to God is taken into account separately.

Fear and confidence begin with 50. Failure increases fear of 15 reduces confidence in 10. Winning reduces fear by 5 and increases confidence in 5. The hero in the city, every indicator comes back. 50 on 1 point 10 active seconds. Survivor of NPC attack fears grow 10. Successful selection increases your preference for 2 , failure reduces by 1. Scales are limited by range 0–100. One observed event is recorded in the memory of the hero once.

Trust in God begins with 50. The basic reaction to the sign depends on the interpretation. Approval and testing give +1 , the call for change makes −1 It's a strange sign. 0. The change in the trial further takes into account the difference between courage and fear. Treatment for health is not higher than half and the battle amulet is added +2. A negative sign with such health subtracts 1 If the hero didn't see it as a test. Starting with the third sign of the last 60 active seconds are subtracted. 2. Added to the amount is the reproducible spread from −2 before +2.

Summarized. 30 seconds of visible active session +1 trust in the next victory or delivery of an order, including recovery from scratch. After the calculation, the countdown begins again. The counter is common to tabs. The hero may associate the outcome with the last appropriate interpreted sign 60 active seconds. For a sign in battle, the outcome of the same battle is needed, for a sign outside the battle, the exit is needed in the same place. Basic changes in trust in success and defeat respectively +2/−2 for approval, +2/0 for testing, +2/−1 to call for change and 0/−1 for an incomprehensible sign. Added reproducible spread from −1 before +1. Each associated sign is counted once. For a full day of real-time without visible activity or accepted sign, the hero loses 5 trust to the minimum 0. Recession resets the accumulated observation time and is taken into account on pause.

Beliefs are limited to a closed catalog of links: place/type of enemy/action/divine sign. DecisionProvider chooses the interpretation of the sign; Python stores sources and counts confirmations. You can not execute free text of the belief as a command. 3 confirmations fix the connection, 2 contradictions are returned to doubt. Before consolidation, this hypothesis can also be in context with the appropriate mark.

Memory: 12 of recent episodes, 20 of important, 10 habits, to 5 episodes in a decision request, and to 3 of related episodes in a replica request. Milestones are compact flags separate from the limit. The journal is stored by 30 of calendar days; important memories contain their own factual snapshot. Relevance is sorted by target/participant tag match, importance, prescription. The full diary is not used as a model memory.

Habit Key: situation family, target type, risk, HP range0–25/26–60/61–100% with accurate verification of conditions), availability of exit and potion, current purpose, version of the rules and equipment. 3 successful model-confirmed repetitions in different episodes form a habit. Success is determined by the initial goal, not the size of the profit. 2 unexpected outcome in a row or a new linked sign turns it off. Revision of a familiar safe situation once per episode: p = clamp(0,02 + 0,06 × curiosity/100 - 0,02 × stubbornness/100, 0,02, 0,08). This is a new solution, not a random team.

## divine prana

While the prana is smaller than 25, the hero loses the 1 trust point for every five active minutes. The pause freezes the countdown, saves it between sessions, and replenishment to 25 or higher resets.

Start and maximum prana. 100. Both signs stand. 25 prana. The general break after the accepted sign lasts 15 active minutes. Free prayer in the temple gives you a chance to 32 pranas multiplied by a fraction of trust and rounded up. Prayer takes up 8 tics and restores to 10% maximum health. In the next iteration, the hero chooses to pray for a personal motive at any stock of prana. With zero trust, prayer is available, but prana is not accrued. Rest in the tavern restores to 15% maximum, dressing in the hospital until 5%. Limits in HP are rounded down.

After prayer or restoration HP for the hero, there is a general break 60 active seconds. Until its end, the server does not start paid rest or bandage, does not consume potion and excludes treatment from positive signs and satellite assistance. Interrupted rest does not start a break. Resurrection maintains an effective break. Saving transfers the remaining time between sessions.

The game day consists of 6 active minutes of the day and 4 active minutes of the night. The watch on the mini-card shows 06:00 at dawn and 18:00 at dusk. The time inside each phase is calculated by the ticks of the world. The paid sleep in the tavern can begin if it ends by dawn. In the daytime, the hero can buy and use potions, be treated in the hospital and pray. With an empty wallet and at least half his health, the hero earns by selling trophies. If there is nothing to sell, he chooses an affordable place for health and employment.

With health above 15%, the hero can go camping and start fighting during the break. With 15% in health or below, he waits for treatment in the safe zone or retreats if he has not already entered the fight. The fight already begun continues according to the rules of the round. Outside the fight, the hero drinks a potion before another collision.

In an active session, the server chooses from eight positive or seven negative effects. Rest and recovery limit the choice to the base effects. The numerical effect is multiplied by the trust share and rounded up to a whole unit. Potions are available from 25 trust, the gift of equipment from 50. In the absence of an applicable effect or zero trust, prana remains the same. The hits consume temporary combat effects, and the delay from the wind is counted by active tics.

The effect, write-off and start of the general break are kept atomically. Revision takes into account the specific result and the current intention. When DecisionProvider is unavailable, expiration or budget exhaustion, the hero reacts by local policy. Re-delivery returns the original result. [specification of prana](specs/divine-intervention/spec.md) describes the criteria of the catalog and reaction.

The arena call is available next to the signs with a stock of 75 Prana after recharging. The call debits 75 Prana, reduces confidence and triggers a general break of signs. At the end of the fight, a separate three-hour recharging of the arena begins. The victory partially restores trust. The match conditions are described in the [arena specialization](specs/arena-duel/spec.md).

The habitation spends prana on active tics. The speed of the flow depends on the occupation of the hero. Each impulse is immediately consumed from 5 before 15 trust, regardless of the hero's response. Trust below. 15 the hero displaces the player and the remainder of Prana is reset. The natural exhaustion of prana completes the indwelling and stands 5 trust. [Specification of the dwelling](specs/hero-possession/spec.md) describes the panel, the dream and the search for hiding places.

## Session, loading and compatibility

One guest cookie opens one world. The server runs the simulation after the hero is created and continues it after the game is closed. When the server is launched, the saved worlds continue from the recorded tick. The visible finished tab extends the observation lease on 5 seconds. The concealment stops the lease of only this tab. Outdated heartbeat is ignored. The loss of the cookie deprives the browser of access to the world, and the simulation continues.

Checking checks web capabilities and client version; loading downloads the necessary resources and the snapshot; ready starts/renews the lease. Error shows the reason and repeat download without removing the world. 2–24 name visible characters, spaces at the edges are removed, control symbols/markup are prohibited, output is screened. Once created, the hero's independence and two usual signs are briefly explained. There is no build selection wizard.

The schema/rules/catalog versions are saved. In MVP, balance changes do not recalculate the awards issued. The structure change requires explicit migration with the backup; in the absence of it, the download is blocked. item_id of an unknown item remains quarantined and not sold; its validated characteristics are retained only under a compatible scheme. Visual replacement is a compatible base model, not a new reward. The catalog update changes the equipment version and disables the affected habits. If compatibility rules are violated, an understandable error, a silent hero reset.

## The life cycle of the world

The hero, five named mercenaries, name-calling city and regional NPCs and the boss are permanent. The boss is "back to the next shift" after defeat: actor_id and personal memory are the same, encounter_id and HP are new. The usual monsters of the field/forest/dungeon with a new spawn have a new identity. The hero's experience of the type of creatures is not lost.

The trek begins with the exit from the city, ends with the return/defeat. Only the beginning of a new trek restores the usual mobs of the training area. The dungeon approach begins with the entrance and ends with the exit to the city / defeat. The restart during the pause does not reset the rooms. The new approach generates a plan. The rooms and corridors studied are preserved until the end of this approach. The trunk opens after the room is cleaned and approached.

## Providers and cost

MVP: Jev is the main DecisionProvider; deepseek-flash is NarrativeProvider and DecisionProvider reserve. Jev gets Choice from the final catalog of compound options: option_id is displayed by code in action, motive and compatible interpretation of the mark. Dependent action/interpretation is not sent as independent questions. Normalized scheme general; confidence provider - diagnostic field, not hero trait and not an excuse to automatically ask another model.

DeepSeek for solutions: thinking disabled, response_format json_object, maximum 192 output token, short reason_code. For narrative: thinking disabled, maximum 256 output tokens, individual prompt and queue. JSON mode does not guarantee schema: Python checks types, id, additional fields and preconditions. No network tools and action chains. The query clearly requires JSON and an example format.

Route: allowable plan/habit → Jev → when the technical failure is DeepSeek reserve. No more than two attempts total to decision_id; if Jev has spent deadline, the reserve in the same round is no longer called. After three consecutive failures Jev - 60 seconds direct backup, then check the main on the next real solution. Success resets the bounce counter. Provider error limit allows reserve only within the general budget. Low confidence does not start arbitration. Late responses of the failed attempt do not apply. Policy change invalidates the applicability of the seconds of the direct backup in the new game, then the double checks the old one in the memory is removed in the game, but the old one does not performs the test in the new quality.

Decision timeout 3 seconds total, no more than two attempts within this timeframe; important non-combat milestones after failure wait for the next available attempt. Narrative timeout 5 seconds, without automatic repetition to the current event, a template instead of void. The interrupted request can be paid and remains in the account. The logs record model id/returned version, prompt_version, rules, usage, deadline, source model/habit/fallback. Calibrated confidence is not assumed.

Preliminary limits of closed pleist: no more 5 active worlds, 2 new guest worlds with one IP per day, 20 new worlds to be surrounded in a day; 4 parallel decision and 1 narrative request. Total environment limit for both accounts $5 per UTC day (including maximum $)2 Jev and $3 DeepSeek); limit of the active world0,10 real-time sliding hour for decisions and $0,02 for the text. Primary 80% limit of the world - disable research rechecks, the narrative translate into templates; Important decisions remain a priority. There is no new challenge at the hard limit. Public access is not included without these restrictions. Values are the fuses of the first test, not the assessment of production capacity.

The total cumulative limits are $5 Jev and $10 DeepSeek. The server terminates new calls before the reserve runs out when the next request exceeds the 95% limit. The confirmed costs and open reserves are recorded in the same log by provider.

Reserve the top cost of the actual provider: for Jev paid entrance; for DeepSeek, entry and maximum exit at the current tariff before sending. After responding, check usage; when timeout, maintain a conservative reserve until the provider's report or the end of the reporting period with a separate note. For unknown / changed tariff, do not open paid calls automatically. Cache reduces the actual cost, but is not required to comply with the limit.

At DeepSeek's public prices 2026-11-27 top estimate without cache: $0,30 /1M entry and $1,20 1M exit. 600 decisions 800 input 64 output token gives $0,19008 An hour. 20 textualize 1500/150 — $0,0126 An hour. This is a calculation, not a measurement: the first scenario exceeds the test decision limit.0,10 and requires a reduction in appeals or an explicit change in the limit. For Jev at $0,042 1M entrance and free exit are the same 600 × 800 token0,02016 An hour. With DeepSeek storytelling, an example is $0,03276 An hour without backup solutions and infrastructure. The price of the same choice through DeepSeek is higher here.; This is a reserve, not a stated savings. Sources and date of verification – references.md.

## Acceptance and unfinished experiments

12 situations: normal combat; low HP; chest; full backpack; repeated defeat; unfamiliar route; inaccessible path; trade; positive sign; negative sign; class choice; repeat boss. 5 profiles by dominant trait, 10 seed on Jev's core policy, three modes (new choice at each significant event; continuation of plans; plans + habits): 600 episodes per mode. A separate run of the same matrix for DeepSeek checks the admissability of backup policy; its results are not mixed with those of memory tests.

Invariants. 100% in scenarios: no duplicate rewards/debits, illegal actions, loss of preservation and discovery of unknown knowledge. Relative to the baseline mode, the completion of cycles deteriorates by no more than 5 p.P., the median duration - no more than 20%. Labeled pairs: bold/cautious – attack instead of escape at low HP; Self-serving / unselfish - a chest instead of bypassing with the same threat; Curious/conservative – a new route instead of a familiar one. The differences in profiles in these three situations are minimal. 20 p.p. in the expected direction; Repeated warning changes the share of revision at least by 15 p.p. If the hypothesis 3 × economy is not achieved, it is fixed, and not masked by idleness. The thresholds are revised only explicitly with an explanation after the first series.

Verification desktop goals: current Chrome and Firefox, 1280×720 and 1920×1080, a regular laptop with integrated graphics (a particular machine is recorded before the test), stable 30 FPS; initial boot ≤30 MB, managed game assets ≤100 MB per session. These are initial goals, unpromised results. The exact engine version, stand characteristics, font and final budgets after measurement remain tasks of the 2/8 phase, not open game rules.

## Catalogue, foray and pets

- The equipment contains 1000 procedural records in four slots. The material sets the level from 1 to 5, the finish changes the purpose and appearance, the quality of the trophy is stored separately. The chests give an item as good as unusual quality. Epic bosses give as rare, legendary - as epic.
- The raid level is fixed at the entrance. The group uses 75 percent of the middle level and 25 percent of the highest with rounding up. The archived dungeon is available at 5–25 levels, Dvorf fortress at 30–50 levels. The borders are inclusive. In the Archives, the raid level is limited to 5. In the fortress, the complexity also increases from floor to floor. The raid level determines the composition of opponents, their parameters and their production.
- The purpose of the daytime group raids at the Archives is to clear the dungeon. The errands taken take priority, then the group goes to the nearest aisle room with the opponents. The sweep continues until there are combat-ready companions and the hero can withstand the next fight with the equipment and health reserve for the escape. The night interrupts the expedition.
- For each item, the hero and the companions are thrown from 1 to 100 without bonuses, and at an equal maximum, the chance of receiving the item is the same for each participant with this result.
- The approach to the chest lasts 10 ticks and the return path of 8 ticks. The facial expression is determined independently for each room by seed, call number and place. In a cleaned room, the chest opens before leaving.
- The pet ranks are 8, 16 and 24 gold. The hunter pays from her stock outside the group. For winning a group with a pet, she receives one gold separately from the hero's award. The coach sells one rank for her own hunting trip. With active help, the rat adds damage to rank, the boar reduces incoming damage by rank, the nepotyr adds damage by rank against the defending opponent.
- The divine effects are divided into eight positives and seven negatives. Amulets and vulnerability are spent on two applicable hits. Wind delays the effect on the number of active tics equal to 18 plus double the hero level.
