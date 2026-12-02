# Combat: sets of movements, spells and effects - design

## Context
- Server: Round activities `attack`, `defend`, `flee`, `potion` class capacity (`hero_remote/world.py`, `combat_options`); counts `attack_damage()`; rounding `_resolve_round()` recording `round_resolved` with elections, damage, escape, assistance (`assist_attack`, `assist_spell`, `assist_shoot`, `assist_hunt`, `assist_guard`, `assist_heal` ), the reception of the elite. Shot recording `_fire_ammunition()` in the campaign`shot`).
- Client: `play_round()` and `animate_round()` in `godot/actor_performance.gd` hold round time 0,95 with, contact hero 0,28 with, contact enemy 0,62 with, attack body and damage stars `_impact()`; ring elite - `_elite_pulse()`. the Arrow lets `_show_projectile()` in `godot/view.gd`. Enemies move `godot/encounter_model.gd`.
- The animation library (`../animation-library`) already associates the round actions with clips (`slash`, `strike_down`, `cast`, `shoot`, `guard`, `drink`, `heal`, `inspect`, `startle`) and requires a matching of contact with the damage display; hit, fall and lift reactions are left here.
- 13 blessings and 12 curses in `hero_remote/status_effects.py`; their icons are not shown today.

## Goals / Non-Goals
Goals:
- in battle, you can see without a diary who beats, sorcerers, is treated or defended by what;
- The magician's spell is a throw of a household object, and the narrator knows what it is.
- Game-style effects that are cheap for the web.

Non-Goals:
- new combat operations, new abilities, changing the balance of damage and round time;
- telegraphs and mob pilot rules (already in `hero-remote-mvp`; their implementation is included in this change because they use the same effect library);
- realistic blood, dismemberment and physics of rag bodies;
- Time dilation and movie cameras.

## Decisions

### 1. The server calls a set of movements and the subject of the throw
V. `round_resolved.details` add: `movesets` (Actor Identifier) Set; Hero - from the visual dictionary of the worn thing, without weapons `blunt`), `spell` (for each action) `magic` help `assist_spell`: `{actor, object}` - a base of ten shells of the designer, selected by the combat `rng` peace, `care` (`bandage` for `first_aid` and `assist_heal`). Enemies are set by a table. `ENEMY_MOVESETS` into `hero_remote/world.py`. The narrator gets `spell.object` and `movesets` facts. The alternative is to choose the subject on the client: then the narrator invents the subject, and the two viewers see different things.

### 2. Table of enemy sets
Beasts (rat, rat, boar) - `blunt`; Mold, mushrooms and sporothrooth. `blunt`; spider and slider. `thrust`; mimic `blunt`; bone-guard `slash`; draughtsman `cast`; clay-guard `blunt`; The guards and chiefs of the fortress, `two_handed` the commandant, `slash` others; A stuffed one, no set. The set sets the time of contact and the effect.; The clip is played only by enemies on the skeleton of the character (guard, drowned, guards of the fortress), the rest of the movement remains procedural.

### 3. Round times don't change, points inside change
Round 0,95 c and contacts from the animation library remain: melee 0,24 c, shot. 0,18 c, enemy-- 0,62 c. Heavy sets (heavy sets)`two_handed`, `polearm` ) hitting 0,34 c (configurable) - longer swing, the same length of the round. Spell: Charge 0–0,24 c, release in 0,24 c, flight 0,20 c, hitting 0,44 c - the damage figure appears at the time of hitting. Bandages: 0–0,60 (c) the increase in health is indicated by 0,50 c. All numbers are customizable except the length of the round.

### 4. Effects: Simple Figures and a Small Atlas
Continuation of existing damage stars and elite rings: opaque shapes without lighting (arcs, rings, clouds of spheres) plus atlas `godot/assets/fx/atlas.png` 512×512 with eight eight-frame stripes (glow charge, star, cloud, spark, arc of impact, flash shield, flame, drop). Atlas generates `tools/build_fx_atlas.py` (Numpy in Python Blender, as in numpy) `tools/paint_game_assets.py`); Sergey can later replace the frames with ImageGen drawings without changing the code. GPU particles are not used: Compatibility render and frame budget. The alternative is `GPUParticles3D` More expensive on the web and not in style.

| The effect | When | species | Sound. |
|---|---|---|---|
| `slash` | contact `slash`, `thrust` | arc at target, 4 star | `whoosh_light` |
| `smash` | contact `blunt`, `polearm`, `two_handed` | Cloud ring at the foot of the target, 5 stars | `whoosh_heavy`, `impact_wood` |
| `block` | target picked `defend` and got hit | flash on the shield, sparks | `shield_block` |
| `charge` | 0–0, 24, by `magic` | growing ball at the hand (purple at the magician, green at the physician-assistant) | `cast_charge` |
| `throw` | let-off | flying object with a plume of 6 points | — |
| `burst` | spell-break | Cloud and 6 stars of color class | `projectile_hit` |
| `bandage` | `first_aid`, `assist_heal` | white ribbon around the torso and green sparks up | `heal` |
| `bubble` | `potion` | vesicles | `potion` |
| `dust` | `flee` | foot-clouds | `steps` |
| `mark` | `distract` | "Over the hero" sign! | — |
| `status` | physiologic | The marker moves slowly along the ring at the feet: flame - burning, cross - restoration, cloud - curse, sun - blessing | — |
| `kick` | heroism | 0,06 camera shift m to 0,12 with | — |

### 5. Reactions and Falls – to the Animation Library
Combat single clips are replenished on the same piplin: `hit_small` (`Standing_React_Small_From_Front`), `hit_large` (`Standing_React_Large_From_Front_2`), `death_back` (`Falling_Back_Death`), `death_forward` (`Falling_Forward_Death`), `stunned` (`Stunned`), `get_up` (`Getting_Up`). The model lies until the end of the recovery, then `get_up`. The animals and constructs on the procedural models use the reclining that is there.

### 6. Sound.
Eight new files in `hero_remote/static/effects/`: `whoosh_light`, `whoosh_heavy`, `impact_wood`, `shield_block`, `projectile_hit`, `cast_charge`, `heal`, `status` - generates `tools/build_audio_assets.py` (existing generator); The missing timbre is added there as well. NPC working loops (hammer, broom) sound only in radius 6 m from the camera's point of view, not louder −18 dB for effects, no more than two at the same time and only during the day.

### 7. "Less movement"
A new switch next to the sound sliders: removes the camera shift and halves the flashes; saves it in the browser. In 2D mode and with the animation library turned off, there is no shaking always.

### 8. 2D mode
Same facts in the text: the round string gets "thrown the kettle," "bandage," "barrier"; no effects.

### 9. Last blow to the end
Today, the server removes the opponent into the same tick when his health has zeroed.`_resolve_round()`: `del self.actors[enemy.actor_id]`, `hero_remote/world.py` near 482 ), and the client immediately hides the model - the hero sometimes leaves without twisting the swing. Now the client holds the defeat scene: the opponent's model remains until the strike contact passes.0,24 c, for heavy 0,34 c, for spelling - hitting the projectile on 0,44 (c) and will not play the fall of the opponent (0,9 (c) Only then does the model go out. If during this time, the server started a new fight or the hero left for another place, the defeat scene ends - simulation is always more important than showing.

### 10. A victory gesture
After the fall of the enemy, the hero 2 seconds makes a winning movement (clips replenish the animation library, everything is in the manifest): `Victory_Idle`, `Victory_Idle_3`, `Cheering_2`, `Wiping_Sweat`, `Inspecting`. The choice - according to the traits of character, so that the characters differ: vanity 60 and above, "Shows."`Cheering_2`); greed 60 and above, "Inspecting the extraction" (`Inspecting`); The rest of them are "Washing the forehead."`Wiping_Sweat` ) or "Translates the spirit" (`Victory_Idle`, `Victory_Idle_3` ), without repeating the previous one. After the boss, it always shows. In the squad, only a hero makes a gesture. At this time, the show delays the movement of the hero no more than 2,2 seconds and then catch up with the server position.; A new fight or teleport cancels the delay. The server receives the fact `victory_act` storyteller; The gesture doesn't affect the simulation. The alternative is to stop the hero in a simulation. 2 seconds: Changes the pace of the game in each fight for the sake of the picture.

### 11. Mobs don't disappear
Each enemy species receives three displays - defeat, hero flight and battle break - according to the `ENEMY_EXITS` table in `godot/encounter_model.gd`:

| Group(s) | Defeat. | The hero ran away | Fight cut short (way, portal) |
|---|---|---|---|
| animals (rat, rat, slug, boar) | falls sideways with rebound, 0,9 with, fades | sees off: the boar snorts, stomps with a hoof; the rat and the not-but-but-threatening pose 1,2 with, return to place | Runs away from the hero behind 1,0 and goes out behind the edge |
| mold, mushrooms, sporeshoot | It is deflated with splashes, 0,7 with | light-swinging 1 with | Slowly crawls 1,2 with |
| spider | squeezes his paws, tips over | hissing, lifting his front legs | 0,8 runs away with |
| mimic | slams the lid and freezes. | opens the lid and clicks | Closed crawls into the shadow of 1,2 with |
| undead and guards on the skeleton of the character | drop-off | The gesture "Sees out" (`Standing_Taunt_Chest_Thump`), returns to post | 1,0 runs away with |
| stuffed | sways and freezes | — | remains |

There's no bodies left, everything goes out behind 0,6 after the show, and the mobs' behavior in combat -- the sentry telegraphs, boar and facial expressions from `hero-remote-mvp` -- is implemented here and read from the game camera.

### 12. Flares and splashes
At each hit: flash - model on 80 ms is illuminated white (momentum glow of the material) and at the point of impact flashes a small star; spray - cartoon drops from the atlas of effects (6–10 pieces), flying in the direction of impact and falling behind 0,4 with, and a blot on the ground, which fades behind 15. Color on the enemy group: animals, undead and mimic - red; alternative to realms. - a blads and a gem in the game with a doubledash; "Player" - a gem and a gemic in the design - a glower and a glower.

## Risks / Trade-offs
- Projectiles require models of the designer: before its readiness, a temporary stub is thrown (a circle from the wardrobe), the list of bases is fixed in the content.
- More single clips – more manual setting of contacts: the contact of each clip is marked on the contact sheet.
- The delay of the display after the victory differs from the position of the hero in the simulation: no longer than 2,2 second and with a cliff in a new fight.
- Splashes against the background of the “family” style: cartoon and with a switch.
- The camera shaking on the surveillance camera can get you motion sick: by default, it is small and turns off with a single click.

## Default-accepted (controversial)
- Heavy sets beat on the 0,34 with, rather than in general contact with, the 0,24.
- The spell falls on the 0,44 with: the flight is shorter than a swing so that the round does not stretch.
- In enemies, the set sets only contact and effect; new clips for animals are not made.
- GPU particles are not used.
- The state icons are four groups, not one for 25 states.
- Shaking 0,06 m on 0,12 c - customizable values; default enabled.
- `status` sound is one on all states (short ringing click for curses and blessings).
- The winning gesture lasts 2 seconds, the delay of the display is no more than 2,2; the gesture is selected by the features.
- The splashes are on by default; the Blood switch replaces them with dust and stars.
- There are no corpses left: the models are extinguished through the 0,6 after the show.
- Mob displays are taken from existing models and clips; new mob models do not make this change.
