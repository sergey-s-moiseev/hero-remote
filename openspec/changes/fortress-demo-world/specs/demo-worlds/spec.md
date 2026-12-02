# Demo worlds

## ADDED Requirements

### Requirement: Action of the Demo of the Fortress
When the `HERO_REMOTE_DEMO_WORLDS=1` variable is turned on, the server SHALL offer an administrative action for the selected hero, which brings his world to a state ready for fortress: 30 level, permanent key, complete health, 10 potions, 200 gold, the best allowable equipment 5-th rank, position at the gate and ready foray.

#### Scenario: A Hero at the Gate
- **WHEN** the operator applies the action to the new hero on the stand
- **THEN** the hero has 30-th level, key effect, full health, 10 potions, 200 gold and the best allowable equipment 5-th rank, stands at the gate and in the next minutes he enters the fortress.

#### Scenario: Best gear
- **WHEN** the hero already wears a better than standard for the 5 rank.
- **THEN** it stays, the other slots get the best allowable for the class.

### Requirement: Only on the stand and with confirmation
Without the `HERO_REMOTE_DEMO_WORLDS=1` variable, the route SHALL respond to 404. The action must require a body with a hero ID confirmation. The re-calling for the same hero must respond to 409.

#### Scenario: Sales assembly
- **WHEN** variable
- **THEN** the route is answered by 404 and the administration page does not show the buttons.

### Requirement: Labeling and Deletion
The action SHALL record the event `demo_world` in the world log. The list of administration heroes must show a "demo" mark for worlds with such an event. The demo world must be removed by the existing action of removing the hero.

#### Scenario: Hero list
- **WHEN** the operator opens the list of heroes of the administration
- **THEN** the hero with the `demo_world` event is shown marked "demo"
