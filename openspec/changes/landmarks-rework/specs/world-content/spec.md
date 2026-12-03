# World and content: square, merchants and ensembles

## ADDED Requirements

### Requirement: Market Square
The market yard SHALL be an area with an auction platform (bell, lot board), five shops, a scale, a price board, benches and lanterns. The sign that says "Auction" should be removed.

#### Scenario: By day
- **WHEN** heroes come to the Market Court during the day
- **THEN** you can see open shops with goods, traders behind them and the auctioneer's platform.

### Requirement: Merchants
The square SHALL have five registered dealers with a simple brain: an auctioneer, a shooter, a herb, a fisherwoman and a potter, they should stand at the shops in the day, go to the tavern or home in the evening, the hero must buy potions and ammunition in the square according to his decision.

#### Scenario: The shooter
- **WHEN** he needs arrows and he's in the square by day.
- **THEN** he buys them from the shooter, and the offer is visible in a separate block next to the event tape.

#### Scenario: Tonight
- **WHEN** evening
- **THEN** the merchants close the shops and leave, shopping in the square is not available until the morning

### Requirement: Ensembles of map points
The guild SHALL be a complex behind the gate with a wall: the main hall, a training yard with a gallery, a trainer's yard, a canopy over the errand board and a bell tower. Each outpost, cordon, port building and entrance to the Archive should be an ensemble of the main object, three or four auxiliary objects, a plot of land, night light and a sign of belonging. Signs SHALL NOT bear inscriptions.

#### Scenario: The Western Outpost
- **WHEN** player looks at the West Outpost
- **THEN** he sees a gatehouse with a canopy, a gate, a lantern, a bench and a board with the seal of the guild, not one gatehouse.

#### Scenario: Guild
- **WHEN** player looks at the guild from above
- **THEN** visible gate with flags, hall, training yard with gallery, enclosures and bell tower

#### Scenario: Port at night
- **WHEN** nightfall
- **THEN** at the port lighthouse and lanterns at the office, crane and boxes are visible in the light
