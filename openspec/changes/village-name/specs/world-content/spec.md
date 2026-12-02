# World content — settlement name

## ADDED Requirements

### Requirement: Settlement name and type

The starting settlement SHALL be Orakulovo, a village. Store its name, type, Russian case forms, and demonym in `hero_remote/settlement.py`. Use the stored forms directly.

#### Scenario: Stored name forms

- **WHEN** a developer opens `hero_remote/settlement.py`
- **THEN** the module, which has no game imports, defines the village name, genitive, dative, accusative, instrumental, and prepositional forms, and the demonym `оракуловцы`. The prepositional form includes `об`.

#### Scenario: References to a town

- **WHEN** player-facing text refers to a town or city
- **THEN** the starting settlement remains a village. Established institution names such as Town Hall, Town Hall Board, and City Hospital are valid.

### Requirement: Settlement name in player-facing text

The creator button, return entry, fork beyond the settlement, and quest text SHALL use Orakulovo in the correct form for the active locale. Code identifiers, music files, and asset paths SHALL retain their existing names.

#### Scenario: Character creation

- **WHEN** a player opens the creator
- **THEN** the entry button reads “Enter Orakulovo” in English or “Войти в Оракулово” in Russian

#### Scenario: Return from an expedition

- **WHEN** the hero returns to the village
- **THEN** the journal shows “Герой вернулся в Оракулово.” in Russian, built from the stored name form

#### Scenario: Map and quests

- **WHEN** a player opens the map or quest log in Russian
- **THEN** the fork is called “Развилка за Оракуловом”, and quest passages use the correct forms such as “у Оракулова”, “от Оракулова”, “в Оракулове”, and “на Оракулово”

#### Scenario: Institution names

- **WHEN** a player reads location labels and quest sources in Russian
- **THEN** the established names “Ратуша”, “Доска ратуши”, and “Городской госпиталь” are displayed

### Requirement: Settlement name in narration

The narrator SHALL receive only the name and type as scene facts. It SHALL NOT invent the origin of the name or the history of anyone it refers to.

#### Scenario: A line about the village

- **WHEN** a scene concerns returning to Orakulovo or visiting one of its institutions
- **THEN** the narrator may refer to the village by name

#### Scenario: Invented name origin

- **WHEN** a generated line explains the origin of the name or mentions an oracle
- **THEN** the server substitutes an authored line
