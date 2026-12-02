# Web architecture: a card with six slots

## ADDED Requirements

### Requirement: Six lines of equipment
The hero card SHALL show six lines of slots: right hand, second hand, clothing and armor, head, back, accessory. For head and back items without an icon, spare pictograms `helmet` and `cape` should be shown.

#### Scenario: Card
- **WHEN** the player opens the hero card with a pot on his head and a tablecloth on his back.
- **THEN** six lines are visible, the lines of the head and back are filled with names, quality and characteristics.

#### Scenario: 2D mode
- **WHEN** stageless
- **THEN** the same six lines are shown in 2D.
