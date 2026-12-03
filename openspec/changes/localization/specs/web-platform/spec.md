## ADDED Requirements

### Requirement: Player Language Preference

The browser client SHALL offer English and Russian on the character creation screen and in game settings. It SHALL prefer an explicit supported `lang` URL parameter, then a saved browser preference, then the browser language. A Russian browser language selects Russian and all other browser languages select English. Changing the language SHALL keep the current campaign and its identifiers.

#### Scenario: English-speaking visitor

- **WHEN** an English-speaking visitor opens the game with no saved language or explicit locale
- **THEN** the character creation screen SHALL use English and show the logo for The Wayward

#### Scenario: Language changes in an existing world

- **WHEN** a player selects Russian in the settings of an existing world
- **THEN** the client SHALL reopen the same world in Russian and remember the selection in that browser

### Requirement: Localized Game Presentation

The client SHALL display the game logo, titles, controls, accessibility labels, dates, numbers, and translatable game content in the selected language. Player-provided names SHALL retain their spelling. If an individual game string lacks a translation, the client SHALL display the source string. Dialogue shown in English SHALL use a browser voice for English speech when one is available.

#### Scenario: Authored content in English

- **WHEN** a player using English opens a supported quest or item
- **THEN** the client SHALL display its available English texts and keep all related actions functional

#### Scenario: Translation missing from existing history

- **WHEN** a historical journal entry has no translation in the current locale
- **THEN** the client SHALL display its original text and preserve its references
