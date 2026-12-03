# Content of the builder of things, v1

The structured source is [content-v1.json](content-v1.json). This file is a scripted file that cannot be handled. The artist copies JSON to `hero_remote/gear_content.json` unchanged. All numbers here are content; logic (statistics, loot, rules) is described in [design.md](../design.md).

## 1. How to read tables

- The base × rework pair is written as `base.conversion`. The recipe is `base.conversion.origin.tier`, for example `door.guard.archive.3`.
- The name is stored in case names: `noun` (six forms: nominative, genitive, dative, accusatory, creative, proposition) and `title` in quotation marks. The full name in case is `noun[case] + " «" + title + "»"`. Origin is added with an unchanged phrase (`из архива`), the trace is the phrase after "c" (`с заплаткой Семёна`): `щитом «Запасной выход» из архива с заплаткой Семёна`. Assembly is only a substitution of finished forms.
- The signature (caption) - the author's text of a thing, no longer than 90 characters, ends with a point. The purpose of the thing is shown separately (speak web-platform).
- The word "Munchkin" and the names of the game of the same name in the texts do not occur.

## 2. Ranks and fasteners

| ran | Fortress (name in the card) | The material of the fixing in the model | The hue of the base |
|---|---|---|---|
| 1 | iron | `iron` | 1.0 |
| 2 | steel | `iron` | 1.08 |
| 3 | brass | `brass` | 1.0 |
| 4 | silverware | `brass` | 1.08 |
| 5 | runes | `rune` | 1.0 |

## 3. General materials (8)

One small texture per material (96×96, neutral, multiplied by base color) Materials with `grain = metal` are matte with a light metallic glow.

| Materials | id | Texture | Basic color | Roughness | Metallicity |
|---|---|---|---|---|---|
| tree | wood | wood | #a8702f | 0.88 | 0.00 |
| iron | iron | metal | #7d8587 | 0.69 | 0.23 |
| brass | brass | metal | #b06a18 | 0.69 | 0.23 |
| fabric | cloth | cloth | #c4a06c | 0.88 | 0.00 |
| skin | leather | hide | #6b4a2c | 0.88 | 0.00 |
| bone | bone | bone | #e6d9b8 | 0.88 | 0.00 |
| stone | stone | stone | #9a958a | 0.90 | 0.00 |
| paper | paper | paper | #dccba4 | 0.90 | 0.00 |

## 4. Reworkings (14)

`power` for hand – damage, for second hand and clothing – armor; plus `rank − 1`. `skill` gets +1 at the rank ≥ 4. Classes: knight, specialist and hunter, magician, physician.

| Remaking. | id | Slot | Motion setup | Classes | power | skill | Grab a grip. |
|---|---|---|---|---|---|---|---|
| blade | `slash` | main_hand | `slash` | knight, trickster, hunter | 9 | `strike` | `blade` |
| spearhead | `thrust` | main_hand | `thrust` | knight, trickster, hunter | 7 | `attack` | `blade` |
| blow-up | `blunt` | main_hand | `blunt` | knight, healer | 8 | `attack` | `blade` |
| pole | `polearm` | main_hand | `polearm` | knight | 9 | `strike` | `shaft` |
| two-handedness | `two_handed` | main_hand | `two_handed` | knight | 9 | `attack` | `shaft` |
| shooting | `ranged` | main_hand | `ranged` | trickster, hunter | 8 | `attack` | `bow` |
| spell | `cast` | main_hand | `cast` | mage, healer | 8 | `magic` | `shaft` |
| focus | `focus` | off_hand | `focus` | mage, healer | 0 | `magic` | `upright` |
| fence | `guard` | off_hand | `guard` | knight, trickster, hunter | 1 | `defend` | `upright` |
| fabric | `cloth` | outfit | `wear` | knight, mage, trickster, healer, hunter | 0 | `healing` | — |
| lining | `padded` | outfit | `wear` | knight, mage, trickster, healer, hunter | 1 | `healing` | — |
| light-armour | `light` | outfit | `wear` | knight, trickster, hunter | 1 | `defend` | — |
| heavy armor | `heavy` | outfit | `wear` | knight | 2 | `defend` | — |
| quilt | `trinket` | accessory | `trinket` | knight, mage, trickster, healer, hunter | 0 | `healing` | — |

Classes by sets of movements (solution from the plan): knight - `slash/thrust/blunt/polearm/two_handed/guard` and any armor; magician - `cast/focus` and fabric (`cloth`, `padded`); specialist and hunter - `thrust/slash/ranged/guard` and light armor (`cloth`, `padded`, `light`); physician - `cast/focus/blunt` and fabric. Accessories (`trinket`) are available to all.

## 5. Basics (64: household 47, regular 17)

`length` is the length of the long axis in meters, the scale of the model. "Shell" is the base of a set of projectiles spells. "Wearing" is the accessory point: `neck` (neck), `belt` (belt), otherwise the chest.

| Basis | id | species | Materials | Colour | domain | Length, m | A shell. | Wearing | Reworking. |
|---|---|---|---|---|---|---|---|---|---|
| slip-pin | `rolling_pin` | household | tree | #c5914a | kitchen | 0.66 |  | — | — |
| boiler-lid | `pot_lid` | household | iron | #9da3a6 | kitchen | 0.47 |  | — | — |
| ladle-dress | `ladle` | household | iron | #8d9698 | kitchen | 0.46 | yes | — | blunt |
| pan | `frying_pan` | household | iron | #6f7375 | kitchen | 0.62 |  | — | slash |
| pellet | `baking_tray` | household | iron | #86827a | kitchen | 0.56 |  | — | guard |
| grater | `grater` | household | iron | #9aa0a0 | kitchen | 0.4 |  | — | guard |
| slut | `colander` | household | iron | #8a9092 | kitchen | 0.42 |  | — | focus |
| teapot | `kettle` | household | iron | #5e6668 | kitchen | 0.38 | yes | — | blunt |
| spoon | `spoon` | household | tree | #b5854a | kitchen | 0.36 |  | — | blunt, trinket |
| cup | `mug` | household | tree | #926143 | kitchen | 0.18 |  | belt | trinket |
| lens | `apron` | household | fabric | #d8cdb4 | kitchen | 0 |  | — | padded |
| door-piece | `door` | household | tree | #8a5a2e | house | 1 |  | — | guard |
| shutter | `shutter` | household | tree | #6e7f6a | house | 0.8 |  | — | heavy |
| crutches | `crutch` | household | tree | #a06a35 | house | 1.1 |  | — | cast |
| broom | `broom` | household | tree | #b8894e | house | 1.3 | yes | — | polearm |
| shop | `bench` | household | tree | #8f5f32 | house | 1.2 |  | — | two_handed |
| grooves | `trough` | household | tree | #8b5d31 | house | 0.7 | yes | — | guard |
| boot | `boot` | household | skin | #7a4a2b | house | 0.4 | yes | — | light |
| lamp | `lantern` | household | iron | #8e724f | house | 0.43 |  | — | focus |
| horseshoe | `horseshoe` | household | iron | #55595b | house | 0.2 |  | — | trinket |
| candle | `candle` | household | bone | #efe3c4 | house | 0.3 |  | — | focus, trinket |
| pellet | `bell` | household | brass | #c59233 | house | 0.5 |  | — | guard, heavy, two_handed |
| mop | `mop` | household | tree | #a87440 | house | 1.3 | yes | — | polearm |
| wet-towel | `wet_towel` | household | fabric | #b9cfd6 | house | 0.6 | yes | — | cloth, focus |
| pot | `chamber_pot` | household | stone | #d9d2c2 | house | 0.35 | yes | — | guard |
| key | `key` | household | brass | #c08a2e | office | 0.35 |  | belt | thrust, trinket |
| ledger | `ledger` | household | paper | #d9c9a4 | office | 0.38 |  | — | focus, heavy |
| seal | `seal` | household | brass | #b98a3a | office | 0.3 |  | — | blunt, trinket |
| scroll | `scroll` | household | paper | #e0d2ae | office | 0.45 |  | — | focus, padded, trinket |
| signage | `signboard` | household | tree | #a3743c | office | 0.6 |  | — | heavy |
| paddle | `oar` | household | tree | #b07a3c | port | 1.3 |  | — | blunt |
| anchor | `anchor` | household | iron | #5f6668 | port | 0.7 |  | — | two_handed |
| network | `net` | household | fabric | #c9b48a | port | 1 |  | — | cloth, focus |
| rope | `rope` | household | fabric | #b89a68 | port | 0.35 |  | belt | trinket |
| barrel-lid | `barrel_lid` | household | tree | #96652f | port | 0.5 |  | — | guard |
| box | `crate` | household | tree | #a97b45 | port | 0.5 |  | — | heavy |
| fish-fish | `fish` | household | iron | #9fb3bd | port | 0.6 |  | — | blunt |
| herring | `herring` | household | iron | #b9c4cc | port | 0.4 | yes | — | — |
| squirt | `scythe` | household | tree | #8d6234 | farmstead | 1.5 |  | — | polearm |
| rake | `rake` | household | tree | #a5713a | farmstead | 1.4 |  | — | polearm |
| shovel | `shovel` | household | tree | #9a6a38 | farmstead | 1.3 |  | — | polearm |
| pitchforks | `pitchfork` | household | tree | #a06c38 | farmstead | 1.4 |  | — | polearm |
| cabbage | `cabbage` | household | fabric | #7fae4a | farmstead | 0.3 | yes | — | trinket |
| pickaxe | `pick` | household | iron | #767c7e | quarry | 0.8 |  | — | polearm |
| scrap | `crowbar` | household | iron | #6d7476 | quarry | 0.9 |  | — | blunt |
| wheel | `wheel` | household | tree | #95652f | quarry | 0.7 |  | — | two_handed |
| millstone | `millstone` | household | stone | #a09b90 | quarry | 0.6 |  | — | guard |
| sword | `sword` | Usually. | iron | #bcc3ca | weaponry | 0.98 |  | — | slash |
| dagger | `dagger` | Usually. | iron | #717789 | weaponry | 0.56 |  | — | thrust |
| hatch | `axe` | Usually. | tree | #8a9391 | weaponry | 0.98 |  | — | slash |
| spear | `spear` | Usually. | tree | #9eabb4 | weaponry | 1.15 |  | — | thrust |
| sack-bag | `great_axe` | Usually. | tree | #627082 | weaponry | 1.3 |  | — | two_handed |
| battlehammer | `war_hammer` | Usually. | tree | #9b9280 | weaponry | 1.05 |  | — | blunt |
| bow | `bow` | Usually. | tree | #a77546 | weaponry | 1.08 |  | — | ranged |
| crossbow | `crossbow` | Usually. | tree | #775946 | weaponry | 0.8 |  | — | ranged |
| sling | `sling` | Usually. | skin | #8d5e42 | weaponry | 0.48 |  | — | ranged |
| staff | `staff` | Usually. | tree | #8a6a3e | weaponry | 1.36 |  | — | cast |
| rod | `wand` | Usually. | tree | #8d6b3d | weaponry | 0.55 |  | — | cast |
| round-shield | `shield` | Usually. | tree | #886b52 | weaponry | 0.51 |  | — | guard |
| grimoire | `tome` | Usually. | paper | #d9c9a4 | weaponry | 0.38 |  | — | focus |
| leather jacket | `leather` | Usually. | skin | #835849 | weaponry | 0 |  | — | light |
| mail | `mail` | Usually. | iron | #687781 | weaponry | 0 |  | — | heavy |
| amulet | `medallion` | Usually. | brass | #b08a3c | weaponry | 0.17 |  | neck | trinket |
| robe | `robe` | Usually. | fabric | #ded4b7 | weaponry | 0 |  | — | cloth |

Over-the-counter bases: `rolling_pin`, `pot_lid` (starting things, previous models), `herring` (only a shell). The props of NPC and adventurers that the same library collects: `hammer`, `lantern`, `basket`, `herbs`, `kite_shield`, `tray` (tray) and bases `tome` and `mug` without the details of the alterations.

## 6. Recipes (72 pair)

The “Where” column lists the origins of which there is a pair in the pool (section 7).

| Name of name | Pair | Slot | Remaking. | Basis | Signed | Where |
|---|---|---|---|---|---|---|
| night shift | `ladle.blunt` | right-hand | blow-up | ladle-dress | The kitchen is closed, the distribution continues. | tavern |
| "Spare by inventory" oars | `oar.blunt` | right-hand | blow-up | paddle | They're the only ones on the inventory. | Port port |
| Fish "Control Purchase" | `fish.blunt` | right-hand | blow-up | fish-fish | Weighed, sealed and put in motion. | Port port |
| The Last Seal mace | `seal.blunt` | right-hand | blow-up | seal | It's once. It's not necessary a second time. | Archives |
| "Opening by Act" scrap | `crowbar.blunt` | right-hand | blow-up | scrap | It opens what is closed and closes what is opened. | quarry |
| "Whistle Abolished" teapot | `kettle.blunt` | right-hand | blow-up | teapot | It only whistles when it boils. It boils in battle. | Forge |
| "For the Serious Sick" spoon | `spoon.blunt` | right-hand | blow-up | spoon | Feeds and calms down. It's rarely intended. | Hospital. |
| "Under receipt" hammer | `war_hammer.blunt` | right-hand | blow-up | battlehammer | Return with clear traces of work. | Forge |
| Sample sword | `sword.slash` | right-hand | blade | sword | The only copy, given to everyone. | Guild, Forge. |
| "By the Mark" axe | `axe.slash` | right-hand | blade | hatch | It only cuts the tagged. It's marked. | Forge, Les |
| squirm | `frying_pan.slash` | right-hand | blade | pan | It's a knock-off, a kick-off. The kitchen understands both. | tavern |
| "Table Device" dagger | `dagger.thrust` | right-hand | spearhead | dagger | Served for meat and for arguments at the table. | tavern |
| "From all doors" key | `key.thrust` | right-hand | spearhead | key | It goes to any door, opens only the locked one. | Archives |
| "Issued for the Deed" spear | `spear.thrust` | right-hand | spearhead | spear | Return it to the inventory, with a tip. | Guild |
| scythe | `scythe.polearm` | right-hand | pole | squirt | He mows everything that has crossed the intersection. | Forest |
| "Three Arguments" pitchforks | `pitchfork.polearm` | right-hand | pole | pitchforks | The argument is simple, but three. | Forest |
| picket | `pick.polearm` | right-hand | pole | pickaxe | He's marking stone and skin, and he's taking Gleb. | quarry |
| "Laying-up" shovel | `shovel.polearm` | right-hand | pole | shovel | First the markup, then the punch, and then both. | quarry |
| "Morning Rite" broom | `broom.polearm` | right-hand | pole | broom | First, sweep it, then miracles. | Temple |
| "Chamber clean" mop | `mop.polearm` | right-hand | pole | mop | The floor is washed. The one who fell is the one. | Hospital. |
| science-scoop | `rake.polearm` | right-hand | pole | rake | You can do it once. You can do it once. | Forest |
| The Final Solution anchor | `anchor.two_handed` | right-hand | two-handedness | anchor | Descent agreed. Ascent requested. | Port port |
| Sekira "Expanding Powers" | `great_axe.two_handed` | right-hand | two-handedness | sack-bag | One hand is another request, two is a demand. | Forge |
| The penitent shop | `bench.two_handed` | right-hand | two-handedness | shop | Whoever is under it, he repents. | Temple |
| Spare wheel | `wheel.two_handed` | right-hand | two-handedness | wheel | In inventory, it's a spare. It works like a primary. | quarry |
| "Nabat according to instructions" bell | `bell.two_handed` | right-hand | two-handedness | pellet | It's a last resort, the last one is ordered. | Archives |
| Old omen bow | `bow.ranged` | right-hand | shooting | bow | The arrow is quieter if you don't whistle. | Forest |
| crossbow "Assembly by drawing" | `crossbow.ranged` | right-hand | shooting | crossbow | It's drawn from the crossbow. | Forge |
| sling "hands-on" | `sling.ranged` | right-hand | shooting | sling | Found a stone, found a weapon. | Tavern, quarry |
| The crutches of the staff that was prescribed | `crutch.cast` | right-hand | spell | crutches | It's prescribed three times a day, and it's leaning on you until you're well. | Hospital. |
| The staff "Admission to Miracles" | `staff.cast` | right-hand | spell | staff | The magician's schedule is perfect. | Guild |
| "The Master's Demonstration" | `wand.cast` | right-hand | spell | rod | It shows you where to hit. It's not her job to hit. | Guild |
| "Escape exit" shield | `door.guard` | second-hand | fence | door-piece | The loops are off. You can retreat from either side. | Archives |
| Hot-serve pot | `baking_tray.guard` | second-hand | fence | pellet | First it fights, then it's served. Order is approved. | tavern |
| Under the seal cover | `barrel_lid.guard` | second-hand | fence | barrel-lid | The seal is intact. The contents are exhausted. | Port port |
| "Small Claims" | `grater.guard` | second-hand | fence | grater | Both sides are workers. Claims are on either side. | Forge |
| "Don't Get Up" pot | `chamber_pot.guard` | second-hand | fence | pot | The hospital's orders, on the shield, to be seen and obeyed. | Hospital. |
| "Hard Position" millstones | `millstone.guard` | second-hand | fence | millstone | Weight eight poods. No retreat. | quarry |
| draught | `trough.guard` | second-hand | fence | grooves | The beast drinks, the hero holds. | Forest |
| "Training" shield | `shield.guard` | second-hand | fence | round-shield | It's been broken in two places, both on the program. | Guild, Forge. |
| "Out of Alert" bell | `bell.guard` | second-hand | fence | pellet | Allows retreat, loudly so that everyone can hear. | Temple |
| list-catching | `net.focus` | second-hand | focus | network | He keeps everything in the inventory and something on top of it. | Port, Les. |
| Code of Practice | `ledger.focus` | second-hand | focus | ledger | Each stroke is a separate line, and the victim signs. | Archives |
| scroll "Instructions for feat" | `scroll.focus` | second-hand | focus | scroll | Item one: turn around. Move on to the situation. | Guild |
| candle "Working day extended" | `candle.focus` | second-hand | focus | candle | It burns to the last signature. The signature is always the last. | Archives, Temple |
| Grimoire "Hero Memoir" | `tome.focus` | second-hand | focus | grimoire | Three hundred pages. The last one is not to panic. | Guild |
| Lantern for Secret Operations | `lantern.focus` | second-hand | focus | lamp | The team is whispered. | tavern |
| "Seeed of Reason" | `colander.focus` | second-hand | focus | slut | It's missing out. It's the majority. | tavern |
| Cold compress towel | `wet_towel.focus` | second-hand | focus | wet-towel | On the forehead - from the heat, in the hand - from the enemy. | Hospital. |
| towel "Compress on schedule" | `wet_towel.cloth` | dressing | fabric | wet-towel | First on the forehead, then on the shoulders, not to discuss the order. | Hospital. |
| "According to a coupon robe" | `robe.cloth` | dressing | fabric | robe | It comes out after the exam. It comes out after the discharge. | Hospital. |
| Drying network | `net.cloth` | dressing | fabric | network | He's a hero. He's a hero in the wind. | Port port |
| janitorial | `apron.padded` | dressing | lining | lens | The holes from the knife are already there. | tavern |
| scroll "In two copies" | `scroll.padded` | dressing | lining | scroll | One is always with the hero. The second is with the first. | Guild |
| "By Signs" jacket | `leather.light` | dressing | light-armour | leather jacket | Salt on the right, knife on the left. Marks in your pockets. | Guild, Les |
| "Extract from your own move" boots | `boot.light` | dressing | light-armour | boot | The hospital only lets those who walk away. | Hospital. |
| "Do not roll" box | `crate.heavy` | dressing | heavy armor | box | The inscription on the side refers to the hero. | Port port |
| personal case file | `ledger.heavy` | dressing | heavy armor | ledger | The thick case keeps the punch longer than the thin one. | Archives |
| signage "Department of the issuance of deeds" | `signboard.heavy` | dressing | heavy armor | signage | It's on your chest, it's the line. | Guild |
| "Safety Receipt" mail | `mail.heavy` | dressing | heavy armor | mail | Each ring is recalculated. The missing rings are inscribed in a separate line. | Forge |
| Shutter "Closed for Lunch" | `shutter.heavy` | dressing | heavy armor | shutter | He closes the hero from other people's looks and plates. | tavern |
| Bell "Parade Armor for the Back Rows" | `bell.heavy` | dressing | heavy armor | pellet | It looks majestic from the back, from there to watch. | Guild |
| junction | `rope.trinket` | accessory | quilt | rope | Holds pants and a ship. The ship is stronger. | Port port |
| "For good luck, with a return" | `horseshoe.trinket` | accessory | quilt | horseshoe | Luck is leased until the first victory. | Forge |
| spoonful "Smooth, stately" | `spoon.trinket` | accessory | quilt | spoon | Measures potion and patience. Patience with a slide. | Hospital. |
| scroll "Permission to exploit" | `scroll.trinket` | accessory | quilt | scroll | The expiration date is over. The feat counts anyway. | Archives |
| "Health candle" | `candle.trinket` | accessory | quilt | candle | She's put up as a hero, and she's a hero. | Temple |
| vow amulet | `medallion.trinket` | accessory | quilt | amulet | It's given to those who promised to come back. It helps to contain. | Temple |
| stamp | `seal.trinket` | accessory | quilt | seal | No ink, it's a powerhouse. | Guild |
| "For the in-house" | `mug.trinket` | accessory | quilt | cup | They're gonna recognize their own people. | Guild, Tavern |
| Cabbage "Bait" | `cabbage.trinket` | accessory | quilt | cabbage | The beast goes to the cabbage. The hero goes to the beast. | Forest |
| "Reception key" | `key.trinket` | accessory | quilt | key | The guild hasn't locked the door in a year. | Guild |

### 6.1 Names in cases

| Namely | Parental | Dative | A guilty one. | Creative. | Proposed |
|---|---|---|---|---|---|
| night shift | "Night Shift" ladle | "Night Shift" ladle | night shift | "Night Shift" ladle | "Night Shift" ladle |
| "Spare by inventory" oars | "Spare by inventory" | "Spare by inventory" oars | "Spare by inventory" oars | "Spare by inventory" oars | "Spare by inventory" oars |
| Fish "Control Purchase" | Fish "Control Purchase" | Fish "Control Purchase" | "Control Purchase" fish | "Control Purchase" fish | Fish "Control Purchase" |
| The Last Seal mace | "The Last Seal" maces | "The Last Seal" mace | The Last Seal mace | The Last Seal mace | "The Last Seal" mace |
| "Opening by Act" scrap | "Actomation by Act" scrap | "Actomation by Act" scrap | "Opening by Act" scrap | "Opening by Act" scrap | "Opening by Act" scrap |
| "Whistle Abolished" teapot | "Whistle Abolished" teapot | The Whistle Abolished | "Whistle Abolished" teapot | "Whistle Abolished" teapot | The Whistle Abolished |
| "For the Serious Sick" spoon | Spoons for the Serious Sick | "For the Serious Sick" spoon | "For the Serious Sick" spoon | "For the Serious Sick" spoon | "For the Serious Sick" spoon |
| "Under receipt" hammer | "Under receipt" hammer | "Under receipt" hammer | "Under receipt" hammer | "Under receipt" hammer | "Under receipt" hammer |
| Sample sword | Sword "Sample" | The Sample sword. | Sample sword | with the sword "Sample" | The Sample sword. |
| "By the Mark" axe | tag-axe | tagged axe | "By the Mark" axe | "By the Mark" axe | "By the Mark" axe |
| squirm | chop-pan | chop-pan | chop-pan | chop-pan | chop-pan |
| "Table Device" dagger | "Table Device" dagger | "Table Device" dagger | "Table Device" dagger | with a dining device | "Table Device" dagger |
| "From all doors" key | The key "From all doors" | The key "From all doors" | "From all doors" key | The key "From all doors" | "From all doors" key |
| "Issued for the Deed" spear | "Issued for the Deed" spear | "Submitted to the Deed" spear | "Issued for the Deed" spear | "Issued to the Deed" spear | "Issued for the Deed" spear |
| scythe | scythe | scythe | scythe | slanted hay on the edge | scythe |
| "Three Arguments" pitchforks | pitch "Three Arguments" | "Three Arguments" pitchfork | "Three Arguments" pitchforks | Three Arguments fork | "Three Arguments" pitchfork |
| picket | "Tag in the tab" pickaxes | "Tag mark on the card" picket | "Tag mark" pickaxe | "Tag mark on the card" pickaxe | "Tag mark on the card" picket |
| "Laying-up" shovel | "Laying-up" shovels | Shove "Layout" | Shove "Layout" | with a shovel "Layout" | Shove "Layout" |
| "Morning Rite" broom | Morning Rite broomstick | The Morning Rite Broomstick | The Morning Rite broom | "Morning Rite" broomstick | The Morning Rite Broomstick |
| "Chamber clean" mop | "Chamber clean" mop | Swab "Chamber clean" | "Chamber clean" mop | with a mop "Chamber clean" | Swab "Chamber clean" |
| science-scoop | "Science" robbery | scoop | science-scoop | scoop | scoop |
| The Final Solution anchor | The anchor of the Final Solution | The anchor of the Final Solution | The Final Solution anchor | The anchor of the Final Solution | The anchor of the Final Solution |
| Sekira "Expanding Powers" | "Extension of authority" sequirs | Sekire “Extending Powers” | Expanding Powers Sekiru | Sekira "Expanding Powers" | Sekire “Extending Powers” |
| The penitent shop | penitential shops | "For the penitents" | penitential | "For the penitents" | "For the penitents" |
| Spare wheel | Spare wheels | Spare wheel | Spare wheel | Spare wheel | Spare wheel |
| "Nabat according to instructions" bell | "Battle by Instruction" bells | The bell "Battle according to instructions" | "Nabat according to instructions" bell | The bell "Battle according to instructions" | "Battle by Instruction" bell |
| Old omen bow | Old omen bow | Old omen bow | Old omen bow | Old omen onions | Old omen onions |
| crossbow "Assembly by drawing" | crossbow "Assembly by drawing" | Crossbow "Assembly by drawing" | crossbow "Assembly by drawing" | crossbow "Assembly by drawing" | crossbow "Assembly by drawing" |
| sling "hands-on" | "Slings of handy means" | "Sling" means "sling" | I'm asking for "Hands-off" | "Slinging" means of handcraft | "Sling" means "sling" |
| The crutches of the staff that was prescribed | The crutches of the staff that was prescribed | The crutches of the staff that was prescribed | The crutches of the staff that was prescribed | The crutches of the staff that was prescribed | The crutches of the staff that was prescribed |
| The staff "Admission to Miracles" | The staff "Admission to Miracles" | "Admission to Miracles" staff | The staff "Admission to Miracles" | "Admission to Miracles" staff | The staff "Admission to Miracles" |
| "The Master's Demonstration" | "The Master's Dedication" | "The Master's Dedication" | "The Master's Demonstration" | "The Master's Dedication" | "The Master's Demonstration" |
| "Escape exit" shield | "Escape exit" shield | "Escape exit" shield | "Escape exit" shield | "Escape exit" shield | "Escape exit" shield |
| Hot-serve pot | The Hot Serves | I'm against the hot serve. | Hot-serve pot | vs. "Hot serve" | against "Hot Serve" |
| Under the seal cover | Under the seal covers | Under the seal cover | Under the seal cover | under the seal cover | Under the seal cover |
| "Small Claims" | "Small Claims" | "Small Claims" | "Small Claims" | "Small Claims" | "Small Claims" |
| "Don't Get Up" pot | "Don't Get Up" pot | "Don't Get Up" Pot | "Don't Get Up" pot | "Don't Get Up" Pot | "Don't Get Up" Pot |
| "Hard Position" millstones | Tough Position millstone | "Hard Position" millstone | "Hard Position" millstones | "Hard Position" millstone | "Hard Position" millstone |
| draught | draught | draught | draught | draught | draughts of the water drain |
| "Training" shield | "Training" shield | "Training" shield | "Training" shield | "Training" shield | "Training" shield |
| "Out of Alert" bell | "Out of the Alert" bells | "Out of the Alert" bell | "Out of Alert" bell | "Out of the Alarm" bell | "Out of the Alert" bell |
| list-catching | List-based capture network | List-based capture network | list-catching | by the list-catching network | List-based capture network |
| Code of Practice | ledger "Code of Rules" | "Code of Rules" | Code of Practice | "Code of Rules" | "Code of Rules" |
| scroll "Instructions for feat" | scroll "Instructions for feat" | scroll "Instructions for feat" | scroll "Instructions for feat" | scroll "Instructions for feat" | The "Instructions for the Deed" |
| candle "Working day extended" | candles "Working day extended" | The candle "Working day extended" | The candle "Working day extended" | The candle "Working day extended" | The candle "Working day extended" |
| Grimoire "Hero Memoir" | Grimoire "Hero Memoir" | Grimoire "Memoir of the Hero" | Grimoire "Hero Memoir" | Grimoire "Hero Memoir" | Grimoire "Hero Memoir" |
| Lantern for Secret Operations | Lamp for Secret Operations | The Lantern for Secret Operations | Lantern for Secret Operations | Lamp for Secret Operations | Lamp for Secret Operations |
| "Seeed of Reason" | "Seeed of Reason" | "Seeed of Reason" | "Seeed of Reason" | "Seat of Arguments" | "Seeed of Reason" |
| Cold compress towel | Cold compress towels | Cold compress towel | Cold compress towel | with a cold compress towel | Cold compress towel |
| towel "Compress on schedule" | towels "Compress on schedule" | towel "Compress on schedule" | towel "Compress on schedule" | with a towel "Compress on schedule" | towel "Compress on schedule" |
| "According to a coupon robe" | zip-coat | "By coupon" robe | "According to a coupon robe" | with a coupon robe | "On the ticket" robe |
| Drying network | Drying network | Drying network | Drying network | Drying network | Drying network |
| janitorial | janitorial | tavern | janitorial | "Official" apron | "Official" apron |
| scroll "In two copies" | scroll "In two copies" | scroll "In two copies" | scroll "In two copies" | scroll "In two copies" | "In two copies" scroll |
| "By Signs" jacket | "By Signs" jackets | "According to the Signs" jacket | "According to the Signs" jacket | "According to the Signs" jacket | "According to the Signs" jacket |
| "Extract from your own move" boots | "Extract from your own move" boot | "The Excerpt from Your Own Shoes" | "Extract from your own move" boots | "The Excerpt from Your Move" | "The Excerpt from Your Move" |
| "Do not roll" box | "Do not roll" box | Do Not Twirl Box | "Do not roll" box | Do Not Twirl Box | "Do Not Twirl" box |
| personal case file | "Personal matter" | "Personal matter" file | personal case file | "Personal matter" file | "Personal matter" file |
| signage "Department of the issuance of deeds" | Signage "Department of the issuance of deeds" | Signage "Department of the issuance of deeds" | signage "Department of the issuance of deeds" | The "Department of the Execution of Deeds" sign | Signage "Department of the issuance of deeds" |
| "Safety Receipt" mail | "Safety Receipt" mail | "Save receipt" mail | "Safety Receipt" mail | "Safety Receipt" mail | "Save receipt" mail |
| Shutter "Closed for Lunch" | Shutter "Closed for Lunch" | Closed for Lunch Shutter | Shutter "Closed for Lunch" | We're going to shut down for lunch. | Shutter Shutter for Lunch |
| Bell "Parade Armor for the Back Rows" | The bells "Parade Armor for the Back Rows" | The bell "Parade Armor for the Back Rows" | Bell "Parade Armor for the Back Rows" | The bell "Parade Armor for the Back Rows" | The bell "Parade Armor for the Back Rows" |
| junction | junction | The Belt of the Marina | junction | The Belt of the Marina | The Belt of the Marina |
| "For good luck, with a return" | "For good luck, with a return" | "For good luck, with a return" | "For good luck, with a return" | "For good luck, with a return" | "For good luck, with a return" |
| spoonful "Smooth, stately" | "Smooth, stately" spoons | "Smooth, stately" spoon | "Smooth, stately" spoon | "Spoonful, stately" | "Smooth, stately" spoon |
| scroll "Permission to exploit" | scroll "Permission to exploit" | scroll "Permission to act" | scroll "Permission to exploit" | "Permission to Deed" scroll | "Permission to Deed" scroll |
| "Health candle" | "Health candles" | "For Health" candle | "Health candle" | "For Health" candle | "For Health" candle |
| vow amulet | vow-amulet | oath-amulet | vow amulet | vow-amulet | oath-amulet |
| stamp | "Certificate" seal | "Certificate" seal | stamp | stamped | "Certificate" seal |
| "For the in-house" | "For Yourself" | "For Yourself" | "For Yourself" | "For Yourself" | "For Yourself" |
| Cabbage "Bait" | Cabbage "Bait" | Cabbage "Bait" | bait cabbage | cabbage "Bait" | Cabbage "Bait" |
| "Reception key" | "Entry" keys. | The "reception" key. | "Reception key" | "Enterprise" key. | The "reception" key. |
| The Roll of Family Persuasion | Rollers of family persuasion | The Crack of Family Persuasion | The rollercoaster of family persuasion | A rolling stone of family persuasion | The Crack of Family Persuasion |
| Field defense boiler cap | Field defense boiler caps | Field defense boiler cover | Field defense boiler cap | Field defense boiler cap | Field defense boiler cover |
| Weekend clothes for every day | Weekend clothes for every day | Weekend clothes for every day | Weekend clothes for every day | Weekend clothes for every day | Weekend clothes for every day |

## 7. Origins and pools

The rule is called character-equipment, and the pool is pairs that fall out and are sold with that origin, and the blacksmith sells the city origin, and the rest are mined in the field.

| Origins | id | Who gave it away? | Type of rule | Tags | A phrase | Text in a card | Town |
|---|---|---|---|---|---|---|---|
| Guild | `guild` | guild | `on_quest` | — | guild | +1 to all characteristics of the thing, while the Guild's order is in force | yes |
| Port port | `port` | port | `in_place` | — | port | +2 to all characteristics of things on the coast and on the way there | yes |
| Forge | `smith` | smithy | `sturdy` | — | blacksmith | Durability ×1,5, repairs are cheaper by a quarter | yes |
| Hospital. | `hospital` | town-hospital | `wounded_heal` | — | hospital | Treatment for +2 when health is below half | yes |
| Archives | `archive` | subterranean | `vs_tag` | undead, construct, bureaucrat | archived | +2 damage against undead, constructs and officials | no |
| tavern | `tavern` | tavern | `at_night` | — | tavern | +1 to all characteristics of a thing at night | yes |
| Temple | `temple` | candle-tree | `when_guarding` | — | temple-dwelling | +2 Armours in the Defend and Flight Rounds | yes |
| quarry | `quarry` | quarry | `vs_tag` | beast, vermin | quarry | +2 damage against animals and pests | no |
| Forest | `forest` | cordon-wood | `vs_tag` | beast | woodland | +2 damage against animals | no |

| Origins | id | par | pool |
|---|---|---|---|
| Guild | `guild` | 14 | `sword.slash`, `spear.thrust`, `wand.cast`, `staff.cast`, `scroll.focus`, `tome.focus`, `shield.guard`, `signboard.heavy`, `scroll.padded`, `leather.light`, `seal.trinket`, `mug.trinket`, `key.trinket`, `bell.heavy` |
| Port port | `port` | 8 | `oar.blunt`, `fish.blunt`, `anchor.two_handed`, `net.focus`, `barrel_lid.guard`, `crate.heavy`, `net.cloth`, `rope.trinket` |
| Forge | `smith` | 10 | `sword.slash`, `axe.slash`, `war_hammer.blunt`, `great_axe.two_handed`, `crossbow.ranged`, `kettle.blunt`, `grater.guard`, `shield.guard`, `mail.heavy`, `horseshoe.trinket` |
| Hospital. | `hospital` | 9 | `spoon.blunt`, `crutch.cast`, `mop.polearm`, `wet_towel.focus`, `chamber_pot.guard`, `wet_towel.cloth`, `robe.cloth`, `boot.light`, `spoon.trinket` |
| Archives | `archive` | 8 | `seal.blunt`, `key.thrust`, `bell.two_handed`, `door.guard`, `ledger.focus`, `candle.focus`, `ledger.heavy`, `scroll.trinket` |
| tavern | `tavern` | 10 | `ladle.blunt`, `dagger.thrust`, `frying_pan.slash`, `sling.ranged`, `colander.focus`, `baking_tray.guard`, `apron.padded`, `shutter.heavy`, `mug.trinket`, `lantern.focus` |
| Temple | `temple` | 6 | `broom.polearm`, `bench.two_handed`, `bell.guard`, `candle.focus`, `candle.trinket`, `medallion.trinket` |
| quarry | `quarry` | 6 | `pick.polearm`, `shovel.polearm`, `crowbar.blunt`, `wheel.two_handed`, `millstone.guard`, `sling.ranged` |
| Forest | `forest` | 9 | `axe.slash`, `scythe.polearm`, `pitchfork.polearm`, `rake.polearm`, `bow.ranged`, `net.focus`, `trough.guard`, `leather.light`, `cabbage.trinket` |

## 8. Starting things (outdated identifiers)

The models are not changed: `godot/assets/gear/rolling_pin.glb` and `gear/pot_lid.glb` (spare `godot/assets/rolling_pin.glb`, `pot_lid.glb`), `starter_outfit` - the former tunic.

| id | Name of name | Slot | power | skill | Sale | Signed |
|---|---|---|---|---|---|---|
| `rolling_pin` | The Roll of Family Persuasion | right-hand | 8 | `attack` | 2 | Cuts dough and doubts. Doubts are more likely. |
| `pot_lid` | Field defense boiler cap | second-hand | 1 | `defend` | 2 | Covers the cauldron and the hero. Heroes, on a residual basis. |
| `starter_outfit` | Weekend clothes for every day | dressing | 0 | `healing` | 2 | It was given out for every day. It was not a feat. |

## 9. First finds (script)

- `scripted.first_finds`: `ladle.blunt.tavern.1`, `apron.padded.tavern.1`, `baking_tray.guard.tavern.1` are the first three new world clothing drops, in order, the quality of `white`.
- `scripted.archive_find`: `door.guard.archive.<rank>` is the first rare and better drop in the Archive; the first chest of the Archive gives at least `blue`.

## 10. Starting kit of adventurers

`adventurers` links the visual identity of the adventurer (`ADVENTURERS` in `campaign.py`) with a second-ranked recipe.

| Visual id | Recipe |
|---|---|
| `mage_staff` | `staff.cast.guild.2` |
| `healer_staff` | `staff.cast.guild.2` |
| `mage_robe` | `robe.cloth.hospital.2` |
| `healer_robe` | `robe.cloth.hospital.2` |
| `war_axe` | `axe.slash.smith.2` |
| `longsword` | `sword.slash.guild.2` |
| `plate_armor` | `mail.heavy.smith.2` |
| `paladin_plate` | `mail.heavy.smith.2` |
| `steel_shield` | `shield.guard.smith.2` |
| `hunting_bow` | `bow.ranged.forest.2` |
| `hunter_fallback` | `bow.ranged.forest.2` |

## 11. Traces (17)

No more than three per copy. No numerical bonus: a trace is a bio in the card and a sticker on the model. When put, character-equipment speck.

| Track. | id | A phrase | Recording on a card |
|---|---|---|---|
| fang-mark | `fang_mark` | fang-marked | Left by the beast in battle. |
| nail-mark | `claw_mark` | nail-marked | Left by a pest in combat. |
| bone-scratch | `bone_scratch` | bone-scratched | Left undead in battle. |
| dent | `dent` | dented | Left in the construct in battle. |
| stain | `ink_stain` | stained | The official signed without looking. |
| denture | `mimic_bite` | tooth-piercing | The chest was full of teeth. |
| horn | `forge_scorch` | tanned | The horn of the fortress marked the thing. |
| seed patch | `semen_patch` | patched | The blacksmith patched up what was still in service. |
| sealed | `surrender_stamp` | stamped | The guild put a mark on the report and on the hero. |
| stretcher-crank | `stretcher_dent` | stretcher-drum | The hero returned to the hospital lying down. |
| circle | `mug_ring` | circled | The circle was put on what was at hand. |
| drop-wax | `wax_drop` | drop-waxed | The candle in the temple was close. |
| salt-plate | `salt_bloom` | salt-plated | The coast left a list of things. |
| stone-knife | `stone_chip` | stone-shaped | The quarry marked the thing on the record. |
| tar-spot | `resin_smear` | tar-stained | The forest left its seal. |
| cardboard | `card_crease` | cardboard | Won in the night game. |
| gift-stick | `gift_ribbon` | gift-ribbon | It's from above, no inventory. |
| arena-mark | `arena_mark` | arena-marked | The thing is won in the arena. |
