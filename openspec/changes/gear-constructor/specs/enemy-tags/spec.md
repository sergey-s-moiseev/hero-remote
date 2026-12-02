# Opponent tags

## ADDED Requirements

### Requirement: Dictionary of tags
`hero_remote/enemy_tags.py` SHALL match each enemy type of tuple tags from the list `beast`, `vermin`, `undead`, `construct`, `mimic`, `bureaucrat`; the first tag is the main one. The dictionary should contain Russian tag names in nominative and genitive cases.

#### Scenario: All species covered
- **WHEN** the artist compares the dictionary with `ENEMIES` in `hero_remote/world.py`
- **THEN** each of the 19 species has at least one tag.

#### Scenario: The main tag for the trail
- **WHEN** hero defeats the bone guard
- **THEN** `undead` main tag selects a "scratch from the bone" trace

### Requirement: Single tag reader
Rules of things, cards and footprints SHALL read tags only from the dictionary. The `vs_tag` rule should add a bonus when an opponent has at least one tag from the rule list.

#### Scenario: Two tags at the enemy
- **WHEN** the enemy has the tags `construct` and `bureaucrat`, and the thing hits `bureaucrat`.
- **THEN** bonus is applied once

#### Scenario: Tag doesn't go in
- **WHEN** the enemy only has `beast`, and the thing hits `undead`.
- **THEN** no bonus
