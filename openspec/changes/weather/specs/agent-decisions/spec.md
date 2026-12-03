# DecisionProvider and Habits: Weather in Decisions

## ADDED Requirements

### Requirement: Weather in the Facts of Decisions
Observations of travel, hunting, choice of occupation and return SHALL contain the weather as fact: in rain and thunderstorms, the weight of conversational activities should increase, in clear weather, the weight of sorties, combat and characteristics should not depend on the weather.

#### Scenario: Storm without an assignment
- **WHEN** hero in the safe zone, on the street thunderstorm and no errand with a deadline
- **THEN** the brain gets a thunderstorm by fact and may decide to stay; the reason for the decision is recorded

#### Scenario: A clear day
- **WHEN** heroes choose to do their homework in clear weather
- **THEN** the weight of the raids in his decision is higher than in the rain

### Requirement: Slowing the path
The speed of the path on the surface SHALL be multiplied by 0,85 in rain, 0,9 in fog and 0,7 in thunderstorms. In dungeons and interiors, the modifier should be equal to 1.

#### Scenario: The road in the rain
- **WHEN** hero walks on the surface in the rain
- **THEN** the path takes in 1,18 times longer than in clear weather.
