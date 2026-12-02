# Visual style and game screen: the kind of thing by quality

## ADDED Requirements

### Requirement: Type of thing by quality
The client SHALL show the quality of the item on the model: "Junk" and "Ordinary" - smaller (for hand and accessories), paler, with scuffs; "Ordinary" - unchanged; "Rare" and higher - with a cleaner and sharper texture.

#### Scenario: Crap and Legendary Nearby
- **WHEN** hero "Junk" in the right hand and "Legendary" in the left
- **THEN** the thing "Junk" is noticeably smaller and faded with rubbing, "Legendary" - clean, with a weak glow and sparks

#### Scenario: Normal and Unusual
- **WHEN** compare the things “Ordinary” and “Unusual” of the same silhouette
- **THEN** the “Ordinary” is a little smaller and paler, the “Ordinary” looks like a thing today.

#### Scenario: Clothes
- **WHEN** hero wears "Junk" clothes
- **THEN** she's sitting around the figure, no change in size, but the fabric is faded and worn.

### Requirement: The effects of high quality
"Epic" SHALL show light sparks; "Legendary" - faint glow of material, halo and sparks in orbit; "Less Motion" should be left with only a static halo.

#### Scenario: The Epic Thing
- **WHEN** hero wears "Epic" thing
- **THEN** it occasionally flashes a spark, the silhouette remains readable.

#### Scenario: Less traffic
- **WHEN** switch on and on the hero "Legendary"
- **THEN** there is no spark and no orbit, there is a smooth halo.

### Requirement: General funds and budget
The quality view SHALL use one wear mask and one shader, without textures for each quality. The mask should weigh no more than 16 KB. On stage with a squad in Legendary gear, frame time should grow no more than 0,5 ms.

#### Scenario: Measuring
- **WHEN** the performer compares the time frame with the squad in the “Legendary” equipment and without it
- **THEN** the difference is not greater than 0,5 ms
