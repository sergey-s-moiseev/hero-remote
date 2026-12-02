# Hero card, backpack and inventory

## ADDED Requirements

### Requirement: Compact card and backpack
The Hero tab SHALL show the hero in the center, the gear slots on the sides and the backpack cells on the bottom. The slots should leave the model visible. The cell should show the icon, the quality and the quantity in the stack. Details should be opened by pressing or from the keyboard.

#### Scenario: Viewing a full backpack
- **WHEN** player opens the Hero tab with a full backpack
- **THEN** under the hero are visible cells, capacity counter and ammunition, and explanations are opened after the choice of the subject

#### Scenario: Quick inspection of the thing
- **WHEN** the player points the pointer or shifts the focus to a filled cell of equipment, backpack or inventory
- **THEN** it shows the name and the short descriptions. It's a click that gives you the details.

#### Scenario: Watching Equipment Without Playing Scene
- **WHEN** player opens hero card in 2D mode
- **THEN** A portrait is visible between the slots, and the backpack cells and information about objects are available in the same card.

#### Scenario: Card on the Short Screen
- **WHEN** the player opens the card in the short browser window
- **THEN** the window saves the fields above and below, and tabs and the closing button are available

### Requirement: Clear information about things
The inspection of the item, the inventory and the display of the find SHALL separate the game characteristics from the properties and marks. The legend of the thing should be written in separate text. The window closing button should be part of its title and remain accessible when scrolling.

#### Scenario: The Thing with Rule and Traces
- **WHEN** the player reveals information about the thing with characteristics, rule and history
- **THEN** the characteristics are read in a separate block, and the closing is located in the window header.

#### Scenario: The Conditional Property of a Thing
- **WHEN** condition of property fulfilled
- **THEN** the description of the property is displayed in plain text, and if the condition is not met, the description is muted and crossed out.

### Requirement: Information about the find in the inventory
The inventory SHALL hold the information about the selected find in a separate area. On a wide screen, the area should be located next to the grid, on a narrow screen should be fixed at the bottom, the grid should scroll regardless of the information.

#### Scenario: Findings in Different Ranges
- **WHEN** the player selects the find and scrolls the grid to another row
- **THEN** the selected find remains visible in the dashboard until the player selects another

#### Scenario: Viewing inventory on the phone
- **WHEN** player chooses to find on a narrow screen
- **THEN** the information about the find appears under the grid without going to the end of the list

#### Scenario: First detection
- **WHEN** player chooses an open silhouette
- **THEN** the data line shows the location, game time and source of the first find.

### Requirement: Status prompt position
The gain or weaken hint SHALL be placed to the left of the state block when there is enough space. On a narrow screen, the prompt should remain within the window and retain access to the element that opened it.

#### Scenario: Viewing the state
- **WHEN** the player opens a hint of strengthening or weakening
- **THEN** the list of states remains available and the prompt can be closed.

### Requirement: Trading cards and finds
Deal cards and finds SHALL maintain the appearance of the event tape. Drawn and spare icons of things should be placed in their cells. For trade and repair, the image, name, briefs and price of the operation must be shown. Description of the property, origin and traces should be available when inspecting the item.

#### Scenario: Buying a kettle from a blacksmith
- **WHEN** the hero buys a kettle with a spare icon from the blacksmith
- **THEN** the name and characteristics are read next to the icon, and the event tape continues to show the recordings.

### Requirement: The Introductory Skills
The skill tab SHALL show the characteristics, class skill and lessons of the Guild with the drawn pictograms. Values, rank, time of reuse and a brief explanation should be visible immediately. Characteristics cards should be leveled in height within the row.

#### Scenario: The hero has mastered his lessons
- **WHEN** player opens the hero's skill tab with class and Guild lessons
- **THEN** icons, meanings and brief explanations are visible immediately, and on a narrow screen the cards are rearranged to the width of the window.

#### Scenario: Viewing spells
- **WHEN** player discovers the skills of a magician or knight
- **THEN** the spells studied are labeled "Studyed" and show effect, recovery and skill. A muted card of an unlearned spell shows the name, status "Unlearned" and description of the effect.

### Requirement: Satellite maps
The Squad tab SHALL show a card for each of the two satellite locations. The full-length satellite model should show the name, role, class, level, health, gold and experience to the next level. If the satellite has already gained experience in the squad, this amount should be shown. If the model is not available, the portrait should be shown. The free space should be indicated by a silhouette. The cards should be placed in the window without horizontal scrolling.

#### Scenario: One satellite in the squad
- **WHEN** the player opens the tab "Squad" with one satellite
- **THEN** the player sees the model and characteristics of the satellite, and the second place shows the silhouette and the signature “Free place”

#### Scenario: The Story of the Squad
- **WHEN** the player opens the "Squad" tab after group gatherings or joint campaigns
- **THEN** you can see no more than three recent gatherings or hikes, one line per event, and you can see participants, and you can pick a line that opens the diary episode.

### Requirement: The background of full-figure models
The preview of the equipment, the squad and the member of the honor board SHALL show the model against the background of the muted environment, the space behind the silhouette should remain calm and readable when the model is turned.

#### Scenario: Inspection of the model
- **WHEN** player opens full-figure preview of the character
- **THEN** the hero has a stone terrace, the satellites and the participant of the honor board have a guild hall visible.

#### Scenario: The Turn of the Model
- **WHEN** the player turns an equipped model of a hero or companion.
- **THEN** the model rotates around the vertical axis of the character, and the camera holds the axis in the center when you turn.

### Requirement: Settings on a narrow screen
The settings panel SHALL show signed volume and availability switches in one column. The panel should fit across the width of the window. The closing button and keyboard control should remain available when scrolling.

#### Scenario: Settings on the phone
- **WHEN** player opens settings on a narrow screen
- **THEN** it sees full signatures and can change volume and switches without horizontal scrolling.
