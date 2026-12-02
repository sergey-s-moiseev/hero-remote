# Starting clothes and equipment - references v1

Created by built-in imagegen 2026-11-27. Generation tasks (formulation of the angle of the sleeves refined after the audit; PNGs are not regenerated): [generation-prompts.json](generation-prompts.json).

| Subject matter | Reference. | Production training |
|---|---|---|
| Oh, my shirt. | [List](shirt-v1.png) | Front/back and two landing options: adjust the shoulders, sleeves, stomach and hips to the bases; align the A-position. |
| Brown pants. | [List](trousers-v1.png) | Front/back of two landings, belt, perineum, knees and trouser-pants in the shoes. |
| Shoes. | [List](boots-v1.png) | The front/rear pair and the outer side view, the same design for both bodies, the internal dimensions are adjusted separately. |
| Skipper | [List](rolling-pin-v1.png) | Side/top/end. Wrapped handle is the main grip area. Check the thickness under the fingers and position of the socket. |
| Shield cover | [List](pot-lid-shield-v1.png) | Front side with kitchen handle, turn with handle/belt, profile, to clarify the real gaps under the forearm and fingers. |

## General decisions

Individual assets without bodies and hidden built-in geometry of the character: matte materials, broad shapes, large patches, moderate scuffing; male and female clothing options are one item with fit options, not different characteristics; specific dimensions are not specified by pictures; for game display, the final landing is determined by verified body models and skeleton.

Stylized shoes are deliberately different in height, but the soles and feet must remain consistent. The clap and the lid retain the recognition of household items. Clothing deforms with the skeleton, rigid objects are attached to the agreed points of the hands; the design of the shoes requires checking the flexion of the ankle.

## What to Check Out for Blender

- The sheets are generated separately, not accurate projections of a single mesh: agree scale, sides, patches and details between species.
- The shirt on the female leaf is more slim: to ensure a free fit on the existing base, not to change the body for the sake of the picture.
- The appearance of the shoe from the side has a small perspective: to restore geometry on the target foot, not to copy the projection error.
- Make real volume under the lid belt: the front projection may look too flat, check that the hand goes into the belt, fingers cover the handle and do not cross the metal.
- Choose the thickness of the fabric and the rules of hiding the covered body, dock the shirt / pants and pants / shoes without cracks and noticeable intersections.
- Check both bodies: waiting, walking, attack, defense, damage, defeat, interaction, sitting and transitions.
- Prepare separate images of the desired angle for the selected workflow Meshy, do not treat the entire sheet as a group of objects for one monolithic mix.

These are references to manufacture, not finished models or proven compatibility. The fitting and testing on the Godot web are not yet done. All character-equipment rules remain in effect.
