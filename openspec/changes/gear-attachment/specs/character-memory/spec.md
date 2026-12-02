# Memory: Things in Character

## ADDED Requirements

### Requirement: Memory of things
Character interactions with things SHALL be recorded in his mind by the outcomes of `item_found`, `item_equipped`, `item_rule_helped`, `item_scarred`, `item_broke`, `item_repaired`, `item_sold`, `item_keepsake`, `item_omen` with recipe tags, base, origin, set of movements and place.

#### Scenario: Meeting the Enemy Who Left a Trail
- **WHEN** the hero meets the kind of enemy that left a mark on his weapon.
- **THEN** the hero's mind recognizes the memory of that fight, and the narrator gets that fact.

### Requirement: Taste
Each character SHALL have taste - weights by domain, material, origin and set of movements within −1...+1. Start should be calculated from character traits and life priority; the won fight with the thing worn should shift the weight of its faces up, defeat or breakdown - down.

#### Scenario: Two different heroes
- **WHEN** A curious hero and a brave hero find the same pair of things.
- **THEN** the starting attachment to the kitchen thing is higher in the curious, to the two-handed - in the brave

### Requirement: Attachment to the instance
Attachment SHALL be stored on the instance of the thing within −10...+30 and change according to the design.md event table. Attachment should affect the choice with equal rating, quality and strength residue.

#### Scenario: The rule has worked out
- **WHEN** the guild thing gave a bonus in the battle won on behalf of
- **THEN** the attachment to it grows on 3, and the event is remembered as important.

#### Scenario: Breakdown
- **WHEN** piece
- **THEN** attachment falls on 3, the event is remembered, the replica of pity is derived by the rules of the narrator

### Requirement: Notes
When the hero leaves with five or less percent health or finds an "Epic" thing, and the thing is worn, the sign SHALL be put: the attachment of +5 and the entry in the diary.

#### Scenario: Narrow escape
- **WHEN** hero wins the fight, remaining with 4 % health and he is wearing an apron.
- **THEN** the apron receives a sign, in the diary there is a record of the reception
