# Smooth arc of the sun: sunrise and sunset without jerks

## Why
The sun and shadows are not updated every frame, but once per second: `update_surface()` in `godot/surface_atmosphere.gd` takes `sample = floorf(tick / 4)` and comes out until it changes, while at dawn and sunset the height of the sun changes the fastest, and the shadows from the low sun are long — and each step gives a noticeable leap. Sergey sees this as a ripped animation of the sun and shadows in the morning and evening and asks for a smooth sunrise and sunset with red glows if there are no clouds.

Status: Speck. Approved by Sergey as 2026-11-30; no implementation started. Numbers are customizable.

## What Changes
- The sun, sky and light are counted each frame according to the continuous time of day.
- The sun is a real arc: rises in the 5 hours, rises to 64°, sets in the 23 hour; the disk crosses the horizon, not stops above it.
- The colors change smoothly in the height of the sun: white day → golden → red sunset → blue night. Red glows at the horizon, in the sun and on the clouds go out with cloudiness.
- Shadows: The light keeps the minimum height of 6° so that the shadows do not stretch indefinitely; the shadow settings are matched against flickering at low angles.
- The debugging setting of the `?time=` address sets the time of day for verification.

## Impact
Expanding. `visual-direction`. Related to [weather](../weather/proposal.md) : After it, cloudiness comes from the server, the current one is used before it. Touching. `godot/surface_atmosphere.gd`, `godot/surface_sky.gdshader`, `godot/view.gd` (`_update_lighting` , light settings. The server does not change: the time of day is already in the picture.`tick`, `phase_tick`, `day_cycle_ticks`, `daylight_ticks`).
