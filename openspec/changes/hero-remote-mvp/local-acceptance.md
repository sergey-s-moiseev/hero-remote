# Accepting a local campaign

## Combat Tactics and Jev Surveillance

- Fighting is allowed on local action with a delayed response Jev. the Journal links the later offer to the initial round and revision.
- Distraction with subsequent blow through the defense, preservation of the hero's lesson and transfer of the memory of the mercenary from the detachment to an independent sortie were checked.
- We've verified that the familiar situation remains local after loading, and the change in risk reopens the observation.
- The 238 tests were run with a separate PostgreSQL. Parallel queries share the provider's cumulative limit. The tests used fake answers and did not spend money.

## Characters, memory and cues

- The v53 assembly passed 228 tests with a separate PostgreSQL. Godot exported, HTTPS gives away the v53 package and the hero creation form. The booth base is cleaned and ready for the first world.
- Checked the reactions of all 23 named characters, the differences of opponents and three sources of local errands. The stand records AI worlds and costs in PostgreSQL.
- The stand features a valid Jev selection, DeepSeek's backup combat selection and DeepSeek's personal replica, and a serial quality and cost check remains open.
- Local check confirms a change in hiring response after a shared experience and a one-time relationship update when the episode is repeated.
- Checked the transition of compatible old saves to a new profile, the mercenary's memory is available after downloading a self-driving foray, transferring known meetings saves the NPC interlocutor.
- The Transport Switch Verification confirms that the personal context of the NPC is transferred to DeepSeek, and in HTTP end-to-end, the character's replica appears under his name, while the internal context remains on the server.
- The vote recognition checks for the series of sessions remain open.

## Editor's accepted pilot

- The owner received a male hero and a starter editor on the stand after editing the eye grid and nosebrow, checked live preview and switching of hand-drawn cards, for the 25 version confirmed matching the booth package with the local export of Godot.
- HTTP checked for the creation and re-loading of selected appearance, the deviation of the ID out of range and the availability of 12 portraits. For two head shapes and three expressions, one surface layer was tested in the area of both eyes. Close-up was checked in Blender.
- The pilot uses the original Meshy body, prepared in Blender, and leg motion from Mixamo Walking. Skin tone and hair color apply to the 3D model. Painted cards and the circular portrait vary with face and hairstyle. The full portrait palette, female profile, and modular gear are tracked in the [MVP tasks](tasks.md).

## Checking the current local assembly

- Chrome has a radar signature that is 360 and 1280 pixels wide, and when you change the short, two-line and cropped signatures, the radar height and position matched.
- The booth upgrade from 12 to 13 was verified over HTTPS. `/health` confirmed access to PostgreSQL, `/api/view` returned `/scene/v13/` and the available voiceover Silero. The scene pack matched local export. The app container was recreated when it was laid out.
- 145 Python tests passed 143, two PostgreSQL integration tests were skipped without a test connection. JavaScript and strict OpenSpec validation passed.
- It is verified that the hero himself takes and gives orders at the crossing and in the quarry, and the local target and passage through the ford are saved when loading.
- The hospital resurrection, the one-retirement ligation, the Prana Prayer, the visible time of the multiple tabs, Godot, the ward, the doctor, and seven signage.
- Lake and mountain errands, hairdressing, long trust runs and cost comparisons with the providers included remain on the plan.

## Checks of previous cut

- The 92 Python test passed, one missed. OpenSpec passes rigorous testing, JavaScript passes syntax testing.
- Godot checks cover both chest outcomes, approach, keeping the group's positions when turning the hero, and the pet's paw movement.
- Simulation tests check the sale of a full backpack, preservation of potions, payment and preservation of the rank of the pet, the effects of three types and recovery of the foray.
- The track Behind the Sealed Door comes as `dungeon.mp3`. Tested the selection of an underground theme and a smooth return to surface music.

- The saving of the event time after the restart, formatting Moscow time in the client and displaying the old record without a time stamp were checked.

## Previous assembly

- 70 tests are running locally, 69 passed, PostgreSQL test missed without a test connection.
- OpenSpec’s strict validation for `hero-remote-mvp` has passed.
- Five campaigns on 16 000 active tics went to the defeat of the boss. In runs checked the level limits when taking orders, mandatory group for rare opponents, passing side missions, repairs, breakdowns and deals.
- Chrome has tested both character models, the rolling of gear, the disappearance of a broken thing, the quality bonus, the levels and rarity of errands, the group and the tags of elite targets. In separate scenes, the chest, facial expressions, the forge, the bodies and the guild members were checked.
- The automatic file log Godot is disabled for desktop launch, and its rotation caused the engine to crash on macOS. Exports keep a separate log in `.bench/godot-export.log`.

## History of acceptance of the prototype

Below are the results of previous checks. [Development Plan](tasks.md)

| Phase | Results of the verification | It's left. |
|---|---|---|
| 1 | 12 control situations. In training battles with 600 the number of appeals for the decisions of the hero was 2353, 720 and 480. With the adversaries, 4706, 3073 and 2833 (1,66×). 419 victory 181 escape in all modes, the median. 6 seconds. A matrix of 48 language and order checks. | Real Behavioral Matrix, p95, a complete campaign comparison experiment. |
| 2 | Python 3.14, FastAPI 0.165.0, Godot 4.6.3, PostgreSQL 16.8. The server provides a versioned snapshot, cursor and events. Web-assembly is designed to display the known server graph and route, and combat animation uses the events of the allowed rounds. | Production Meshy → Blender → Mixamo, geometric and browser acceptance. |
| 3 | Creating a world, a few tabs, pause, repeat a sign, restore a log and RNG state. SQLite and PostgreSQL are tested with the second simulation process prohibited. | Check migration on the next version of the format and the long load of sessions. |
| 4–6 | Seed 42 went from town to the first win over the boss on the 4157 tick. Saving on the 899-m tick and resuming to 4399-th coincided with a continuous run. The win again used the identity of the same boss and did not give out 50 gold. | Balance on a series of worlds, check reactions to signs and classes, complete set of setting outcomes. |
| 7 | Factbook and author's lines: DeepSeek adapter chooses a replica from the allowed options, budget and timeout separate. | Paid narrative verification, dynamic dialogue and editorial acceptance. |
| 8 | Godot imports two bodies, clothes and individual items. Both profiles have been synchronized with ten poses. The interface has an adjustable sound, a map, a backpack, a diary and a prana. Compressed WebAssembly — 9 423 770 byte. | Final models and audio, FPS measurements, visual acceptance in Chrome and Firefox. |
| 9 | 52 passed local regressions and strict OpenSpec validation. PostgreSQL test was run separately on 16.8. HTTP verification confirmed the creation of the world, rejecting the gold swap, pause, delivery of sound and a single application of the sign. | Blind playtest, full requirements audit, actual cost of active hour. |

In a series of 30 local worlds on 5 000 active tics, each 21 hero managed to defeat the boss. Specializations were distributed as 12 magicians, 10 knights and 8 workaround specialists. The server took 69 positive and 40 negative interventions.
