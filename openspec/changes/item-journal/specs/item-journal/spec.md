# Findings and the time of discovery

## ADDED Requirements

### Requirement: Events with things

The compact log SHALL show the overall event icon. Each silhouette of equipment should have a thumbnail in a card, backpack, gear, inventory, diary and trade. Old families of equipment retain their miniatures.

#### Scenario: Image still uploaded
- **WHEN** the thumbnail is still downloading or the file is not available
- **THEN** and you can see the icon of the object in its place, and the miniature appears completely after decoding.

#### Scenario: New boots
- **WHEN** heroes wears the found boots
- **THEN** the logo shows the equipment icon, and in the diary you can see a miniature of boots.

### Requirement: Recording inventory
The server SHALL record the finds by the silhouette of the thing (base × rework). The record must appear when the hero first takes the thing of this silhouette in his hands: picks up, buys, wins or receives a reward. The record must be stored in the world data and survive the sale of the thing.

#### Scenario: The first silhouette find
- **WHEN** the hero for the first time raises the thing of a new silhouette
- **THEN** the server stores the game tick and location of the find and records the `item_discovered` event.

#### Scenario: Abandoned mining
- **WHEN** the hero leaves the thing on the ground or finds the companion.
- **THEN** entry in the inventory does not appear

#### Scenario: The thing sold out
- **WHEN** hero sells a piece of recorded silhouette
- **THEN** note remains in the inventory

### Requirement: Inventory tab
The hero card SHALL contain the "Findings" tab with a grid of all catalog silhouettes. Found silhouettes open an item card with the icon, properties, and collected marks. The card omits the first-find location, time, and provenance caption below it. Unfound silhouettes appear as dark silhouettes without a caption.

#### Scenario: Found and Unfound
- **WHEN** the player opens the "Invention" tab
- **THEN** the found silhouette is shown with an icon and information, the unfound one is shown with a dark silhouette, and the number found refers to the total number of silhouettes

#### Scenario: 2D mode
- **WHEN** the scene is unavailable and the game is in 2D.
- **THEN** the "Inventory" tab shows the same records

### Requirement: Moment of discovery
The server SHALL mark the `loot` event with a display flag if the hero wears the found item.The client must show the gesture "show" with the upper half of the body, the item in the raised hand and the card of the thing; the simulation must continue without waiting.

#### Scenario: New thing wins comparison
- **WHEN** the hero picks up and puts on the chosen thing.
- **THEN** it shows it up, and next to it, there's a card with the name, the signature, the origin, the rule, the tracks, and the sound of the find.

#### Scenario: Wearables are better
- **WHEN** hero picks up the thing and keeps it on.
- **THEN** find gets into the backpack and inventory according to the usual rules
- **AND** it doesn't run a replica, a display, a ribbon line or a card in a summary.

#### Scenario: 2D mode
- **WHEN** the game is in 2D and comes with a flag display
- **THEN** the card is displayed without gesture

### Requirement: Message about equipment selection
The hero SHALL choose the best thing to do at the time of selection, and the tape and diary must report the find, with the cause, the pictogram of the item and the color of the quality, and the signs must perform their normal functions.

#### Scenario: Improvement in mining
- **WHEN** the hero selects an item that fits the class and gives a higher rating.
- **THEN** the hero immediately puts it on, says a line about the check in the case, and in the tape there is a reason for choosing.
