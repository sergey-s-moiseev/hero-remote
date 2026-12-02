# Web architecture: a string of states

## ADDED Requirements

### Requirement: The string of states
The list of states SHALL show the icon, the name and the remaining time in one line. The pictograms of amplification should be green, the weakening red, the neutral states gray. The rolled list should have up to five states, and when the screen is 560 pixels and less than three. The opening button should show the rest. The step of intoxication should be displayed next to the name. 2D mode should use the same markup.

#### Scenario: Three mugs
- **WHEN** hero drank three mugs
- **THEN** the "Insoles" line shows the red pictogram of the circle, the step and the countdown to the end.

#### Scenario: Many fortunes
- **WHEN** the hero has seven states and a screen width larger than the 560 pixels.
- **THEN** I see five, and you press the other two.

### Requirement: Conditions on the model
On the model of the hero SHALL show only “Fury” red glow and “Drench” the shine of clothes.

#### Scenario: The Wet Hero
- **WHEN** on the hero "Wet"
- **THEN** his clothes are shiny while the condition is in effect.
