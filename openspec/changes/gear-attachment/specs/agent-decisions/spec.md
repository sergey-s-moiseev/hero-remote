# Independent choice of equipment

## ADDED Requirements

### Requirement: Choosing the Best Available Item
The character SHALL choose the best-rated item in the current environment among the acceptable items. The acceptable item fits the class and grip, has strength and ammunition when necessary. The equal rating has to take into account the quality, the balance of strength, attachment to the specimen and taste in this order.

#### Scenario: The usual thing with a lower rating
- **WHEN** the hero gets an acceptable thing with a higher rating
- **THEN** he wears it immediately, even when he is most attached to the former.

#### Scenario: The Night Rule
- **WHEN** night bonus makes the spare thing stronger than the worn
- **THEN** the hero changes clothes and indicates the current bonus as the reason

#### Scenario: Full equality
- **WHEN** the new item is equal to the wearable in all criteria
- **THEN** hero leaves behind an object
