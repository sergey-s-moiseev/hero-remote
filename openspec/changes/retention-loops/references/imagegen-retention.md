# Tasks for ImageGen: holidays, honor board and traces of stories

Texts ready to be inserted; Sergey generates. Sets are already covered: [icons of F and G sheets and 30 of](../../gear-expansion/references/imagegen-gear-v2.md) set model sheets. Here are the rest of the retention-loops: holiday sets, honors board and plot traces. In the first pass, all of these are primitives; pictures are the second pass on [plan-no-ass.md](../../plan-no-assets.md).

## 1. Types of “How to Become” – 7

Preamble:

~~~text
Stylized hand-painted concept art for a chunky cartoon parody 3D RPG village, matte
materials, broad rounded shapes, warm cream, ochre and chestnut palette with muted
turquoise accents, no lettering on any sign, no text, elevated three-quarter view
like a game camera, soft late-afternoon light.
~~~

| Identifier | Mission (after the preamble) |
|---|---|
| `preview_harvest` | The village square during the harvest festival: garlands of wheat sheaves and pumpkins strung between lantern posts, a long table with pies, a haystack for children, villagers in aprons, a fiddler on a bench. |
| `preview_fair` | The same square as a foreign-goods fair: striped canvas tents, exotic crates with lead seals, a ship lantern display, an outlandish merchant in a strange hat showing a brass instrument to curious villagers. |
| `preview_ship_arrival` | The trade port on arrival day: a moored cog with furled sails, stevedores carrying crates up a ramp, a harbor master with a ledger on the pier, coils of rope, gulls. |
| `preview_card_tournament` | The guild hall at the night card tournament: three tables with candles, spectators with mugs, a scoreboard board with blank tally marks, a winner raising a small cup. |
| `preview_honor_board` | The guild master's office with the honor board: a tall wooden board with blank rows of small portrait medallions and chalk tally marks, a stool, a candle, the master adjusting a medallion. |
| `preview_beacon_lit` | The mountain pass at dusk with the lighthouse of the finished story: a whitewashed tower with a steady warm flame, a memorial plank on a post nearby, a guard saluting. |
| `preview_digest_panel` | The travel-journal-style digest overlay: an open leather journal page with seven blank ink lines and small hand-drawn margin icons (a coin, a mug, a sun, a shield), cream paper, ochre ink. |

Format: 1536×1024 or close, album.

## 2. Model reference sheets - 8 tasks

Preamble as model sheets in [imagegen-landmarks.md](../../landmarks-rework/references/imagegen-landmarks.md) (FRONT/SIDE/TOP + three-quarters, isolated object).

| Identifier | Object (after the preamble) |
|---|---|
| `garland_pole` | A festival pole: a stout wooden post with hooks, strung with wheat sheaves, dried flowers and small pumpkins on twine. |
| `fair_tent` | A striped canvas fair tent: pitched awning with wooden poles and pegs, a counter front with folded shutters, a small flag on top. |
| `ship_cargo` | Festival port cargo: a stack of three exotic crates with lead seals and stencilled-free markings, a ship lantern, a coil of rope on top. |
| `tournament_board` | A card tournament scoreboard: a wooden board with blank chalk tally rows and small pegs, hanging on two ropes. |
| `honor_board` | A tall guild honor board: dark oak frame, rows of round blank brass medallion sockets with chalk marks beside each, a small laurel carving on top. |
| `medallion_brass` | A round brass portrait medallion, blank face with an engraved border and a pin on the back. |
| `memorial_plank` | A story memorial plank: a weathered board on a sturdy post with a carved flame emblem without letters, small offerings niche at the base. |
| `beacon_flame` | A lighthouse beacon head: a whitewashed stone drum with glass panes and a steady warm flame bowl inside. |

## 3. Atlas of Vignettes Digest - 16 cells

The leaf cap:

~~~text
Use case: illustration-story. Make ONE SQUARE atlas of exactly 16 small hand-painted
vignette icons, 4 columns and 4 rows, edge-to-edge, no gutters, frames or text.
Hand-painted satirical fantasy RPG style, chunky caricature forms, matte materials,
visible brush marks, warm ochre, chestnut and muted teal, soft dark occlusion accents.
Each vignette is ONE clear pictogram of the listed subject on a uniform cream paper
circle, ink-drawn margin doodle feel, no faces in close-up, no letters, no numbers,
no watermark. Output is the 4x4 vignette atlas alone.
~~~

Cell lines:

~~~text
Row 1, column 1: a found item — a small chest opened, one glowing trinket above it.
Row 1, column 2: a battle won — crossed rolling pin and wooden sword over a defeated boot.
Row 1, column 3: a defeat — an empty helmet with a crumpled note tucked in it.
Row 1, column 4: a promise — two mugs clinking over a small calendar sheet.
Row 2, column 1: a harvest festival — a wheat sheaf tied with a ribbon.
Row 2, column 2: a fair — a striped tent with one exotic fruit in front.
Row 2, column 3: a ship arrival — a small cog with furled sail and a coiled rope.
Row 2, column 4: a card tournament — two cards and a small cup.
Row 3, column 1: the honor board — a brass medallion with a laurel sprig.
Row 3, column 2: a story stage — a lamp being lit on a post.
Row 3, column 3: weather — a cloud raining into an upside-down umbrella.
Row 3, column 4: a hangover — a mug with a small storm cloud above it.
Row 4, column 1: a quarrel — two speech curls bumping like rams.
Row 4, column 2: a level up — an hourglass with a tiny pennant.
Row 4, column 3: the arena — a crossed pair of wooden swords over sand.
Row 4, column 4: sleep — a closed eye with three z-shaped curls.
~~~

### Game atlas v84

The prompt was used in the built-in ImageGen for v84. In the game, the atlas was replaced with images from Godot and painted interface icons.

~~~text
Use case: illustration-story. Make one square atlas of exactly 16 small hand-painted vignette icons in a strict evenly spaced 4 by 4 grid. Each pictogram centered inside its own equal square cell, a margin of blank space about 18% on all four sides, no artwork crossing cell edges. Background solid ivory cream #f3e6cb throughout. No painted frames, labels, letters, or numbers. Medieval Russian village fantasy satire with chunky toy-like brush painted forms, strong clear dark outlines, matte, chestnut, warm ochre, forest teal, oxblood details. Icons need to be identifiable at 44px. Left to right row one: open wooden treasure chest with gem; crossed rolling pin and short wooden sword; dented empty iron helmet; two clinking wooden tankards. Row two: tied golden wheat sheaf; red and cream striped market tent; tiny wooden sailing cog with folded sail; two playing cards with gold cup. Row three: brass medal with laurels; warm flame in a lantern on a post; blue-grey cloud with rain and lightning; rolled parchment tied with red ribbon. Row four: two speech bubbles bumping; brass hourglass; crossed wooden swords over round patch of sand; rising sun over green village rooftops. Output only the tidy 4x4 asset atlas.
~~~

## 4. Order.

First, the views are a confirmation of direction; then the model sheets and the vignette atlas, and everything goes into the slots of the primitives of the first pass without changing the logic.

## Illustrations of the board and magazine

Built-in ImageGen, 2026-12-01. Two sheets are cut from individual WebP images.

- `hero_remote/static/art/honor/`: "Oak-branched medals of gold, silver and bronze on burgundy, blue and green ribbons, a brass-starred guild shield, a flat dark background, a single sheet of 2 × 2, without inscriptions."
- `hero_remote/static/art/quests/`. Request: "Four broad errand illustrations on a 2 × 2 sheet: a bridge in the autumn forest, an archive arch with a lantern and a chest, a board by a wooden guild, a fortress by a mountain pass. imitation of engravings, muted ocher and greens, without inscriptions."
