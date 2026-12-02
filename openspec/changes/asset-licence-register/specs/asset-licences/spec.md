# Licenses for Assets

## ADDED Requirements

### Requirement: Register of Licenses
At the root of the repository SHALL be `LICENCES.md`: on the line for each family of assets with paths, source, conditions, commercial use status (`yes`, `no`, `verify`), attribution and action before sales.

#### Scenario: A New Source of Assets
- **WHEN** add files to a new family of assets or new source assets
- **THEN** the same task adds a string to `LICENCES.md`, and in the change it is specified in Impact.

#### Scenario: Famous families
- **WHEN** the artist opens the `LICENCES.md`
- **THEN** it has lines for font, music, voice acting, portraits, models from Meshy, Mixamo animations, own models, sound effects, future icons, references and engine.

### Requirement: Lines without closed conditions
Each line of the registry with `verify` status SHALL contain a link to the terms and what to check. Each line with `no` status must contain an action before sales.

#### Scenario: Voiceover with limited use
- **WHEN** the performer reads the voice line Silero `v5_6_ru`
- **THEN** `verify` status and indicated what to check: CC BY-NC 4.0 does not cover sales - you need a commercial license from Silero or disable server voiceover in the sold build

#### Scenario: Mixamo clips
- **WHEN** the artist reads the Mixamo animation line
- **THEN** it refers to the clip manifest and requires you to download every used clip from mixamo.com under Sergey’s account before sales; the original FBX is not added to the repository

### Requirement: The Gateway to Sales
`README.md` SHALL contain a section "Before sales" with a reference to the registry. Sales SHALL NOT begin while the registry remains the lines `verify` without a result and the string `no` without a completed action.

#### Scenario: Checking before launching sales
- **WHEN** sergey is preparing the first sale
- **THEN** the section leads it to the registry, and each line of `verify` and `no` is read again with a date.
