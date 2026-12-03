# The smooth arc of the sun - tasks

## 1. Arc and time
- [x] 1.1 `godot/surface_atmosphere.gd`: remove the step in the 4 tick, count everything from continuous hours of the day; arc by design.md (solutions 1–2).
- [x] 1.2 Light: Direction with floor 6° and transition to night, color and brightness in height of the sun (solutions 3–4).

## 2. Sky and shadows
- [x] 2.1 `godot/surface_sky.gdshader`: disc in a real arc and fades below the horizon; sunset parameter from the height of the sun; red glow and backlight of clouds from below; glows multiplied by `(1 − cloud cover)`.
- [ ] 2.2 `godot/view.gd`: Shadow settings (`directional_shadow_blend_splits`, `shadow_blur`, `shadow_normal_bias`, `shadow_bias`), pick up in a live client.
- [x] 2.3 Debugging parameter `?time=` (solution 6).

## 3. Acceptance
- [ ] 3.1 Headless Test: Successive frames change the direction of light no more than 0,05° per frame at dawn and sunset.
- [ ] 3.2 On the stand: recording 60 seconds of dawn and 60 seconds of sunset in clear weather - shadows move without jumps, the disk crosses the horizon, the horizon red glows, clouds are illuminated from below; the same recording in solid clouds - no reflections; interiors and dungeons unchanged.
- [ ] 3.3 Surface measurement: Change no more than 0,3 ms.
- [ ] 3.4 `openspec validate daylight-arc --strict`, full unittest, lean-review by diff.

Exit criteria: Strict check passes; unittest passes; 3.1 check passes; records and measurements are attached.
