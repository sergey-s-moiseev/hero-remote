# The smooth arc of the sun - design

## Context
Time of day: game day 2400 tics600 seconds), dawn 5 sunset 23 (`DAWN_HOUR`, `DUSK_HOUR`, `hero_remote/world.py:15-18` ), daylight 1800 ticks. The customer keeps a continuous clock. `render_tick` phase shift `phase_offset` (`godot/view.gd:170`, `:1159`); `_update_lighting()` think `cycle_tick` night-power `strength` (`:1545-1556` ) and cause `update_surface()`.

What's happening in `godot/surface_atmosphere.gd` right now:

- Update once in 4 tick: `var sample := floorf(tick / 4.0); if sample == last_sample: return`. One step is a second of real time.
- Sun height `0.055 + sin(phase × π) × 0.89`: at dawn and sunset, the sine derivative is maximum, so in one step the height changes to 0,0062. The angle of the sun jumps from 3,15° to 3,51°, and the shadow of the hero is 1,8 m tall - from 32,7 m to 29,4 m: a jump of about three meters every second. At noon, the same step gives about two centimeters.
- The disc does not set: the minimum height of 0,055 is 3,15° above the horizon; at night, `phase` is clamped at the edges, and the sun hangs above the horizon, and the night comes by repainting the light for `LIGHT_TRANSITION_TICKS` (20 seconds).
- Sky (`godot/surface_sky.gdshader`): sunset color is mixed with the horizon by the parameter `dusk`, weakened by cloudiness at 65 %; the sun glows of the same color.

## Goals / Non-Goals
Goals:
- The shadows and the sun move continuously, without steps or jumps.
- The sunrise and sunset with red glows in clear weather;
- No new assets and no time increase.

Non-Goals:
- The moon and the stars are different, the seasons are different, the length of the day is different.
- Changes in the length of the day and hours of dawn;
- clouds in the shadows (the light does not shine from the clouds).

## Decisions

### 1. Continuous time instead of step
`update_surface()` calls each frame and removes the `sample` comparison. All values are counted from one continuous fraction of a day `h = (render_tick + phase_offset) / day_cycle_ticks × 24` (clock). The client's watch is already continuous and adjusts to the server; no separate smoothing is required.

### 2. A real arc.
The angle of the sun in height: `e = 64° × sin(π × (h − 5) / 18)` is negative before dawn and after sunset, so that the disk crosses the horizon smoothly. The azimuth passes from −71° to +71° in daylight and beyond continuously. The direction of the disc in the shader of the sky is the same formula; the disk goes out under the horizon. The maximum height of 64° is adjustable (today the arc top is near 71°).

### 3. Light
The directional light source follows the sun as long as it is above 6°; between 6° and 0° its height is smoothly rested on the floor of 6° so that the shadows do not stretch indefinitely and do not flicker; below the horizon the direction smoothly passes to the current "lunar" `(−0,72; 0,54; 0,44)` by the force of night. The transition to the night takes the former 20 seconds.

### 4. Colors by height of sun

| Height of the sun | Colour of light | The sky at the horizon | Glow and clouds |
|---|---|---|---|
| above 30° | white warm `#fff0de` | like | warm |
| 30° → 10° | smoothly to the gold `#ffd9a0` | slightly warmer | gold |
| 10° → 0° | smoothly `#ff9666` | red-orange `#ee6a3a` | red, clouds lit from below |
| below 0° | Blue `#91b4ff` by the power of night | nightly | no |

The brightness of the light falls to the horizon: `0,75 × (0,45 + 0,55 × smoothstep(0°, 25°, e))`, at night — 0,24, as it is now. The red glow is multiplied by `(1 − cloud cover)`: in the cloudy and rainy conditions, the sunset is gray. In the shader, the sunset is counted from the actual height of the sun, the color of the glow is mixed to red with the same parameter.

### 5. Shadows.
Light turns every frame; The shadow map is already redrawn each frame due to the movement of the characters, so there are no fixed costs. At low angles, flickering and "striking" appear: mixing of cascades is included (see below).`directional_shadow_blend_splits` ), softness (`shadow_blur` 1,2), `shadow_normal_bias` 2,0 and `shadow_bias` 0,05 - customizable, selected in a live client on the ground and walls. The far boundary of shadows remains 35 m.

### 6. Debugging
Address parameter `?time=<hour>` for example `?time=5.4` ) sets the time of day and stops the clock in order to remove the sunrise and the sunset.; No parameter, normal time. The existing parameters are also arranged. `?pose=` and `?animation=`.

## Risks / Trade-offs
- In low sun, shadows are long and cascades of shadows can “float” when the camera moves: checked in a live client; if the 6° floor does not save, the floor rises.
- Each frame shader of the sky receives new parameters: it is several uniform assignments, not redrawing.
- The 6° floor diverges from the visible disc in the first and last minutes of the day: the shadow in these minutes is slightly shorter than the truth.

## Default-accepted (controversial)
- The maximum height of the sun is 64°.
- Half-light 6°.
- Thresholds of color 30° and 10°; red `#ff9666`.
- The red glows completely fade when the clouds are solid (now weakened by 65 %).
- The `?time=` debugging parameter remains in the scene after release, like the others.
