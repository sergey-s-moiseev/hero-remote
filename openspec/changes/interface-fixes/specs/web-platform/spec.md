# Web architecture: Speaker’s signature and trade offer

## ADDED Requirements

### Requirement: NPC signature in the replica frame
In the replica frame, the NPC SHALL show the name and the type in a small string under the name, in the same row where the adventurer has a class and a level. The type next to the name SHALL NOT show. The server should transmit the name and type in separate fields.

#### Scenario: A blacksmith's replica
- **WHEN** semyon says in the scene
- **THEN** it says "seeds" largely, and under it, "smith."

#### Scenario: The Remark of the Adventurer
- **WHEN** tai says in the scene
- **THEN** the signature looks like before: name, class icon and level in a small line

### Requirement: Separate card of the transaction
The completed purchase, sale, repair or exchange SHALL show a separate card of the transaction next to the event tape. The line should show the icon, the name, the briefs, the type of transaction and the actual price. The conversation and receipt of the room should be shown in the frame of the replica. In one scene, you can see the current action card.

#### Scenario: Buying at a tavern
- **WHEN** hero Buys "Clean Head" from Agatha
- **THEN** agatha card shows only the purchased potion and the price paid

#### Scenario: A Tavern Talk
- **WHEN** the hero talks or gets a room
- **THEN** you can see the frame of the current line in the scene, and there's no line of innkeepers in the frame.

#### Scenario: The hero has gone
- **WHEN** the hero begins the transition after the deal
- **THEN** deal card is hidden

#### Scenario: 2D mode
- **WHEN** the scene is unavailable and the game is in 2D.
- **THEN** the transaction card and the replica frame are shown by the same markup

### Requirement: List of assignments under the map
The panel below the map SHALL show active orders, ready to be given first. If there are no active orders, the panel should show up to three available orders. If there are no orders, the panel should show the message "No active orders." On a narrow screen, the list of states should be located after the instructions.

#### Scenario: No active assignments
- **WHEN** the hero has only available assignments.
- **THEN** the panel below the map remains visible and marks these orders with the text "Can I take"

#### Scenario: Order ready to surrender
- **WHEN** the purpose of one of the active orders is fulfilled
- **THEN** this order goes up to the beginning of the list and shows the place of delivery.
