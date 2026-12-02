## ADDED Requirements

### Requirement: God and Hero Onboarding

The client SHALL present email verification, God naming, and hero creation in sequence for new players. The editor SHALL provide a scene-based appearance preview, ready-made appearances, expanded customization, and an optional backstory that can be written, generated, edited, or skipped. Validation and recoverable generation failures SHALL preserve entered work. Controls and help SHALL use the player's selected English or Russian locale.

#### Scenario: Backstory generation is unavailable

- **WHEN** generation fails after a player customizes the hero
- **THEN** the player can retry, write a backstory, or continue without one while preserving appearance and name

### Requirement: Patron on Character Cards

The client SHALL show the public God name on cards for heroes and adventurers with a patron. The patron field SHALL be visually secondary with the class metadata, and player-provided names SHALL retain their spelling.

#### Scenario: Inspect an adventurer

- **WHEN** a player opens the card of an adventurer with a known patron
- **THEN** the card shows the patron name alongside other identity metadata in either supported locale
