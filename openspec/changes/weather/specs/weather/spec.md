# Weather.

## ADDED Requirements

### Requirement: Weather is a fact of the server
The server SHALL determine the weather deterministically from the seed world by slots of four game hours: clear, cloudy, rain, fog or thunderstorm. The image must contain a `weather` field with a view and change time. In dungeons and interiors, the weather should be “no”.

#### Scenario: The same weather for all viewers
- **WHEN** two viewers discover the same world at once.
- **THEN** both see the same weather and the same shift time.

#### Scenario: In the Archive
- **WHEN** hero is in the Archives
- **THEN** the image shows the weather “no”, and after the surface – the current view of the world forecast.

### Requirement: Change of weather
The server SHALL record the `weather_changed` event when the view changes. The view must be saved in the next slot with a probability of 60%, otherwise it will play out with probabilities: clearly 0,45, cloud 0,25, rain 0,18, fog 0,08, thunderstorm 0,04.

#### Scenario: Same seed
- **WHEN** two worlds with one seed reach one slot
- **THEN** weather coincides

#### Scenario: The First Time in the World
- **WHEN** the world is created and the first slot has not changed yet.
- **THEN** clear-cloud
