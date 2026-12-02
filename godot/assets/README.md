# Black Assets of Heroes

The main models are built in Blender. The generation scripts are in `tools/`. The opponent and chest models from Blender are connected by `godot/encounter_model.gd`. The guild and dungeon environment is created by `godot/place_details.gd`. The background music from Suno is in `hero_remote/static/music/` and is connected by a web client.

| Asset. | Landing and destination |
|---|---|
| `avatar_male.glb`, `avatar_female.glb` | Two basic profiles with no clothes and props, differing in shoulders, hips, chest line, face and hairstyle. |
| `outfit_male.glb`, `outfit_female.glb` | Shirts, pants, belts and shoes with separate fits. The gear knots move with the body and have the same names. |
| `rolling_pin.glb`, `pot_lid.glb` | Common for both profiles items of the right and left hand, respectively. |
| `clerk.glb`, `innkeeper.glb`, `caretaker.glb`, `guard.glb` | City NPCs with customized clothing and props. |
| `encounters/*.glb` | 45 types of opponents and training targets, a booty chest, a cat, a dog and a chicken. Models and embedded textures are generated in Blender. Boar, rat and bat also appear as tame satellites. |
| `guild_registrar.glb`, `guild_instructor.glb`, `guild_ranker.glb` | Guild officers. |
| `environment/guild-hall*.glb`, `guild_*.glb` | Stone guild building, removable slate roof and models of premises. |
| `interiors/*.glb` | The village's interior scenes, guild furniture and board, props and dungeon modules.The forge includes a horn, anvil and furs. Textures of wood, stone, fabric and metal are baked in GLB. |
| `tavern/*.glb` | Meshy models for the facade and common hall.The stone hearth and long rack with copper finishes are assembled at Blender. |
| `village/*.glb` | The Meshy facades, the stone well in the square, the trees, the bench, the barrels, the canopy and the cart are assembled in Blender. The pavement with the dirt edge creates the `town.gd`, following the boundaries of the buildings. |
| `market/*.glb` | Five different-loan retailers, an auction platform, a quay crane and a network frame.Tree, fabric and merchandise use textures built into Blender's export. |
| `villager_*.glb` | Neutral passers-by of the launch city. |
| `environment/` | Roads, bridges, vegetation, outposts and cellar modules, textures of soil, stone and water ripples baked at Blender. |
| `tavern_loop.wav` | Synthesized loop from early assembly, 6,4 with. |
| `hit.wav`, `heal.wav`, `lightning.wav` | Original short effects. |

Both models share nodes `Torso`, `ArmR`, `ArmL`, `LegR` and `LegL`. Neutral pose has lowered arms. Height above the ground about 1,82 m. In Godot, the character is directed in +Z, vertical +Y. `hero_avatar.gd` synchronizes the rotations of individual body parts and clothing and binds props to the hands in local coordinates.

The head has separate groups, `HeadShape`, `FaceFeatures` and `HairStyle`. Godot uses six shapes based on the identifiers of appearance from the preservation, and zero variants correspond to the original profiles.

The draft contract uses the hinge motion of rigid mesh. The weight skeleton, the cloaking nets, fitting outfit options and the passage of real-life Meshy → Blender → Mixamo remain separate tasks.

```sh
blender --background --python-exit-code 2 --python tools/build_avatar_assets.py
blender --background --python-exit-code 2 --python tools/build_world_characters.py
blender --background --python-exit-code 2 --python tools/build_guild_assets.py
blender --background --python-exit-code 2 --python tools/build_guild_staff.py
blender --background --python-exit-code 2 --python tools/build_town_interiors.py
blender --background --python-exit-code 2 --python tools/build_street_life.py
blender --background --python-exit-code 2 --python tools/build_encounter_assets.py
blender --background --python-exit-code 2 --python tools/build_monster_roster.py
blender --background --python-exit-code 2 --python tools/build_interior_assets.py
python3 tools/build_audio_assets.py
godot --headless --path godot --editor --import --quit
```

Bipedal opponents have separate hip, knee and foot hinges. Godot takes turns from `meshy_walk.json` (Mixamo Walking, In Place) to step during a dropout. Swing, recoil, animal gait, wing flapping and chest and facial expressions are controlled by game events. The GLB generator works with Blender. The original FBX is only needed when the clip is rebaked.

```sh
blender --background --python-exit-code 2 --python tools/bake_mixamo_walk.py -- /path/to/Walking.fbx
```

The team repeats exporting the tavern models from local source to `.bench/meshy-tavern`.

```sh
blender --background --python-exit-code 3 --python tools/build_tavern_assets.py
```

The staircase and second-floor furniture of the tavern are exported from the source of the Blender interiors, the opening in the flooring and steps are coordinated with `TAVERN_LAYOUT`.

```sh
blender --background --python-exit-code 3 --python tools/build_interior_assets.py -- tavern_stairs tavern_upper
```

Partitions, beams, curly slats and board ceilings are assembled from textured Blender models, and the set also contains a tavern buffet, three types of dungeon masonry and a volumetric archive prop.

```sh
blender --background --python-exit-code 3 --python tools/build_structural_interiors.py
```

The facades and scenery of the village are assembled in two teams: the first script reads the original GLB from `.bench/meshy-village`. The second creates small objects and a hearth with baked textures.

```sh
blender --background --python-exit-code 3 --python tools/build_village_assets.py
blender --background --python-exit-code 3 --python tools/build_village_props.py
blender --background --python-exit-code 3 --python tools/build_environment_assets.py
blender --background --python-exit-code 3 --python tools/build_guild_facade.py
```

On macOS, the Blender 5.1.2 background commands for this project are tested in a normal session with Metal access. If the limited process is completed in `supports_barycentric_whitelist`, start exporting from a regular Terminal or give a specific background command access outside the sandbox. [Blender's report on the failure of Metal](https://projects.blender.org/blender/blender/issues/163272)

## A template for future body generation in Meshy

```text
Original adult stylized fantasy adventurer base body, {male | female} fit profile.
Compact caricature proportions around four heads tall, strong readable silhouette,
large nose, restrained neutral expression. Matte warm colors and simple broad forms.
Neutral A-pose with clear limb separation, level feet and straight wrists.
Single full body centered and visible from head to feet. Simplified mannequin anatomy
with a smooth pelvis and chest, no detailed intimate anatomy.
No clothing, footwear, armor, headwear, jewelry, backpack, weapons or props.
```

After generation in Blender, you should check the symmetry, scale, neutral posture and pure geometry. The cliff, lid, shirt, pants and boots are collected separately with the fit check of each profile.

## Scene for preparation of weight skeleton

`prepare_avatar_rig.py` creates a separate Blender scene for each profile, and it has one `HeroRig` rebar, separate collections of body, suit and objects, and the `MainHandSocket` and `OffHandSocket` attachment points. The rough weights are given by the individual hard parts, and the script checks the sum of the weights of each top, the names of the bones, and the movement of both attachments when you turn your hands.

```sh
blender --background --python-exit-code 2 --python tools/prepare_avatar_rig.py -- \
  --profile female --output /tmp/hero-female.blend

blender --background --python-exit-code 2 --python tools/prepare_avatar_rig.py -- \
  --profile male --source /tmp/meshy-body.glb --facing=-Y --output /tmp/hero-male.blend
```

1. Select the direction of the face in Blender coordinates after importing GLB. The script leads the external model to the height of 1,82 m, puts the feet on Z=0 and turns the face towards −Y.
2. In the `IncomingBody` collection, check the contours and positions of the joints, adjust the bones to the actual posture and keep their names, assign weights to the new body and smooth the transitions in the shoulders, elbows, hips and knees, and hand-delivered weights to the external mesh after checking the net.
3. Fit the clothes to the chosen profile and transfer the weights from the body, remove the visible intersections and check the back, grip, feet and belt fitting, place the clap and cover at the appropriate attachment points.
4. Try on neutral posture, walking, punch, block, escape, potion and lesion on each body. In Mixamo's imported motion, match bones to the approved skeleton and check the amplitude of the shoulders, elbows and stride length. Run GLB browser imports to confirm the animation phase and mounts.

Checked on the original Blender bags of both profiles. Import and normalization branch checked on local GLB. The GLB workbags and Godot stage remain a separate build.

The browser interface headers and signage in the Godot scene use [PT Serif Bold from ParaType](https://github.com/google/fonts/tree/main/ofl/ptserif). Godot imports a copy from `sign-serif-bold.ttf`. The SIL OFL license is stored in [OFL-PTSerif.txt](../../hero_remote/static/fonts/OFL-PTSerif.txt).

## The pilot of the character editor

`avatar_meshy.glb` uses Meshy's one-piece mesh over the frontal male reference. Blender has the starting garment, weights, proportions and faces, individual hairstyle mixes and three facial textures. Godot uses this model as a backup if no catalogue. The physique renders are created from the Blender scene. The face and hair uses [painted portraits of](../../openspec/changes/hero-remote-mvp/references/visual/creator-portraits.md).

`avatar_meshy_female.glb` is assembled from a separate textured Meshy grid by [new reference](../../openspec/changes/hero-remote-mvp/references/visual/base-bodies/heroine-meshy-input.webp). Blender smooths the seams of the original grid and prepares game joints, weights, facial variants, proportions and hairstyles. Godot changes skin tone, hair color and equipment palette. The same rigs are used for citizens and satellites with role-playing sets of clothing and props.

```sh
blender --background --python-exit-code 3 --python tools/build_meshy_hero.py -- \
  openspec/changes/hero-remote-mvp/references/visual/base-bodies/male-meshy-source-v1.glb --cards

blender --background --python-exit-code 3 --python tools/build_heroine.py -- \
  openspec/changes/hero-remote-mvp/references/visual/base-bodies/female-meshy-source-v2.glb --cards
```

For the legs, walking uses a Walking clip from Mixamo, downloaded in In Place and Without Skin mode. `tools/bake_mixamo_walk.py` bakes turns for a game rig. The rest of the poses are transferred from the game to the weight skeleton.

The editor's game bodies use the Mixamo library by default, with transitions between walking, everyday life and combat. `?animation=legacy` is available for comparison in the web client. `tools/hero_pair_preview/build.py` script bakes facial expressions into four facial morphs. Godot blinks and opens the mouth also change painted eyes and lips, and the editor shows facial expressions in close-up.

The circle, fence, benches, table, gate and Flags of the Blender are exported with baked textures.

```sh
blender --background --python-exit-code 3 --python tools/build_arena_assets.py
```

The store and the platform are connected by `landmark_ensemble.gd`, the fabric of the canopies wobbles with the wind, the models are exported in world size, the well retains a separate surface of Godot's water.

Models in `surface_props/` decorate roads, facades, guild yards, patrols and seasonal holidays. Materials of wood, stone, metal and fabric are baked in the GLB. Seasonal flags and awnings use the same wind shader as retail shops. Model dummy sources are stored in `build_encounter_assets.py`.

```sh
blender --background --python-exit-code 2 --python tools/build_surface_props.py
blender --background --python-exit-code 2 --python tools/build_encounter_assets.py -- training
```

```sh
blender --background --python-exit-code 3 --python tools/build_market_port_assets.py
```

The loose edges of flags, canopies, tents and cloaks are deformed in the shader. The weather wind is taken from the same data as the wind for vegetation. The storm amplifies the amplitude and adds small ripples. The grid of tents, the canopy of the outpost and the roof of the signal tower is exported by the team:

```sh
blender --background --python-exit-code 3 --python tools/build_environment_assets.py -- camp-tent watch-post signal-tower
```


## Catalogue and clothing

`./tools/export_web.sh` prepares a catalog from the original game sculpts, if the finished assembly is not yet available. The hero, guild mercenaries and townspeople use the catalogue in the main scene. The opponents have separate models and hinges in `encounters/`.

`wardrobe/` has six GLBs in profile and build. Blender builds separate models for ten clothing types from the catalog and five outfits of townspeople and guilds, bakes textures and assigns weights to bones. Lats have chest and back plates, movable shoulder pads and rivets. Mail and brigantines have their own relief and pattern. Godot changes the colors of fabric and finishes, preserving the baked metal. Pants and boots are fitted from the source of the launcher.

```sh
blender --background --python-exit-code 3 --python tools/hero_pair_preview/build_game_wardrobe.py -- \
  .bench/meshy-starter-equipment godot/assets/wardrobe
```


## Textured equipment

In hand objects, the `gear/` originates at the grip point. Five shields, three rollers, a sword, a dagger and an axe are built from the original Blender geometry. Color maps with rubbed paint, wood fibres, scratches and patina are stored inside the GLB. The front side of the shield looks towards the `+Z` in Godot. Godot uses these models on the hero, in an interactive card and in a render of thumbnails.

```sh
blender --background --python-exit-code 3 --python tools/build_field_equipment.py
```

For the rest of the original models, Blender retains the existing sweep and normal maps, and the arrow, bolt and sling stone are modeled and textured in the same aisle.

```sh
blender --background --python-exit-code 3 --python tools/hero_pair_preview/fit_gear_props.py -- \
  godot/assets/gear .bench/meshy-gear .bench/meshy-starter-equipment
```

When the set is completely reassembled, `build_field_equipment.py` is started after importing the original props.

The trough has three models. The pendant has a smaller hollowed bowl on the cord, the shield and the two-handed reworking have their handles, and all three GLBs have baked textures of wood and metallic linings.

```sh
blender --background --python-exit-code 3 --python tools/build_trough_gear.py
```

Panels, tools, utensils and trivia use 37 separate models of baked-in-texture families, and reworks of a family can share a common silhouette with colors, markings and traces of their recipe.

```sh
blender --background --python-exit-code 3 --python tools/build_market_gear.py
python tools/render_equipment_thumbnails.py
```

All 27 headgear pairs have separate GLBs from Blender. The color cards are embedded with metal scuffs, fabric weaving, and pottery-shaped bands. The helmet is attached to the `head` bone and sits along the line of the eyebrows of a male or female body. The capes are attached to the back and draped from the shoulders. Materials retain the color of the trim from the catalog. The blanks of the common silhouettes are used as spare models.

```sh
blender --background --python-exit-code 3 --python tools/build_wearable_gear.py
```

The NPC tools, utensils and props in `assets/work/` use the size of existing grips and floor dots. There are models of coin, stone toss and editor pedestal. Textures of wood, fabric, metal and paper are stored inside the GLB.

```sh
blender --background --python-exit-code 3 --python tools/build_work_props.py
```
