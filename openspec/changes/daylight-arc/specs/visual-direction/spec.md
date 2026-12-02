# Visual Style and Game Screen: The Sun's Arc

## ADDED Requirements

### Requirement: The Continuous Movement of the Sun and Shadows
The sun, sky and directional light SHALL be counted in a continuous time of day at dawn and sunset, and the direction of the light should change no more than 0,05° per frame.

#### Scenario: Dawn
- **WHEN** performer captures consecutive dawn footage
- **THEN** the shadows move smoothly, without jumping once per second.

#### Scenario: Noon
- **WHEN** midday
- **THEN** the shadows are short and move as continuously.

### Requirement: A real arc
The sun SHALL rise at 5 hours, rise to 64° and set at 23 hours; the disk must cross the horizon. Directed light must hold a minimum height of 6° and must move to the night direction for 20 seconds after sunset.

#### Scenario: Sunset
- **WHEN** it's the 23 hour.
- **THEN** the disk of the sun falls over the horizon, the shadows stretch to the limit and the light is smoothly replaced by the night

### Requirement: Sunrise and Sunset Colors
The color of the light SHALL change smoothly in the height of the sun: white above 30°, gold to 10°, red near the horizon, blue at night. Red glows on the horizon, the sun and clouds should only appear in clear weather and should fade in solid clouds.

#### Scenario: Clear sunset
- **WHEN** the sun is on the horizon when the weather is clear.
- **THEN** the sky is red-orange, the light is reddish, the clouds are illuminated from below.

#### Scenario: Cloud sunset
- **WHEN** the sun is on the horizon when it is cloudy.
- **THEN** the sky and light remain gray, there are no red reflections.

### Requirement: Cost
The change SHALL add no more than 0,3 ms to the frame time on the surface and SHALL NOT affect the interiors and dungeons.

#### Scenario: Measuring
- **WHEN** the performer compares the frame time on the surface before and after
- **THEN** the difference is not greater than 0,3 ms
