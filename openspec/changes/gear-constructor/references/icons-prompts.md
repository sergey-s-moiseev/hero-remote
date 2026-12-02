# ImageGen jobs: icons of things, all 75

Ready-made texts on the conveyor [icons.md](icons.md). There is no need to invent anything in the implementation: the artist transfers the lines to `references/icons-prompts.json` and substitutes references. Sergey generates.

Markings in the rows of cells: the shape and detail of the base - from [models-v1.md](models-v1.md), section 2.1; details of the alteration - section 2.2. Clothing is shown on a neutral torso block without head and hands.

## The hat of each leaf

~~~text
Use case: illustration-story. Make ONE SQUARE atlas of exactly 25 square game item icons,
5 columns and 5 rows, edge-to-edge, no gutters, borders, frames or text.
Image 1 is the painting style only: hand-painted satirical fantasy RPG icon, chunky
caricature 3D form, matte materials with visible brush marks, broad readable colour blocks,
crisp dark occlusion accents, warm ochre, chestnut brown and muted teal. Ignore its subject.
Image 2 is the exact cell-by-cell 3D reference: paint EACH reference object in the same cell,
keeping its silhouette, proportions, every large part and the one characteristic detail.
Show every object alone, centred, at the same three-quarter angle, lit from the upper left,
filling about three quarters of its cell, nothing cropped.
Treat each object with respect: ordinary household things and plain weapons presented like
serious equipment, no faces, no characters, no hands, no magic glow, no extra ornaments.
Uniform flat dark cool gray backdrop (#20242a) in every cell, one shade, no shadows on it.
No letters, numbers, logos, watermarks, interface graphics, empty cells or duplicates.
Output is the 5x5 item atlas alone.
~~~

For sheets shorter than 25 cells, a line is added: `Cells listed as backdrop are plain backdrop only, same gray, nothing in them.`

## Leaf P – pilot, 15 icons

References: `hero-remote-mvp/references/visual/starter-equipment/pot-lid-shield-v1.png` style standard; render sheet P.

~~~text
Row 1, column 1: door shield — narrow warehouse door plank with an uneven top, an iron handle and a latch on the front; iron rim around the edge, one iron bracket; grip straps on the back not visible.
Row 1, column 2: seal mace — huge round office seal used as a mace head on a short handle; wide brass seal face with a raised border; iron band near the grip end and an iron cap.
Row 1, column 3: crutch staff — wooden crutch used as a staff; padded crossbar at the top; iron ferrule at the far end, wrapped grip, a small charm on a string near the grip.
Row 1, column 4: shuttered lantern — iron hand lantern with a dark metal shutter over the glass; small hinged ring on top; brass frame around the body, loop at the back.
Row 1, column 5: bell cuirass outfit — big brass bell worn as a breastplate with two large pauldrons and a high collar; visible clapper at the bottom; on a plain torso block.
Row 2, column 1: ladle club — deep iron ladle with a long straight handle; iron band near the end of the handle and an iron cap.
Row 2, column 2: apron armor — cream cloth apron with a bib and a wide belt; two knife holes in the front; quilted lining visible at the hem; on a plain torso block.
Row 2, column 3: tray shield — iron baking tray used as a shield; raised rim all around; iron rim binding and one bracket; straps on the back not visible.
Row 2, column 4: anchor on a shaft — heavy iron ship anchor lashed to a long wooden shaft; two wide flukes; two binding wraps along the shaft.
Row 2, column 5: net focus — fishing net stretched in a round wooden hoop; visible knots in the mesh; brass loop at the back.
Row 3, column 1: crate armor outfit — wooden shipping crate worn as a breastplate with a mantle over the shoulders and a belt; planks with protruding battens; on a plain torso block.
Row 3, column 2: tankard charm — squat wooden tankard with two iron hoops; leather cord through the handle with a loop.
Row 3, column 3: rolling pin — chunky wooden rolling pin with two short round handles; dark leather wrap on one handle.
Row 3, column 4: pot lid shield — round slightly convex iron pot lid; big central knob on the front and a rolled rim.
Row 3, column 5: starter outfit — plain ochre cloth tunic with short sleeves, a modest open collar and a patched hem; on a plain torso block.
Rows 4–5, all columns: backdrop.
~~~

## List A - 25 icons: hand weapons

References: style standard; rendering sheet A.

~~~text
Row 1, column 1: oar club — long wooden oar with a broad flat blade; iron band and iron cap at the handle end.
Row 1, column 2: fish club — big stiff fish held by the tail like a club; broad scales and a dull eye; iron band at the tail.
Row 1, column 3: crowbar club — iron crowbar with a flattened claw; iron band at the grip and a cap at the far end.
Row 1, column 4: kettle club — squat iron kettle; curved spout and arched handle on top; iron band under the handle and an iron cap on the spout tip.
Row 1, column 5: spoon club — large wooden spoon with a deep bowl; iron band on the handle and an iron cap.
Row 2, column 1: war hammer — war hammer with a heavy square steel head; wrapped grip, iron band and pommel cap.
Row 2, column 2: sword — straight one-handed sword with a wide blade; iron cross guard, wrapped grip and round pommel.
Row 2, column 3: axe — woodcutter's axe with a broad cheek; iron collar below the head, wrapped grip and pommel.
Row 2, column 4: frying pan sword — iron frying pan with a long handle; iron collar under the pan, wrapped grip and pommel.
Row 2, column 5: dagger — short slim dagger; wrapped grip and round pommel, no guard.
Row 3, column 1: key dagger — huge brass key held like a dagger; bit with two wards at the tip; wrapped grip and pommel.
Row 3, column 2: spear — wooden spear with a leaf-shaped iron head; wrapped grip and pommel.
Row 3, column 3: scythe polearm — long curved scythe blade on a tall wooden shaft; two binding wraps.
Row 3, column 4: pitchfork polearm — three-tined iron pitchfork on a tall wooden shaft; two binding wraps.
Row 3, column 5: pick polearm — iron pick with a pointed beak on a tall wooden shaft; two binding wraps.
Row 4, column 1: shovel polearm — iron shovel with a broad blade on a tall wooden shaft; two binding wraps.
Row 4, column 2: broom polearm — twig broom with a bound brush on a tall wooden shaft; two binding wraps.
Row 4, column 3: mop polearm — rag mop with hanging strips on a tall wooden shaft; two binding wraps.
Row 4, column 4: rake polearm — wooden rake with a row of teeth on a tall wooden shaft; two binding wraps.
Row 4, column 5: great axe — double-bladed war axe on a tall wooden shaft; two binding wraps.
Row 5, column 1: bench weapon — heavy wooden bench carried like a two-handed club; four legs as short spikes; a long shaft lashed underneath with two binding wraps.
Row 5, column 2: cart wheel weapon — wooden cart wheel with eight spokes lashed to a long shaft; two binding wraps.
Row 5, column 3: bell mace — big brass bell on a long wooden shaft used as a mace; two binding wraps.
Row 5, column 4: bow — wooden recurve bow with a taut string; wrapped grip at the middle.
Row 5, column 5: crossbow — wooden crossbow with two short iron prods, a stock and a string; wrapped grip.
~~~

## B-sheet - 25 icons: second hand, light and heavy clothing

References: style standard; rendering sheet B.

~~~text
Row 1, column 1: sling — leather pouch sling with two cords; a cord loop at one end; wrapped grip.
Row 1, column 2: staff — tall wooden staff; iron ferrule at the far end, wrapped grip, a small charm on a string near the grip.
Row 1, column 3: wand — short wooden wand; iron ferrule at the tip, wrapped grip, a tiny charm.
Row 1, column 4: barrel lid shield — round wooden barrel lid as a shield; lead seal tag on a wire; iron rim and one bracket.
Row 1, column 5: grater shield — box grater used as a shield; rows of round holes on both faces; iron rim and one bracket.
Row 2, column 1: chamber pot shield — ceramic chamber pot as a shield; side handle and lid knob; iron rim and one bracket.
Row 2, column 2: millstone shield — round grey stone millstone as a shield; hole in the centre; iron rim and one bracket.
Row 2, column 3: trough shield — wooden washing trough as a shield; hollowed front; iron rim and one bracket.
Row 2, column 4: training shield — plain round wooden shield with an iron boss; two old holes; iron rim and one bracket.
Row 2, column 5: bell guard — brass bell hung on the forearm as a shield; rim turned outward; iron strap and one bracket.
Row 3, column 1: ledger focus — thick cloth-bound account ledger; spine and layered page edges; brass frame ring around it and a loop at the back.
Row 3, column 2: scroll focus — rolled paper scroll with a red seal; brass frame ring and a loop.
Row 3, column 3: candle focus — thick wax candle with a dark wick; brass holder ring and a loop.
Row 3, column 4: grimoire focus — leather-bound book with a brass clasp; brass frame ring and a loop.
Row 3, column 5: colander focus — iron colander with many holes and two side handles; brass frame ring and a loop.
Row 4, column 1: wet towel focus — folded damp cloth with a few droplets; brass ring and a loop.
Row 4, column 2: towel mantle outfit — damp cloth over the shoulders as a mantle with a turned collar; on a plain torso block.
Row 4, column 3: robe outfit — long cloth robe with a bib front, wide skirt, long sleeves and a collar; on a plain torso block.
Row 4, column 4: net mantle outfit — fishing net worn as a mantle with a rope belt; on a plain torso block.
Row 4, column 5: paper vest outfit — quilted vest made of rolled papers with a bib front, a belt and two small pauldrons; on a plain torso block.
Row 5, column 1: leather jacket outfit — light brown leather jacket with a bib front, sleeves, belt and collar; on a plain torso block.
Row 5, column 2: boots outfit — pair of tall leather boots worn as greaves with a belt above; on a plain torso block with legs.
Row 5, column 3: ledger armor outfit — thick ledger worn as a breastplate with a mantle and a belt; page edges at the sides; on a plain torso block.
Row 5, column 4: signboard armor outfit — hanging wooden signboard worn as a breastplate with a belt and two pauldrons; blank painted panel; on a plain torso block.
Row 5, column 5: chainmail outfit — chainmail with a bib front, mantle, sleeves, skirt and collar; on a plain torso block.
~~~

## C-sheet - 10 icons: heavy clothing and trinkets

References: style standard; render sheet C.

~~~text
Row 1, column 1: shutter armor outfit — wooden window shutter worn as a breastplate in two halves, with a mantle and two pauldrons; iron hinges; on a plain torso block.
Row 1, column 2: rope belt — coiled ship rope belt; visible knots; two loose cord ends.
Row 1, column 3: horseshoe charm — iron horseshoe with six nail holes; leather cord through one hole.
Row 1, column 4: spoon charm — small wooden spoon on a leather cord; two measure marks on the handle.
Row 1, column 5: scroll charm — small rolled paper scroll with a red seal; a brass pin through it.
Row 2, column 1: candle charm — small wax candle in a tiny brass pin holder.
Row 2, column 2: medallion — round brass medallion with an engraved border; leather cord.
Row 2, column 3: seal charm — brass office seal stamp with a blank round face; a brass pin on the back.
Row 2, column 4: cabbage charm — green cabbage with loose outer leaves; carried in a small cord net.
Row 2, column 5: key charm — brass key with a two-ward bit; leather cord through the bow.
Rows 3–5, all columns: backdrop.
~~~

## Order.

1. Page P: Sergey looks at the render-paint contact list. If the style or background doesn't match, only the cap is corrected.
2. Lists A, B, C - after the pilot's acceptance.
3. Unaccepted cells are collected in an additional regeneration sheet from the same rows.
