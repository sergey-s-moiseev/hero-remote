# Visual Style and Game Screen: Showing the Weather

## ADDED Requirements

### Requirement: Weather display on the server
The client SHALL draw the actual surface weather from the `surface_clock.weather` image. Clear and cloudy weather change cloudiness. The storm adds heavy rain and rare flashes. The transition between species should take about 10 seconds.

#### Scenario: The Fog on the Surface
- **WHEN** surface weather changes to fog
- **THEN** the characters appear in a haze on the ground and at the feet, which weakens with height. The distant objects gradually lose contrast at a distance of up to 60 m. Indoor and underground lighting of the corresponding scene.

#### Scenario: The change in front of the eyes
- **WHEN** the weather changes from clear to rain
- **THEN** cloudiness and rain increase smoothly in about ten seconds without a jump.

#### Scenario: "Less movement"
- **WHEN** switch on "Less movement" and is a thunderstorm
- **THEN** no flashes, rain shows up

#### Scenario: Underground
- **WHEN** dungeon
- **THEN** rain and fog surfaces are not shown

### Requirement: Environment's response to weather
On the surface, the earth and stone SHALL darken and shine in the rain, puddles should appear on roads and squares, trees, grass, signs and flags should swing more strongly with the wind, and in case of a thunderstorm there should be a flash of light and thunder.

#### Scenario: A minute in the rain
- **WHEN** it rains twenty seconds and longer.
- **THEN** the earth is darker and shiny, puddles are visible on the roads and squares, from the cornices dripping

#### Scenario: The rain is over
- **WHEN** the rain stopped more than a minute ago.
- **THEN** the land dried up, the puddles disappeared

#### Scenario: Thunderstorm
- **WHEN** thunderstorm
- **THEN** the trees and the flags bend, the scene is lit by a flash, and after one to three seconds, you hear thunder. There's no flash in "Less Motion."

#### Scenario: Free fabric in the wind
- **WHEN** the weather on the surface is clear.
- **THEN** the loose edges of flags, banners, cloaks, tents and canopies are more swayed, the trees, the skates of the roof and the shoulder mounts are kept relative to the model, and in Less Motion mode, the amplitude of the fabric is reduced.
