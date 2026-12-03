## ADDED Requirements

### Requirement: Spellbook catalogue

The Skills panel SHALL open a separate Spellbook dialog from the caster's original ability card. The mage and healer catalogues SHALL each contain fifty spells spanning levels 1–60. The healer's Emergency Bandage SHALL appear once in the Spells section.

#### Scenario: Browse the spell catalogue

- **WHEN** the player opens the book from the learned spell count in the ability card footer
- **THEN** the paged spread aligns square icons and reserves two lines per name. Learned icons appear in full colour and unlearned icons are muted. The first visit prepares thumbnails for reuse across pages and later visits.
- **AND** hovering, focusing or tapping an icon shows the effect, level, base power, mana cost and recovery. Unlearned spells also show the lesson price. Closing the book returns to the hero sheet.

### Requirement: Paid guild lessons

Heroes and adventurers SHALL choose eligible spells autonomously using their combat recollections, tactical preferences, party experience, and available gold. The guild instructor SHALL teach lessons to characters who meet the class and level requirements. Characters SHALL pay when the lesson is taught and reserve gold for rest and supplies. Learned spells and the training interval SHALL survive reloads.

#### Scenario: A novice tries to learn an advanced spell

- **WHEN** a level 3 hero evaluates the school's catalogue
- **THEN** level 60 spells are excluded before the hero compares eligible lessons

### Requirement: Tactical casting

Combat SHALL consider spells known by the caster and their recovery time. Mage spells SHALL emphasize attacks, including attacks that bypass a guarded stance or interrupt elite recovery. Healer spells SHALL emphasize healing and protection and include offensive options. The hero SHALL still be able to use a weapon and defend in solo combat. The combat journal SHALL identify the cast spell.

#### Scenario: Casters fight with a frontline ally

- **WHEN** a mage or healer fights as part of a group with an active frontline ally
- **THEN** the caster takes a rear position and ordinary retaliation favors the frontline
- **AND** attacks that affect the whole group can still reach a caster

### Requirement: Combat resources and learning

Mages and healers SHALL spend mana to cast spells. Knights and hunters SHALL spend might on their active class abilities, including knight spells. The trickster's passive ability SHALL cost zero might. The hero HUD SHALL display the applicable pool and the ability card SHALL display active ability costs.

#### Scenario: Start and resume a fight

- **WHEN** an encounter or arena duel begins
- **THEN** mana starts at 24 plus half the character level rounded down, or might starts at 16 plus one third of the level rounded down, according to class.
- **AND** each new round restores up to two mana or one might. Reloading preserves the current amount. Ordinary attacks and basic defence remain available with empty pools.

#### Scenario: A combatant chooses and pays for an ability

- **WHEN** a hero, companion or arena participant chooses a combat action
- **THEN** the policy uses current resources and costs, excludes unaffordable abilities and compares affordable spells. The action records its resource expenditure and evaluates spending alongside its outcome.
- **AND** remembered waste can raise the priority of a free alternative when resources run low against the same opponent type.

### Requirement: Full-screen game controls

The game scene SHALL use the full viewport during play. Settings SHALL provide the authenticated player's logout control. The screen for creating a hero SHALL continue to provide access to logout.

#### Scenario: Logout during play
- **WHEN** the authenticated player opens Settings in the full-screen game
- **THEN** Settings offers a logout control.

### Requirement: Shoulder clearance in idle poses

The starter and fitted vests SHALL follow the curve of the armholes. The Mixamo idle pose SHALL leave extra room between the arms and torso on slim builds of both character profiles.

#### Scenario: Inspect a slim hero in a vest
- **WHEN** a slim hero wears a starter or fitted vest in the idle pose
- **THEN** the vest follows the armholes and leaves space between the arms and torso.

### Requirement: Spell and encounter effects

The client SHALL use the recorded spell identity to select the caster's gesture, the element, and the target effect in encounter and arena rounds. Attack spells show a release and impact with movement that matches their element. Healing and wards appear around the recipient. Light Graphics retains the essential flight, impact, heal or ward and drops decorative trails and secondary bursts.

#### Scenario: Choose a spell against a guard
- **WHEN** a mage has eligible damage and frost-piercing spells and its opponent guards in the current round
- **THEN** combat rates both spells against the current guard and applies the damage, mana cost, cooldown and journal entry of the selected spell.

#### Scenario: Read elemental magic in a fight
- **WHEN** the caster uses fire, frost, lightning or water magic learned from the book
- **THEN** fire follows an ember arc, frost flies directly, lightning strikes as a forked bolt and water healing ripples around the recipient. The caster uses the corresponding gesture instead of the common magic pose.

#### Scenario: Cast in Light Graphics
- **WHEN** a companion heals or raises a ward with Light Graphics on
- **THEN** the essential effect appears at the recipient and the journal shows the learned spell by name.

#### Scenario: A visible adventurer fights independently
- **WHEN** a nearby adventurer uses a learned spell in an independent fight
- **THEN** the observer sees that cast once using the recorded spell gesture and effect.

### Requirement: Game icon

The game page SHALL expose the project's emblem as its browser favicon.

#### Scenario: Open the game in a browser tab
- **WHEN** the browser loads the game page
- **THEN** its tab uses the project emblem.

### Requirement: Enemy rank in combat

Ranked enemies SHALL display a rank pictogram with a localized label available on hover and to assistive technology. The target portrait SHALL use a decorative rank frame and the enemy name SHALL use the matching rank colour. The in-world combat label SHALL also use the rank colour.

#### Scenario: Target a ranked enemy
- **WHEN** a player targets an elite enemy
- **THEN** the portrait frame and labels use the elite rank colour and the pictogram exposes the localized rank name.

### Requirement: Compact world HUD

The hero and party HUD cards SHALL show a known god's public name below the class with an icon for the god's observed disposition. Status tooltips SHALL identify the effect source with a pictogram and its localized name. Closing the seasonal event dialog SHALL dismiss the weather tooltip until the player deliberately interacts with the weather control again.

#### Scenario: Close the seasonal event dialog
- **WHEN** the player closes the seasonal event dialog
- **THEN** the weather tooltip closes until the player interacts with the weather control again.

### Requirement: Hospital couch rest

A hero or adventurer in the hospital SHALL reserve a free couch while recovering from defeat or waiting out a healing cooldown with at most a quarter of their health. The scene SHALL place the character lying on the reserved couch. The reservation SHALL become available when the character no longer needs recovery or leaves the room.

#### Scenario: A defeated adventurer recovers in hospital
- **WHEN** the defeated adventurer starts recovering in the hospital and a couch is free
- **THEN** the adventurer lies on that couch and releases the reservation when finished or after leaving.

### Requirement: Accordion appearance

The button accordion SHALL show its bellows, button panels, and hand strap on the equipped model and use a thumbnail of that model.

#### Scenario: Equip the button accordion
- **WHEN** a character equips a button accordion
- **THEN** its model displays the bellows, button panels and hand strap, and its thumbnail depicts that model.
