# Stages of MVP development

The owner looked at and accepted the local campaign as a prototype. Both providers are accessed in a single observation (seed 42). The launch is described in README.md, the results and open checks are described in [report](local-acceptance.md). The order sets dependencies; calendar dates are not promised until the first stand. GPT and Kimi work under the same requirements and contracts; the division of tasks between tools does not require a separate runtime.

## Editor's pilot and references

- [x] 8.19 Collect and take on the stand a starter editor with one male profile Meshy, 12 hand-drawn facial and hairstyle combinations, preservation of appearance and close-up check.
- [x] 8.20 Generate portraits for all available male skin tones and hair colors. Check for matching round portraits, cards and matching matching match. The hairless option reuses the portrait between hair colors.
- [x] 8.21 Prepare a female profile from the reference through Meshy and Blender, fit the skeleton, starting clothes and mounts, check brushes, close-up facials, hairstyles when turning, calm stand and walking.
- [x] 8.22 Connect a female profile to an editor and generate her painted portraits from the same physical matrix.
- [x] 8.23 To capture the overall profile style with a pair of portraits and full-figure illustrations. [References](references/visual/hero-pair/README.md)
- [x] 8.24 Take three physiques per profile in the fitting room with the starting suit. Check the male proportions in the profile and fit the sleeve on both profiles with the hand raised. [Approximate](https://hero-remote.test/art/hero-pair-preview/index.html)
- [x] 8.25 Gather ten faces and ten hairstyles per profile in the fitting room, check the switching of four skin tones and four hair colors, save the pilot IDs and 2960 unique combinations on two profiles.
- [ ] 8.26 Prepare and compare portraits of the full matrix with a living model. Check the round portrait, editor cards, HUD and old saves.

## Next session, Asset production

[Procedure for production](asset-production-handoff.md) connects the adopted fitting room with the release of faces, hair and portraits at the stages 8.25–8.26. The complete set of equipment, check joints and the rest of the catalog of parts continue in stages. 2.8–2.10, 8.5–8.8 and 8.17–8.18.

## Movement of the hero

- [ ] 2.5a Collect a control route over the launch area with off-road ground and obstacle, and save the current city graph as target connections.
- [ ] 2.5b - Route the server, transmit the path section and position in the image, check for bypass, unavailable target, pause and recovery in the middle of the path.
- [ ] 8.14 Set up start, stop, turn and gait pace relative to server speed. Check both profiles on the same route from the game camera.
- [ ] 2.5c Extend the proven approach to the field and the forest, check the passages of the dungeon, return from the hike and match the terrain with visible geometry.
- [x] 2.5d To pave the way for hero and self-seekers to reach their ultimate goal: Compare the transitions of coal-earth-port camp and blacksmith-field training before and after in length, time and stops; check the justified bypass, crossing, threat detection and recovery in the middle of the journey.
  - Carbon Camp → port: 85,91 → 57,38 path units, 90 → 50 ticks, 5 → 0 intermediate stops.
  - Training field: 40,41 → 29,71 path units, 44 → 34 tick, 2 → 0 intermediate stops.
- [x] 2.5e Connect Jev to a meaningful choice between proven routes. Measure the number of requests, tokens and value per active hour in identical runs. Check local choice of obvious route and continuation if Jev fails.
  - Eight itinerary samples per virtual active hour on seed 42. Local run made 0 queries. Run with Jev made 4 requests, used 3 341 input and 144 output tokens and cost $0,000140322. In the remaining four samples, the path was chosen locally. Jev four times chose a more sheltered road.
- [ ] 8.15 Show continuous passage in the browser and check that the hero really turns off the road, bypasses the obstacle and stops without noticeable slipping.

## 1. Domain stand and AI verification – up to 3D
- [ ] 1.0 To implement the common contract mvp-rules.md and simulation-runtime before experiments: temporary rules of combat, prana, classes and NPC, normalized Jev / DeepSeek schemes. Initial solutions are already fixed; in the 5 stage they are tested and configured.
- [x] 1.1: Record the action catalog, the observation format and the results; link the fields to agent-decisions and character-memory.
- [x] 1.2 Create a Python simulation of multiple characters without external services and graphics.
- [x] 1.3: Implement states of character, short-term experiences, goals, and facts visible to the character.
- [x] 1.4 Prepare 12 control situations by mvp-rules.md: chest, fear, greed, familiar defeat, monster, bargaining, help, lightning, new class, loop.
- [x] 1.5 Connect the main Jev Choice and DeepSeek Flash reserve; check the general contract, bounce routing, deadline, budgets, real access and tariffs.
- [ ] 1.6 Measure basic behavior, delays, cost, language impact, and order of options.
- [x] 1.7: Implement continuation and interruption of plans, then personal habits and their disability.
- [ ] 1.8 Compare three modes on the same source scenarios; determine the applicability of target reduction requests in 3 times.
- [ ] 1.9: Record the initial parameters of memory, habits, mood/preference changes, and cycle protection based on the results.

Exit criterion: There is an observable character difference, correct memory use, and cost reporting; savings do not hide behavior degradation.

## 2. Early Web Slice and Contracts
- [x] 2.1 Lock versions of Godot/Python/FastAPI/PostgreSQL; framework and storage are already selected in design.md.
- [x] 2.2 Identify the schemas of the world, events, revisions, decision_id and intervention_id.
- [ ] 2.3 Check Meshy (body without clothes and weapons) → Blender → Mixamo → Blender if necessary → Godot web, separately adding clothes and items.
- [x] 2.4: Implement a simple route and combat with the visualization of authoritative server events.
- [ ] 2.5 Check for matching server patency with visible geometry on the open surface and in the passageways between rooms.
- [ ] 2.6 Check browsers, sound, loss of communication, tab hiding and recovery; approve measurable performance budgets.
- [x] 2.7 Prepare a mandatory Meshy base body task template without built-in clothing, shoes, weapons, and accessories; separate it from the clothed visual concepts.
- [ ] 2.8 Record supported male/female body, posture, scale, skeleton, fit-profile, sockets and compatibility metadata.
- [ ] 2.9 Fit Blender with separate clothing, roller-roller and shield cover; check the change of assets and all animations on both bodies before scaling the content.
- [ ] 2.10 Separate reference bodies in Blender, describe joints and assemble two cross-compatible versions of each of the six types per profile in Godot. Check joints and equipment in motion before production of the series.

Exit criterion: a working web screen shows server action, not just local animation; the suitability of an access pipeline is confirmed.

## 3. World, sessions, and saves
- [x] 3.1 Implement a guest world owner, access verification, one simulation on the world and the behavior of the second tab.
- [x] 3.2: Implement heartbeat, grace period, pause, and resumption without offline progress.
- [x] 3.3 Save characters, plans, memory, habits, RNG, cursor and circuit revision.
- [x] 3.4 To implement idempotent application of rewards and atomic write-off of prana.
- [x] 3.5: Implement process interruption recovery and discard outdated AI responses.
- [ ] 3.6 Complete migration checks on the next version of the format and directory incompatibility. Rental aggregation, cancellation of outdated solutions, backup and client version verification implemented.
- [x] 3.7 Save the activity mark and apply a real-time confidence drop with post restart check.

Exit criteria: restart, repeat request and two tabs do not duplicate the progress or costs of the simulation.

## 4. Full cycle in the city and training area
- [x] 4.1 Gather the city with 3–4 houses, tavern, town hall and temple.
- [x] 4.2 Create a 3–4 meaningful NPC with personality, routines and DecisionProvider-choices for new events.
- [x] 4.3 Implement field/forest, low-level opponents, available targets and multiple assignments.
- [x] 4.4 Approve and implement combat, escape, experience, gold, backpack and table of production.
- [x] 4.5 Implement self-selling, buying, equipping, resting and free recovery after defeat.
- [x] 4.6 Check the path from the first errand to the next hike without player commands.
- [x] 4.7 Implement gaming slots, basic clothing protection, full backpack, errand states and NPC/monster life cycle. Display of changing gear is checked in 8.7.

Exit Criterion: A closed offline cycle is available in the browser; there is no dead end in the absence of money.

## 5. Prana and Self-Specialization
- [x] 5.1 Check the starting parameters of prana from mvp-rules.md and implement two buttons with a pending reaction and a failure without writing off.
- [x] 5.2 Implement applicable positive/negative effects, cooldown and impossibility of direct killing sign.
- [x] 5.3: Implement post-intervention revision, coherent interpretation and action, memory renewal, and relationship to God.
- [ ] 5.4 Test for a noticeable association of help/punishment with behavior and explainable exceptions of different natures.
- [x] 5.5 Check and configure three specializations and samples from mvp-rules.md, implement the choice without endless delays.
- [ ] 5.6 Check that the launcher weapon does not predetermine the class, and each specialization is different ability.
- [ ] 5.7 Allow signs for any hero activity, implement revision from the current position in the path and local reaction when AI is not available.
- [ ] 5.8 Test eight positive and seven negative effects, verify the applicability of the effect, passing a general break and writing off prana as a hero.
- [ ] 5.9 Accrue Prana and Health in Prayer in the Temple, Check for no Prana accruals in other classes and on pause, Add the choice of prayer, the ability to skip and the response to both signs after skipping.
- [ ] 5.10 Add food and healing spells as complementary ways to restore health, align their parameters with treatment with prayer, potions and rest in the tavern.
- [x] 5.11 Link Prana from Prayer and the Power of both Signs to Trust. Test recovery from scratch through observation of success.

The exit criterion: the player is influenced by signs and brief intrusions, and the consequences are visible in the world, in the diary and in the decisions that follow.

### Evolution in a hero

- [x] 5.12 Connect tab ownership, mode switching, tick flow and completion of settling when prana is exhausted, prayer and tab loss.
- [x] 5.13 Connect four consumable pulses to routes, stash search and routine recovery, and save verified stashes and results in a diary.
- [x] 5.14 Add HUD with four buttons, an eye-level camera and sleep effect.
- [ ] 5.15 Check run on stand with two tabs, stash search, wake up and forced exit.

## 6. Underground
- [x] 6.1 Implement a separate procedural dungeon and fog war map. Add a short approach to the boss through the guard, bypass through office spaces and loops for return.
- [x] 6.2 Realize the knowledge of the hero, opening rooms and map without leaking hidden information in AI.
- [x] 6.3 Implement exploration, chests, autonomous combat, loot collection and retreat.
- [x] 6.4 Add personality and DecisionProvider boss tactics within the available abilities.
- [x] 6.5 Implement the call life cycle, reset after exit, and distinction of the usual/first reward.
- [ ] 6.6 Check victory, escape, defeat, pause in the room and reentry.

Exit Criterion: The dungeon ends with a victory or a correct return and does not require manual control.

## 7. DeepSeek and Humor Editorial
- [x] 7.1 Prepare short rules of tone, speech cards and a library of your own comedy situations.
- [x] 7.2 Check for paid narrative query, actual flow rate and response processing. One personalized replica is received at booth v53, the flow is recorded in PostgreSQL.
- [x] 7.3 Implement an asynchronous diary of important events, reactions to signs and results of hikes with spare templates.
- [x] 7.4 Add short NPC lines in scenes and reactions of the hero, mercenaries and NPCs in the diary on top of confirmed events.
- [x] 7.5 Transmit the speaker's profile, up to three related episodes and up to four recent lines. Reject verbatim repetition.
- [ ] 7.5a Check to see if the voices in the live replica series are recognizable, and the references are based on the character's experience.
- [ ] 7.6 Check JSON, length, participants, numbers and the impossibility of changing the world with text; process empty/late answers.
- [ ] 7.7 Measure the cost with and without caching, adjust the generation limit and template mode.
- [ ] 7.8 To conduct an editorial check of Russian humor, diversity and lack of serious heroic clichés.
- [ ] 7.9 Separate decision/narrative budgets and both accounts; decision priority, global limits and value reservations.
- [x] 7.10 Check the tape and diary from episodes on one errand, one fight and a visit to the blacksmith. The summary should be clear what the hero is doing, why he went to another location and how the case ended.
  - Chrome has checked "Coal Bags" through two pages of history, a three-round fight and a visit to a blacksmith with repairs and sales. The disclosure of the errand survived when the previous page loaded. Miron's self-made victory is visible in the “World” section.
- [x] 7.11 Edit the lines of these scenes, check the connection between the issuance and delivery of "Coal Bags," repeat one memory at Semyong, spoons outside the appropriate scene, and replace the Chinese replica in the new response and the old save.

Outcome Criterion: The lyrics are recognizably character-driven, match the facts and do not delay the game.

## 8. Interface, sound and performance
- [ ] 8.1 Gather the scene across the entire game area, transfer the hero state, target, minimap and HUD intervention, make the hero information, errands, detailed map and settings disclosed.
- [ ] 8.2 Implement a tracking camera, view the location and hide interfering walls/roofs.
- [ ] 8.3 Prepare Suno music loops and individual sound effects, volume control.
- [x] 8.4 Catalogue the origin and use of models, animations, music and effects.
- [ ] 8.5 Optimize the mixes, textures, lighting, download and number of active animations for the budgets of the 2 stage.
- [ ] 8.6 Prepare a catalog of parody equipment, planting options and a matrix of supported combinations of bodies, clothing, hair, hats and objects.
- [ ] 8.7 Check the absence of noticeable intersections and breaks in postures and transitions, the correctness of body masks when removing clothes and visual change of equipment by server events.

- [ ] 8.8 Coordinate the already created draft references of both basic bodies: neutral posture, angles, proportions and production sheets; PNG is not considered a proven geometry. Perform before serial modeling of the stage 2.9.
- [ ] 8.9 Check HUD readability, Cyrillic, keyboard, touch, 2D mode and narrow screen. Approve palette on real frames. In the prototype, headers use PT Serif Bold with a SIL OFL license.
- [ ] 8.10 Bring the city, field/forest, dungeon, NPC and monsters to a single cartoon style; check the readable silhouettes and free passages.
- [ ] 8.11 Prepare combat animations and effects of roller, cover, damage, treatment and lightning, check the absence of overlapping action.
- [ ] 8.12 Compare real web-frames of the city and dungeons with local references, check both bodies, current equipment / portrait, map and change of combat status of HUD.
- [ ] 8.13 Check the connection and download status of guest onboarding, including an unavailable editor scene.
- [ ] 8.14 Add a short ribbon of entire records and a diary with filters, pagination, preservation of reading position and transition to new events.
- [ ] 8.15 Show the target of the battle in the scene and the destination next to the map. Check the change of destination after the sign, overlay replicas, transition between maps and save available information in 2D mode.
- [ ] 8.16 Check the border states and first look at the [HUD](visual-guide.md#hud-acceptance) matrix.
- [ ] 8.17 Bring the catalog to 120 parts options, check pairwise compatibility joints, extreme assemblies, helmet and hair, landing of starting clothes and silhouettes from the game camera.
- [ ] 8.18 Assign and save six identifiers of appearance: compare scene, portrait and model of equipment, check old preservation, change of class and equipment, measure the load of the web-build.

Output criterion: the agreed browser matrix is measured; visual-direction and character-equipment are tested in real scenes, the interface allows you to understand actions without reading technical logs.

## 9. End-to-end reception and preparation of the next iteration
- [ ] 9.0 Check HR-A01–HR-A13 scripts from audit-resolution.md: event order, habits, slots, pending signs, respawn, orders, tabs, metrics, specialization, migrations, limits and launch.
- [ ] 9.1 - Go through all the feature specifications and save the results report.
- [x] 9.2 Check for unavailability of providers, budget exhaustion, repeated messages and incorrect answers.
- [ ] 9.3: To conduct a series of worlds with different characters; to evaluate loops, class diversity, memory, and character responses.
- [ ] 9.4 Conduct blind behavior review and editorial evaluation of humor.
- [ ] 9.5 Prepare the cost of an active hour by roles and both providers and infrastructure with actual tariffs.
- [ ] 9.6 Verify implemented solutions and parameters with design/specs, fix the remaining limitations.
- [ ] 9.7 Perform strict OpenSpec validation and archive change only after implementation and acceptance.

Exit criteria: reproducible demo MVP and honest reporting on behavior, performance and cost; public launch timing is set separately.

## Development of a local campaign

- [x] Add a stone gatehouse, a separate scene, foray generation and opening passages.
- [x] Place mobs before the fight, fix their positions and show the approach to each chest in the cleaned room.
- [x] Add a two-storey tavern, paid rest, errands and scuffles.
- [x] Add a catalog of 1000 procedural items, priority sales and replacement at a valuable find.
- [x] Add contextual signs and visuals, satirical titles and magazine.
- [x] Add class-based satellite appearance, separate group movement, pet animations and paid training.
- [x] Consistent with the browser contract and build Godot.
- [x] Show local event time in the tape and diary with the tag saved after the restart.
- [x] Add a retained choice of local destination for a sortie, leads, log, surrender from the questor and route opening.
- [x] Build a ferry and quarry and add the first local instructions.
- [x] Add a city hospital, resuscitate the resurrection, and give the doctor a paid bandage.
- [x] Link trust to signs, to watching adventures and their outcomes, to taking trust into account when visiting a temple.
- [x] Revise the names of places and take signatures on signs, maps and diaries from the server directory.
- [x] Add facade plates with the size of the inscription on the width of the sign.
- [x] Add repeatable town hall errands and reassessment of the usual path on the surface.
- [x] Hand over the guild’s reports in one visit, including a full backpack.
- [x] Consider the status of the hero, the urgency of the help and the frequency of the signs in calculating trust, check for scattering and repeating the outcome after download.
- [ ] Check on long runs, how often the heroes with different trust go to the temple and for how many sorties the attitude changes noticeably.
- [ ] Add the lakeside and mountain pass with buildings, NPCs, opponents and chains of errands.
- [x] Add the memory of meetings and joint fights, sustainable priorities, relationships, author’s reactions and background generation of individual replicas.
- [ ] Check rehiring and character recognition in long runs, compare different outcomes of a common fight and launches with DeepSeek turned off.
- [ ] To work out and test the distinguishable solutions of the hero, all five mercenaries, each named NPC and the behavior of opponents according to the [offer for the entire composition of the](design.md#proposal-for-the-development-of-the-character-of-the-whole-composition).
- [ ] Check out three different types of assignments on an existing map. Comparison of checkout through board, meeting and find. Verify the preservation of conditions and progress, the absence of duplicates and the availability of mandatory cases [commissioner](design.md#proposal-for-diversity-of-mandates).
- [ ] Build a hair salon, add an NPC and a cosmetic catalog, implement standalone visits, look preservation and real-time 24 hour limit.
- [ ] Check the study on fixed seed without external models and compare the behavior and costs with the providers included, check the load of the local order, open route, new look and timer of the visit.

## Arena and Conscious Prayer

- [ ] Test the personal motives of prayer with full and empty supplies, measure the frequency of voluntary prayer and the time of recovery of prana from the arena.
- [ ] Prepare one arena scene and three styles of local rivals, check the clearance, the button next to the signs, confirmation, rejection in the absence of an opponent and a one-time write-off.
- [ ] To win, lose, draw and technical cancellation, to check the recovery in the middle of the match, the release of the opponent, the only award and return to the assignment.
- [ ] Check the link between the call, the outcome and the next meeting in the diary, compare the interest in a re-fight and the reward for an active hour with the usual errands.

## Personal Affairs and cards of adventurers

- [ ] Prepare a pilot of the "Blowdown Lighthouse" from four stages in accessible areas of the world, describe the personal goals of Lada and Klim, the different ways to use the common find and the visible consequences of the endgame.
- [ ] Check to preserve personal goals and history between single-person sortie, hiring and restarting the world, and see how preparation helps the next step.
- [ ] Make Lada and Klim cards with portrait, level, health, current business and history, check the transitions from the list, map, diary and arena episode, check the status of the hiring, wounding and first acquaintance.
- [ ] In the playtest, check if the player can explain what both adventurers want, why they act differently after one find and what has changed since the denouement.

## Recognisable equipment and humor

- [ ] Prepare eight pieces of art from four existing slots, for two things, check for a separate reason to pick them up, save the identifiers and parameters of the available equipment.
- [ ] Collect control models and compare individual materials with those that are reused, check the silhouettes, landing, screenshots on the game camera and in the card, the size of the web-build and the frame time in the same scene.
- [ ] Collect signatures and compare current and new DeepSeek prompts on the same scenes. Check speaker recognition, facts, stage, Russian, repetition of motive, delay and expense. [Prompt drafts](design.md#deepseek-prompts-for-equipment-and-live-replicas)

## Recognizable adversaries

- [ ] Gather a bone guard and facial expression pilot for one short trip to the Archives, check the sekach boar separately on the surface.
- [ ] For three opponents, prepare a characteristic stand, one noticeable action and response to the outcome, reuse compatible joints, loops, mounts and materials, check the silhouette and contact on the game camera and card.
- [ ] Check the exit from the guard zone, the hidden facial expressions, the preparation of the jerk and the boar miss, check the animation with the server outcome and check the download during preparation.
- [ ] Show the fight without sound and temporarily without names, check if the player recognizes the view and sees the threat, check the time frame and size of the web-assembly, from the read episode to select one short author's reference for the diary.
