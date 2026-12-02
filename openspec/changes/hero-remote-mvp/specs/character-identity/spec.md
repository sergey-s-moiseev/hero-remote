# Character and path

## Purpose
The personality of the hero, mercenaries and personalized NPCs, the changing experience and the independent choice of the hero’s specialization.

## ADDED Requirements

### Requirement: The Hero's Preserved Appearance
When creating a server, it SHALL store selected identifiers of six parts. [look-book](../character-equipment/spec.md) Skin tone, hair color and profile of the model, if the customer has handed them over. The server checks the form of the request and ranges of values. A query without appearance receives a deterministic set of parts. The static HUD thumbnail corresponds to the selected profile.

#### Scenario: Saving the selection from the editor
- **WHEN** the player changes parts and colors in the editor, creates a hero and rediscovers the world.
- **THEN** the null identifiers store the selected baseline options.

#### Scenario: Values out of range
- **WHEN** the client sends an ID outside the acceptable range
- **THEN** the server rejects the request and does not create a world.

#### Scenario: Return to the world after a change of weapons
- **WHEN** the hero changes gear, and the player closes and opens the game again.
- **THEN** the scene and the full-figure preview show the same look with the actual things. The class change also preserves the appearance.

#### Scenario: Discovery of the Old World
- **WHEN** preservation created before adding a part catalog
- **THEN** the same world gets the same six options when it's rediscovered.

### Requirement: Stable values of appearance
The extension of the catalog SHALL retain the value of previously issued identifiers. For the full matrix, the permissible values of the face and hairstyle are `0–9`, skin tone and hair color - `0–3`. The selected hair color is retained along with the rest of the appearance with the hairstyle `1` without hair.

#### Scenario: Opening up save from editor's pilot
- **WHEN** the retaining contains the face of `0`, `3` or `5` and the hairstyle of `0`, `1`, `2` or `8`
- **THEN** the same identifiers restore the corresponding features and hairstyle in the extended catalog.

### Requirement: Change of appearance in the hairdresser
The hero SHALL sometimes choose to visit the city's barbershop, and the choice takes into account his vanity, his condition, his current affairs and the availability of the barber, and you can change one or more details: the hairstyle, the beard of the male character, the drawing on the body and makeup; you can take the drawing, makeup and beard with the available catalogue; the female character is not available for beard services; changes only affect the appearance.

#### Scenario: A few services per visit
- **WHEN** the male hero completes the visit with a change of hair and beard
- **THEN** the character can also choose the drawing and makeup on this visit.

#### Scenario: A visit by the heroine
- **WHEN** the heroine chooses the services of a hairdresser
- **THEN** you can have hairstyle, body pattern and makeup, and the new look is the same in all the performances.

### Requirement: Preservation of appearance and interval between visits
A 24 real-time clock SHALL be running between successful visits, the server keeps the changed look and time of the visit together, the reprocessing leaves the result the same, the interrupted visit without changing the appearance does not start the countdown, the scene, portrait and equipment model get an updated look from one picture.

#### Scenario: Restriction after re-entry
- **WHEN** player rediscovers the world through 23 hours after changing appearance
- **THEN** the new look is shown and the next shift will be available after the 24 hours have elapsed since the last successful visit.

#### Scenario: Preserving until the appearance of the hairdresser
- **WHEN** the player opens the old world with a saved set of parts and no data about visits
- **THEN** he's still in his current form, and he can go to the barbershop for the first time.

### Requirement: Composition of the personality
A hero, every mercenary, and every name NPC SHALL have five basic traits: courage, self-interest, curiosity, vanity, and stubbornness. A stable profile also includes one strangeness, life priority, sociability, and caution. Current state includes fear, confidence, preferences, personal memory, and relationships. Trust in deity is kept separate from relationships with characters.

#### Scenario: One World Profiles
- **WHEN** the server creates a world with a given seed
- **THEN** it's a character that plays the character and the character's seed, and the character's identity, and the character's priority is seen, the character's lineup is assigned to the character, Varya values the mutual assistance, Miron, training, and their roles may overlap.

#### Scenario: The role of the character in the campaign
- **WHEN** hero picks up satellites
- **THEN** the knight takes the role of the tank, the healer the role of the healer, the magician and the loophole specialist the role of the fighter.

#### Scenario: Character Comparison
- **WHEN** two characters with different traits get the same situation.
- **THEN** the solutions use their own traits and experiences, and the differences are tested by a series of scenarios.

### Requirement: Experienced Guild Adventurers
The world SHALL include the level 20 healer Nevea, the level 40 wizard Velmir, and the level Zlata 60 knight. Nevea starts with rare fourth-ranking gear and the skill of 1/3. Welmir receives the epic fifth-ranked gear and 2/3 prowesss. Zlata receives the full gold kit "Outure in Shape" and the skill of 3/3. All three mastered three guildies and specialization lessons.

#### Scenario: Meeting at the board of the guild
- **WHEN** the hero visits the guild to reach a level suitable for hiring an experienced adventurer.
- **THEN** the experienced adventurer goes about his business and goes on his own trips on his own schedule, you can hire him when the hero is behind his starting level by a maximum of five levels.

#### Scenario: A Self-Order
- **WHEN** it’s time for an adventurer’s own adventure.
- **THEN** he chooses the available errand according to his profile and level. Neveya takes over the affairs of the hospital and the temple. Velmir works with the mentor, the coal-burner and the pier. Zlata helps the town hall and the watchmen. The adventurer himself goes to the errand, performs it and receives the award. In the world diary you see who took and who handed over the errand.

#### Scenario: Downloading the existing world
- **WHEN** the server opens up a save created before the advent of experienced adventurers
- **THEN** three of them appear with the levels and equipment specified, and the equipment, skills and progress of their subsequent forays are preserved.

### Requirement: Sustainability and Change
The system SHALL separate a stable profile from a state and experience. Fear, confidence, preferences, attitudes and beliefs can change over events. Five traits, priority, sociability, caution and oddity remain stable in defeat, class change and between hikes.

#### Scenario: Lightning
- **WHEN** the hero receives negative intervention.
- **THEN** recording the event and reaction; persistent traits remain constant in the MVP; changing moods, preferences, and attitudes

### Requirement: Class selection
The hero SHALL start without a class and distribute the scores of the characteristics. The initial propensity for one of the four characteristics depends on the random grain of the hero and participates in the allocation of points and the first choice of class along with character and experience. After admission, he chooses from the classes associated with his highest characteristic. Admission, deferrals and paid change of class are described in the [developmental rules](../../mvp-rules.md).

#### Scenario: Specialization
- **WHEN** admission is reached by level or number of hikes and available destinations are identified
- **THEN** decisionProvider chooses available specialization by nature and experience or limited in the number of delays continuation of samples

#### Scenario: No predetermined starting weapon
- **WHEN** the starting hero uses a roller-coat
- **THEN** the starting weapon doesn't block magic and cunning as specializations. Spells are taught in separate lessons.

### Requirement: Distinct Directions
Each specialization SHALL give at least one distinctive ability and the possibility of different behaviors, skills, preferences and self-esteem are stored separately.

#### Scenario: The Mastery of Class Reception
- **WHEN** the hero successfully applies the class technique or finds coins with the help of the "Cache"
- **THEN** the skill tab shows the rank, progress to the next rank and the effect of [ ](../../mvp-rules.md) developmental rules. The spell before class is marked as unlearned.

#### Scenario: Finding a loophole specialist
- **WHEN** loophole specialist wins a fight with a reward or opens a non-empty chest
- **THEN** the extra coins go into his wallet, and the record of the find appears in the diary of the battle or the chest, and the size of the reward depends on the rank of the cache.

#### Scenario: A magician
- **WHEN** heroes are successful with a rolling pin, but prefer magic
- **THEN** class selection takes into account both facts, not just the frequency of use of weapons.
