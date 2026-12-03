## ADDED Requirements

### Requirement: God and Hero Onboarding

The client SHALL present email verification, God naming, and hero creation in sequence for new players. The editor SHALL render a 3D location without the engine splash and use the game's Mixamo idle for the full-body preview. The close-up SHALL move the camera closer. The appearance sections SHALL keep the preview and form fields in place when switching tabs at the same viewport size. The name and required backstory SHALL remain available in every appearance section. The editor SHALL open with a suggested backstory and offer 50 distinct drafts for each gender in each supported locale. The appearance dice SHALL generate both a new appearance and a different backstory. A separate control SHALL change the backstory alone. The player can replace or edit the draft. The server SHALL reject a missing or blank backstory when creating a hero. Validation SHALL preserve entered work. Controls and help SHALL use the player's selected English or Russian locale.

#### Scenario: Reroll an appearance

- **WHEN** the player uses the appearance dice
- **THEN** the preview and backstory change while the name stays in place

### Requirement: Game and Client Build Version

The web player SHALL show the game release version and the current client build number on the entry, creation, and desktop play screens. Both values SHALL come from the server version endpoint.

#### Scenario: Identify the build on desktop
- **WHEN** a player opens the world in a desktop browser
- **THEN** the release version and client build match the values returned by the server.

### Requirement: Equipment Fitting Preview Readiness

The fitting room SHALL clear its loading message and enable editing when the preview has rendered the configured character and published its editing targets.

#### Scenario: Open the fitting room
- **WHEN** the fitting preview finishes rendering and reports its editing targets
- **THEN** the loading message clears and the reported targets can be edited.

### Requirement: Patron on Character Cards

The client SHALL show the public God name on cards for heroes and adventurers with a patron. The patron field SHALL be visually secondary with the class metadata, and player-provided names SHALL retain their spelling.

#### Scenario: Inspect an adventurer

- **WHEN** a player opens the card of an adventurer with a known patron
- **THEN** the card shows the patron name alongside other identity metadata in either supported locale
