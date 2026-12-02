# Weather challenges

## 1. server
- [x] 1.1 `hero_remote/weather.py`: `weather_for(seed, tick)` with a model from design.md (solution 1).
- [x] 1.2 Snapshot: `weather` field; `weather_changed` event; "no" in dungeons and interiors.
- [x] 1.3 Surface Path Modifiers and `weather` Facts in Travel, Hunting, Occupation and Return Observations (`campaign.py`, `solo_adventures.py`).
- [x] 1.4 Critical path tests: seed determination, slot change, lack of weather in the dungeon, path modifiers.

## 2. Remarks
- [x] 2.1 `narrative.py`, `flavor.py`: the fact of `weather` in the scenes, ten author's replicas, limit one weather comment per game hour per character.

## 3. Client
- [x] 3.1 `godot/surface_atmosphere.gd`, `view.gd`, `play.js`: display by `weather` from the image (design.md, 4 solution); remove `CLOUD_COVER`; surface fog; thunderstorm with flashes and counting "Lesss Motion".
- [x] 3.2 Environment reaction (design.md, 5 solution): moisture of the ground and paving stones, 40 puddles, drops with 20 cornices, wind for trees, grass and signage, sound `thunder` in `tools/build_audio_assets.py`.
- [x] 3.3 The wind deforms the loose edges of flags, banners, cloaks, tents and canopies. In thunderstorms, the amplitude is higher, in Less Motion mode below. Tested on Godot's drawing for flag, tent and cloak.
- [ ] 3.4 To bring the reaction of the surrounding materials to humidity and check it in a live client.

## 4. Acceptance
- [ ] 4.1 On the stand: three weather changes in a row - sky, rain, fog and thunderstorm are shown, the transitions are smooth; the hero in a thunderstorm is slower and prefers a tavern (according to the magazine); a replica about the weather appears and does not repeat; in the Weather Archive there is no. Attach footage.
- [ ] 4.2 Counters: distribution of species, average path speed by species, proportion of decisions to stay in a thunderstorm.
- [ ] 4.3 `openspec validate weather --strict`, full unittest, lean-review by diff.

Exit Criterion: Strict check passes; unittest passes; 4.1 footage enclosed.
