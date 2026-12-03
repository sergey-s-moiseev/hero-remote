# License registry - design

## Context
Assets lie in `godot/assets/` (bodies, wardrobe, equipment, environment, interiors, mobs), `hero_remote/static/art/creator/` (Portraits) `hero_remote/static/music/` (four themes) and `music/` (night theme), `hero_remote/static/effects/` (33 sound effects) and `godot/assets/*.wav`, `hero_remote/static/fonts/` (PT Serif Bold with OFL text) Sources: generation in Meshy, third-party ImageGen, which runs Sergey, Suno music, Blender scripts `tools/build_*_assets.py` CC0-Libraries of Sounds through `tools/vendor_effects.py` , voiceover of Kokoro-ru, animation by Mixamo.

## Goals / Non-Goals
Goals:
- One table that shows what can be sold.
- Each line with the status of `verify` or `no` has a specific action written.

Non-Goals:
- legal opinion: the register records the known conditions and references, the decision is made by Sergey;
- Checking code libraries licenses is not an asset.
- Automatic File Checking: Asset families are known and few in number, and the tables are enough.

## Decisions

### 1. Format - table in `LICENCES.md`
Columns: Family | Ways | Source | Terms | Commercially | Attribution | Commercially, Commercially is one of `yes`, `no`, `verify`. Lines with `verify` status contain a reference to the terms to be verified and what to check.

### 2. Initial contents

| Family | Ways. | Source | Conditions | Commercially | Action before sales |
|---|---|---|---|---|---|
| Font PT Serif Bold | `hero_remote/static/fonts/` | ParaType | SIL OFL 1.1, text in `OFL-PTSerif.txt` | yes | The license file remains in the assembly |
| Music, four themes of the game and the theme of the night | `hero_remote/static/music/`, `music/` | Suno | Depends on the subscription plan at the time of generation | check out | Verify Suno’s plan and terms and conditions (https://suno.com/terms) for each theme; replace it if no commercial rights exist |
| Voiceover | `zaakirio/kokoro-ru`, `.bench/voices/kokoro-ru/` | zaakirio (port hexgrad/Kokoro-82M) | OpenRAIL for weights, Apache-2.0 for G2P code | check out | check OpenRAIL text for commercial assembly or disable server voiceover in the sold build (the browser still has system voices) |
| Portraits and catalogue of the creator | `hero_remote/static/art/creator/` | ImageGen (Sergei's external instrument) | tool-set | check out | Verify the terms of the tool at the time of generation; save the confirmation |
| Basic bodies, wardrobe details, equipment from Meshy | `godot/hero_catalog/`, `godot/assets/gear/`, parts of `godot/assets/wardrobe/` | Meshy | Meshy plan | check out | Verify https://meshy.ai/terms with the plan; save the confirmation |
| Mixamo Animations | baked tracks by `godot/assets/`, formerly `meshy_walk.json`; clips by `animation-library/references/clip-manifest.tsv` manifesto | Mixamo (delivered via Hugging Face `Linzhan/Mixamo-Animations-Characters` mirror) | Content under Adobe Mixamo terms (https://www.mixamo.com/#/faq); the mirror calls itself a research | check out | before sales, download each used clip from mixamo.com under Sergey's account and verify the names by manifesto; FBX in the repository do not put |
| Environment, interiors, village, tavern, guild, mobs, props | `godot/assets/` | own scripts `tools/build_*_assets.py` in Blender | code | yes | no |
| Sound effects | `hero_remote/static/effects/`, `godot/assets/hit.wav`, `godot/assets/heal.wav`, `godot/assets/lightning.wav` | Kenney packs (kenney.nl) and OpenGameArt sounds, build by `tools/vendor_effects.py` | CC0 1.0 | yes | keep a list of sources in the register |
| tavern background | `godot/assets/tavern_loop.wav` | own, `tools/build_audio_assets.py` | code | yes | no |
| Icons of Things (after changing gear-constructor) | `hero_remote/static/art/` | ImageGen based on model renderings | tool-set | check out | same check as portraits |
| References for production | `openspec/changes/**/references/visual/` | ImageGen, screenshots | not supplied to the player | yes | no |
| Engine. | Godot 4.6 build | Godot Engine | MIT | yes | The text of the Godot license remains in the assembly |

### 3. Replenishment rule
A task that adds a new family of assets or a new source adds a registry string to the same task, and a string with `verify` status without reference to the terms is considered blank.

### 4. List of Mixamo clips
The registry does not contain a copy, but a link to the manifesto: `clip-set.md` changes `animation-library` calls clips v1, their Mixamo ID - in `clip-manifest.tsv`. Pumping from mixamo.com is checked by these IDs.

## Risks / Trade-offs
- The terms of the services change: the registry is dated ("verified ..."), before sales, the lines `verify` are re-run.
- Commercially: yes for Mixamo is true only for the actual export; it is worth checking for now.

## Default-accepted (controversial)
- Register - table in Markdown, no script check: families of assets eleven.
- Kokoro-ru is marked “check” not “no”: OpenRAIL allows commercial use with restrictions, but the terms and conditions are not yet verified for the assembly being sold.
