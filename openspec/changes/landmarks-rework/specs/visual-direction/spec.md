# Visual style and game screen: square, guild, port

## ADDED Requirements

### Requirement: Live shopping area
The Market Court SHALL show the current lot and the price on the board of the platform, the audience at the session, the hammer blow and the flash of sparks when selling.

#### Scenario: Session in progress
- **WHEN** auctioneer
- **THEN** the people are standing on the platform, the lot and the price are visible on the board, a hammer is heard when selling and sparks flash.

#### Scenario: Potter's shop
- **WHEN** player looks at pottery row
- **THEN** he sees the lids, pots and troughs from which shields are made in the game.

#### Scenario: Adventurers stop at Market Court
- **WHEN** at the same time, there are independent adventurers or companions of another hero in the Market Court.
- **THEN** the characters occupy separate walkable points at intervals of at least two meters.

### Requirement: Guild and Place Signs
The guild's flower flags SHALL be hanging on the gates and halls; the errand board should have a canopy with lanterns; the bell tower should be visible from the square; signs SHALL NOT bear inscriptions: names are shown by signature, emblems on shields.

#### Scenario: Tonight at the board
- **WHEN** hero reads the errand board in the evening
- **THEN** board is lit under a canopy, and on the shield at the board - the emblem of the guild without letters

### Requirement: Night on the map points
At outposts, cordons and in the port there SHALL be sources of night light: a lantern at the gatehouse, a fire of a brazier on the signal tower, a lighthouse, coals of stoves.

#### Scenario: The Signal Tower at Night
- **WHEN** nightfall
- **THEN** the fire tower is burning, the outposts are lights, coals are visible on the coal stoves.

### Requirement: Models of exterior objects
Boundary stones, signage, lanterns, fences, signs, market scales, flooring and seasonal props SHALL use models with sweep and textures. The map retains the orientation of approaches to buildings and free entrances.

#### Scenario: Approach to the Study Field
- **WHEN** hero comes out from the fork to the training field
- **THEN** at the trail you can see a stone sign with an emblem, a wooden sign and a training dummy on the support

#### Scenario: Decor at the holiday
- **WHEN** feast
- **THEN** tents and furniture stand outside the well and its approaches, and flags on cords move from the wind

### Requirement: The budget of ensembles
Each ensemble SHALL fit into the 40 render calls; all new models must add no more than 4 MB to the web-assembly; frame time on the square during the session should not increase more than 1,5 ms.

#### Scenario: Measuring
- **WHEN** performer measures the area during the session before and after
- **THEN** the frame time grew no more than 1,5 ms.
