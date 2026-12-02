# Three interface edits - tasks

## 1. Signed by NPC
- [x] 1.1 Server: In the snapshot and the events of the replicas, the name and type of the speaker are NPCs in separate fields (`speaker_name`, `speaker_role`).
- [x] 1.2 `play.js`, `play.css`, `index.html`: NPC name in `#dialogue-speaker`, fine line type in `#dialogue-character` without icon and level; hero and adventurers unchanged.

## 2. Goods.
- [x] 2.1 Remove `#smith-stock` from the HUD series (`index.html`, `play.css`).
- [x] 2.2 `play.js`: A separate trade offer next to the event tape.The trader's header, greeting and lines of things are folded when the hero leaves and clicks.
- [x] 2.3 Four author's greetings: blacksmith, market, tavern (potions and rest, if they come in the picture), lack of goods.
- [x] 2.4 mode: same sentence with the same markup.

## 3. The fog
- [x] 3.1 `godot/surface_atmosphere.gd`: fog profiles `possession` and `observation` for `Lighting.DUNGEON` (design.md, 3 solution).
- [x] 3.2 `godot/view.gd`: Switching profiles when entering and exiting the dwelling; exiting the dungeon turns off fog.

## 4. Acceptance
- [ ] 4.1 At the booth, check the signatures of the NPC and the adventurer, the separate block of the blacksmith's proposal and the fog range in the Archive and the fortress. Measure the frame time before and after the fog. Attach the frames 3D and 2D.
- [ ] 4.2 `openspec validate interface-fixes --strict`, full unittest, lean-review by diff.

Exit criteria: strict check passes; unittest passes; frames on 4.1 are attached; frame time in the dungeon has changed no more than at 0,5 ms.
