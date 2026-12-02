# Modular characters and parody equipment: a thing for memory

## ADDED Requirements

### Requirement: Copy number
Every item in the hands of a character SHALL receive a unique number within the world, stored along with a backpack and slots. The number should be issued when selected, bought, won and received for free.

#### Scenario: Two identical pans
- **WHEN** heroes have two things in the same recipe.
- **THEN** they have different numbers and attachment to them is considered separately.

### Requirement: A Memory Thing
The character SHALL keep no more than one thing in memory: the former thing worn with attachment is not lower. 15 A slack that falls out of the strip is allowed to stay in a backpack instead of selling. The thing for memory should occupy a backpack cell, SHALL NOT be worn and should be sold with a replica when the cell is needed for improvement.

#### Scenario: The first thing to remember
- **WHEN** hero with 18 attachment to old rollercoaster finds best weapon
- **THEN** the roller remains in a backpack marked “For memory”, and not sold

#### Scenario: The second thing to remember
- **WHEN** the thing is already there and falls out of the band another familiar thing.
- **THEN** the former is sold with a replica, the new takes its place

#### Scenario: Backpack full
- **WHEN** you need a cell to improve, and it's only occupied with a memory item.
- **THEN** it's sold with a replica, the improvement goes into the backpack.

### Requirement: Signatures and Reasons
The item card SHALL show the "habitual" attachment from 15 and the "favorite" from 25, as well as the "Remember" mark. The magazine should show the reason for the decision about the equipment.

#### Scenario: The reason for the magazine
- **WHEN** hero changes things because the old one doesn't fit the class.
- **THEN** the book says, “The other is the one who is in the class.”
