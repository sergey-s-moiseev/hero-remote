# Web architecture

## Purpose
A browser-based Godot client and authoritative Python backend with server-based AI integrations and limited Asset production.

## ADDED Requirements

### Requirement: Authoritative server
Python backend SHALL have the state of the world, rules, simulation, sessions, memory and AI calls. Godot is responsible for the presentation, animations, camera and allowed actions of the player.

#### Scenario: Substituting for a customer
- **WHEN** the client sends an arbitrary gold balance or hero position.
- **THEN** the server does not accept them as authoritative changes.

#### Scenario: The state of equipment and hike
- **WHEN** the server publishes a campaign snapshot
- **THEN** the client receives assignments, group composition, visible chests and opponents, hero identifiers, equipment, quality, strength and bonuses. The scene and model in the equipment tab use the same 3D look and kit. The frame and title of the card display a painted portrait. Loot, repair, recruitment and trading decisions remain on the server.

#### Scenario: Restore an adventurer's position after missed snapshots
- **WHEN** the client missed snapshots and the server reports a stationary adventurer with no remaining travel segments to play
- **THEN** the model resumes at the server position and the travel clock resumes from the server tick

### Requirement: Server Secrets
The AI provider keys SHALL remain on the server; the browser receives state snapshots and events through a versioned contract, recovering from a connection break.

#### Scenario: Temporary loss of communication
- **WHEN** the request for updates ends in an error
- **THEN** the client shows "No connection" in the status indicator and writes details to the browser console. After a successful update, the indicator again shows the state of the world.

#### Scenario: Reconnect
- **WHEN** client missed out on
- **THEN** receives a current snapshot and cursor without reapplying rewards

### Requirement: Target platform
MVP SHALL run in a desktop web browser, use a suitable web renderer Godot and limited scenes, textures and lighting. Supported browsers and measurable download and frame budgets are approved after an early technical review.

#### Scenario: The first vertical slice
- **WHEN** hero uploaded to the test scene of the browser
- **THEN** checked download, animations, sound after user action, tab folding and resuming

### Requirement: Hero's Starting Editor
The browser SHALL open the editor to a visitor without a saved world. In the editor, you can specify the name, you can select the physique and its details, the shape of the head, the face, the hairstyle, the skin tone and the hair color. Name and appearance are randomized separately. A round drawn portrait and cards show the chosen combination of face and hairstyle.

#### Scenario: The first build of the hero
- **WHEN** guest chooses face and hairstyle and clicks "Enter the city"
- **THEN** the editor shows the selected combination before sending the request. The server creates a world with this appearance, and the browser opens the game scene.

#### Scenario: Return to the existing world
- **WHEN** the guest already has a saved world
- **THEN** the browser immediately opens the world.

### Requirement: Complete selection of appearance
The initial selection of the new hero SHALL use the face of the `0` and the `2` hairstyle of the corresponding profile.The complete editor's catalog offers ten faces and ten hairstyles, including the hairless option, as well as four skin tones and four hair colors. [Catalog of parts](../character-equipment/spec.md)

#### Scenario: The initial profile look
- **WHEN** the guest opens the editor for the first time for the selected profile
- **THEN** this is a `0` reference face pair and a `2` hairstyle in this profile.

### Requirement: Live preview when creating
The editor SHALL show the character in the starting clothes and calm animation, taking into account the system setting of reduced motion. Both profiles use the common [visual direction](../visual-direction/spec.md). In close terms, the face and hairstyle of the live model correspond to the painted portrait of the chosen look. The model is rotated by drag and drop or arrows.

#### Scenario: Examination of appearance
- **WHEN** player opens a section of face or hair
- **THEN** the camera brings the model closer. The return to the body shows the hero in full growth.

#### Scenario: 3D preview not available
- **WHEN** browser cannot load the editor's scene
- **THEN** the editor reports this and retains the ability to choose the appearance and enter the city.

### Requirement: Portraits for palette of appearance
The full editor's catalog SHALL have a hand-drawn portrait for every available combination of profile, face, hairstyle, skin tone and hair color. The hairless version uses one portrait for all hair colors with the same other choice. The illustrations retain the selected features and visual style of the project. The face section shows options with the current hairstyle, the hair section shows options with the current face. The round portrait uses the same option.

#### Scenario: Change of color or profile
- **WHEN** the player changes skin tone, hair color or profile of the model
- **THEN** the hairless version, the hairless model, the painted portraits, the hair color changes the illustration.

### Requirement: Covering the portrait matrix
In a full matrix, the system SHALL allow 1480 to have different portrait combinations per profile. For each face, there are 144 hair combinations and four hairless ones. Ten faces on two profiles give 2960 pairings.

#### Scenario: One appearance on three surfaces
- **WHEN** the player changes his face, hairstyle or palette, then opens the created hero.
- **THEN** preview, Editor’s Portrait and in-game Portrait use the same profile, detail and palette identifiers

### Requirement: Assets and sound
Production SHALL use Godot, Meshy, Blender and Mixamo with scale, materials, skeleton and animations. Suno is used for pre-prepared music; sound effects are added separately. Origin and conditions of use of assets are recorded.

#### Scenario: Character Import
- **WHEN** basic body without equipment passes through Meshy, training in Blender and animation Mixamo
- **THEN** it is checked in the browser along with individual equipment according to character-equipment prior to mass production; non-humanoid animations have a separate plan.

### Requirement: Migration and catalog version
The save SHALL contain schema_version, rules_version, catalog_version and fit-profile. Before the migration, a backup is saved; only explicit migration is applied. If the item_id is unknown, the record is quarantined, not sold or lost. For the visually unavailable outfit, a compatible base view is used without changing statistics. An unsupported scheme or incompatible client is blocked ready without changing the original save.

#### Scenario: Remote Asset
- **WHEN** an older save refers to unavailable clothing
- **THEN** data is not deleted, a verified basic view or an understandable download error is displayed

#### Scenario: Preservation version before quality is introduced
- **WHEN** a compatible save contains an item without a quality field
- **THEN** the server restores the basic quality from the catalog, and if the old thing is kept at zero strength, the slot is released.

#### Scenario: A preserved sign of the old format
- **WHEN** a compatible save stores the battle mark only as the number of charges
- **THEN** the server restores the effect and the residue of the hits, and the new signs store the applied force at the time of adoption.

### Requirement: Consistent version of the browser and scene
The HTML client SHALL receive the contract number from `/api/version` and the build address from `/api/view`. Godot resources are placed under the `/scene/vN/` versioning path. After reporting an incompatible version of heartbeat, the client checks the version and reloads the page.

#### Scenario: Update to the Open Tab
- **WHEN** the server has started to give a new contract
- **THEN** tab loads a new build and continues the saved campaign

### Requirement: Caching statics
Versioned scene assembly `/scene/vN/` SHALL be given with public cache on 3600 seconds, static art, music, sound effects and fonts on 300 seconds. API and HTML responses are not cached. The compressed version of the scene packet is selected by the numerical q-value header Accept-Encoding.

#### Scenario: A second visit
- **WHEN** the browser requests the same version scene and statics again.
- **THEN** resources are taken from the cache, and API responses remain uncached.

#### Scenario: Compression rejection
- **WHEN** the client transmits `gzip;q=0` or `gzip;q=0.0`
- **THEN** the server delivers an uncompressed scene packet

### Requirement: Update of the stand
The booth SHALL run FastAPI and export Godot from one Docker image. Once the new scene is assembled, the app is recreated with the current image. The release is verified through `/health`, `/api/version`, `/api/view` and the load of the announced scene package. The saves and overall balance remain in PostgreSQL.

#### Scenario: Update via HTTPS
- **WHEN** the application is recreated in the existing Compose project with Caddy proxy
- **THEN** the old HTTPS address serves the new contract and its scene. The browser continues to present cookies of the same world, and the database is stored

### Requirement: Administrator Panel
The panel SHALL require the administrator's credentials. It shows saved worlds, balance parameters, and aggregated AI spending. The new balance parameters are effective from the following suitable action. Starting gold is used when creating a hero.

#### Scenario: Changing the break between treatments
- **WHEN** administrator changes balance during break after treatment
- **THEN** the time of the break already started is saved, the next one uses a new parameter.

### Requirement: Time in the Event API
The status shot and the diary page SHALL transmit the same event moment in the `occurred_at_ms` field in milliseconds from the beginning of the Unix era. For events from compatible old saves, the field may be empty. The client displays the time according to the rules of the [diary](../narrative-humor/spec.md).

#### Scenario: Convergence of the diary with the tape
- **WHEN** the event is available in both API responses
- **THEN** both responses return the same time of the event.

### Requirement: Publication of replicas
The status shot and diary page SHALL publish game fact and a displayable cue with the speaker's name. Internal context fields, including personal memories, relationship evaluations and data for the prompt, remain on the server.

#### Scenario: Hero comments on decision
- **WHEN** server publishes an event with a hero reaction
- **THEN** the client receives the fact and text of the reaction under the name of the hero without the internal context of the generation.

### Requirement: Current dialogue panel
The client SHALL show the current line next to the lower event feed. On wide screens, place it to the right at the same height. On narrow screens, the panels may stack. Show the speaker’s portrait, name, and text, using a fallback when a painted portrait is unavailable. Also show the level and class icon for heroes and adventurers. Scroll long lines within the panel.

#### Scenario: The Appearance of the Speaker
- **WHEN** in the panel appears a replica of the NPC or adventurer
- **THEN** the portrait uses the same facial features, hairstyle, and skin and hair colors as the speaker's model, and if the portrait of this combination is not available, the panel shows the name and text.

#### Scenario: A Conversation in the Guild Hall
- **WHEN** the hero is next to two conversing adventurers or an adventurer and a guild worker.
- **THEN** the panel can show the closest line. The conversation with the hero takes priority. The neighbor conversation doesn't delay the hero's actions.

### Requirement: Music of the Zone
The client SHALL switch the cyclic music between the city, the neighborhood, the night surface and the dungeon. When changing the zone or the time of day, the tracks blend smoothly. The entrance at the gatehouse includes an underground track after the stage change. The sound is turned off and the hidden tab pauses the music.

#### Scenario: Descent and Return
- **WHEN** the hero enters the dungeon and later returns to the surface.
- **THEN** the client smoothly changes the surface music on Behind the Sealed Door and returns the outdoor track when exiting.

#### Scenario: Twilight and Dawn
- **WHEN** on the surface comes twilight or the hero comes out of the dungeon at night
- **THEN** the client includes The Watchman's Lullaby from `/music/night.mp3`. At dawn, the daytime music of the current zone returns.
