# Modular characters and parody equipment: six slots and a wide catalog

## ADDED Requirements

### Requirement: Slots of the head and back
The catalog SHALL support six slots: right hand, second hand, clothing, accessory, head and back. The headgear should be attached to the head bone and hide the hair according to the rules of fitting; objects of the back should be attached to the spine behind the torso. The starter set should remain in the three previous slots.

#### Scenario: Empty new slots
- **WHEN** A new hero is being created.
- **THEN** the head and back are free, and the card shows six lines.

#### Scenario: The first headdress
- **WHEN** hero finds a pot-helmet
- **THEN** it's on the head, the hair is hidden by the rules, and the card has a line of head filled.

### Requirement: Reworking the head and back
The catalogue SHALL contain alterations `hood` (power 0 , magic, magic and healer, `cap` (power 1 protection, specialist and hunter, `helm` (power 2 , protection, knight, and `cloak` (power 0 , treatment, all classes. Skill bonus. `+1` rank 4 and above, it should also work for them.

#### Scenario: The Sorcerer in the Cap
- **WHEN** the magician wears a fourth-ranked `hood` rework cap
- **THEN** his magic gets a +1, and the knight can't wear it.

#### Scenario: The cloak for all
- **WHEN** any character wears a cloak-cloak tablecloth
- **THEN** hero treatment gets a rank bonus, and class doesn't matter

#### Scenario: Cloak landing
- **WHEN** the character wears a cape over his clothes or armor.
- **THEN** the upper part of the cape lies over the shoulders and covers the back
- **AND** the free edge wobbles in the wind.

### Requirement: Catalog size
The v2 directory SHALL contain at least 278 pairs "base × rework" with distribution by slots at least: right hand 72, second hand 44, clothing 46, accessory 48, head 22, spin 16, sets 30. All texts must pass the existing check.

#### Scenario: Inventory
- **WHEN** player opens "Findings"
- **THEN** silhouette counter is no smaller than 278, and among them there is a head and back

#### Scenario: Diversity of mining
- **WHEN** the performer drives eight worlds for six hours
- **THEN** in mining, there are pairs of all six slots, and no pair exceeds 2% of dropouts.

### Requirement: Class sets
The catalog SHALL contain five sets — one per class, six items each, one per slot; the items of the sets should always be 5 rank and quality "Legendary." The server should count the items of the set and give bonuses: 2 — +1 to the skill set, 4 — also +1 to the skill and +1 armor, 6 — class feature.

#### Scenario: The Ceiling of Power
- **WHEN** the performer compares the subject of the set to any thing of the same slot outside the set
- **THEN** the rating of the thing set is not lower, and with the bonus set - higher; things stronger set in the game there are no

#### Scenario: Two objects
- **WHEN** the magician puts on a staff and flask of the "Laboratory Regulations"
- **THEN** his magic gets +1, and the cards show the name of the set and the progression of 2/6.

#### Scenario: The full set
- **WHEN** the doctor collects all six items of the "Sanitary minimum"
- **THEN** its regeneration is 2% per minute, and the bonus is shown in the hint

#### Scenario: Removal of subject matter
- **WHEN** knight in full "Dress in uniform" removes the cloak
- **THEN** class features fade, bonuses of two and four items remain

### Requirement: Equipment properties by quality
Each newly generated equipment instance SHALL roll zero properties at Junk and Common quality, one at Uncommon, two at Rare, three at Epic, and four at Legendary. The general pool SHALL include 50 additional properties alongside the existing origin rules. The separate pool of 50 rare properties SHALL supply exactly one of the Epic or Legendary item's property slots.

#### Scenario: Rare property on an Epic find
- **WHEN** the hero finds a newly generated Epic item
- **THEN** the item receives three properties, including one from the rare pool
- **AND** the item card lists them under Properties and labels the rare one.

### Requirement: Applying equipment properties
Equipment properties SHALL change the simulation and contribute to equipment comparisons when their conditions apply. Conditions may depend on location, time of day, active adventure quests, and party membership. A rare property grants two effects when all its conditions are met.

#### Scenario: A property applies in its context
- **WHEN** a hero equips an item that grants basic attack damage by day
- **THEN** basic attacks gain the bonus during daylight and return to their usual damage at night
- **AND** the card shows the active property in light, bold text during daylight and in muted, readable text at night.

### Requirement: Persistence of property rolls
The server SHALL persist the rolled property IDs with the item through equipping, trading, and saving. Existing items retain their previous rolls.

#### Scenario: Reopening a saved world
- **WHEN** the player reloads a world with an item whose properties have already been rolled
- **THEN** the item has the same properties and applies them in the current context.

### Requirement: Set mining
Set items SHALL drop from elite enemies, bosses, and chests, with a 60% weight for the hero's class. The fortress boss SHALL guarantee a set item for the hero's class. A Legendary arena prize SHALL be a set item for the hero's class. The blacksmith's shop SHALL NOT sell set items.

#### Scenario: Boss guarantee
- **WHEN** hero defeats the fortress boss for the first time
- **THEN** among the awards is the subject of his set class rank 5 quality "Legendary"

#### Scenario: The Legendary Arena Prize
- **WHEN** arena prize draw fell on "Legendary" thing
- **THEN** hero gets the subject of his class set

#### Scenario: Reason for Choice
- **WHEN** hero takes the thing of the set because it gets the bonus
- **THEN** the magazine shows the reason for "getting the set" and the choice doesn't go beyond the dominance strip

### Requirement: "Legendary" at high levels
From hero level. 50 the elite, bosses and chests SHALL give a "legendary" thing of rank with little chance. 5 (elite) 5 %, chest 10 %, boss 15 %) and level assignments 50 + should have a chance. 10 Percent to add such a thing to the reward. The thing outside the set should fall into 90 Percentage of cases and be allowed a hero class; set-piece 10 %. Do. 50 These sources SHALL NOT work at all. The maximum level of the characters should be 60.

#### Scenario: Boss at the fifties
- **WHEN** 55 hero defeats boss and draw is dropped
- **THEN** he gets a "Legendary" thing of the rank of 5 - nine times out of ten out of set, one - a set.

#### Scenario: Commission reward
- **WHEN** 50+ hero surrenders a repeated order of increased complexity and the draw fell out
- **THEN** the award is supplemented with a “legendary” item under the same rules.

#### Scenario: Until the fiftieth
- **WHEN** 40 level hero defeats same boss
- **THEN** small chances do not work, the extraction is on the previous table of rarities

#### Scenario: Level sixties
- **WHEN** hero reaches the 60 level.
- **THEN** experience is no longer accrued, and the hero continues to live and work.
