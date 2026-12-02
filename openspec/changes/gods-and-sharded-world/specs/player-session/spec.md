## ADDED Requirements

### Requirement: Account and Public God Identity

The service SHALL authenticate a player by single-use expiring email OTP with bounded attempts and sends. It SHALL enforce a unique normalized public God name across accounts, including accounts in Limbo, and identify the God by a stable ID. The account SHALL have at most one active hero. Public data SHALL exclude email addresses and authentication credentials.

#### Scenario: Simultaneous claims for one name

- **WHEN** two verified accounts attempt to register canonically equivalent names
- **THEN** exactly one account acquires the name and the other can choose a different name without losing its verified session

#### Scenario: OTP replay

- **WHEN** a client submits an expired code or repeats a code that already authenticated a session
- **THEN** the submission does not create another session or change account ownership

### Requirement: Inactivity and Limbo

After three calendar months without authenticated entry into the game, the hero SHALL enter Limbo, release the resident shard slot, and stop gaining progression until the next entry. Closing a tab SHALL leave the hero eligible for normal simulation until that transition. Background polling SHALL NOT extend the deadline. The hero SHALL retain identity, possessions, memory, and settled progression. Already committed world transactions SHALL settle under their original rules.

#### Scenario: Return after prolonged absence

- **WHEN** the player enters the game after the inactivity deadline, including after a server outage
- **THEN** the server accounts for the actual Limbo interval, assigns the same hero a suitable safe arrival, and grants no progression for the interval in Limbo

#### Scenario: The browser is closed for less than three months

- **WHEN** the player has no open game tab and the inactivity deadline has not passed
- **THEN** the hero keeps the resident slot and can continue progressing while the server runs
