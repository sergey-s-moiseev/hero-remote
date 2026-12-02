## ADDED Requirements

### Requirement: Spellbook catalogue

The Skills panel SHALL open a separate Spellbook dialog beside the caster's original ability. The book SHALL present a paged spread of spell icons. Learned icons SHALL appear in full colour and unlearned icons SHALL be muted. The spell information SHALL be available on hover, keyboard focus and tap. It SHALL include the spell's effect, base power, recovery in rounds, recommended level, and learned status or lesson price. Closing the book SHALL return to the hero sheet.

The mage and healer catalogues SHALL each contain fifty spells spanning levels 1–60.

The healer's original Emergency Bandage ability SHALL appear once, in the Spells section next to the book.

The book control SHALL keep a compact height beside the ability description. Its spread SHALL align square icon frames and reserve two lines for each spell name.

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

### Requirement: Full-screen game controls

The game scene SHALL use the full viewport during play. Settings SHALL provide the authenticated player's logout control. The screen for creating a hero SHALL continue to provide access to logout.

### Requirement: Shoulder clearance in idle poses

The starter and fitted vests SHALL follow the curve of the armholes. The Mixamo idle pose SHALL leave extra room between the arms and torso on slim builds of both character profiles.

### Requirement: Spell and encounter effects

The client SHALL use the recorded spell identity to render its visual element and recipient in encounter and arena rounds. Attack spells SHALL have charge, travel and impact cues. Healing and wards SHALL appear around the recipient. The elemental palette SHALL distinguish fire, frost, water, lightning, light, nature and arcane energy. Impacts, combat statuses, elite abilities, signs and arena portals SHALL use the same visual style. Reduced Graphics SHALL suppress decorative effects while preserving combat feedback in the interface.

### Requirement: Game icon

The game page SHALL expose the project's emblem as its browser favicon.

### Requirement: Enemy rank in combat

Ranked enemies SHALL display a rank pictogram with a localized label available on hover and to assistive technology. The target portrait SHALL use a decorative rank frame and the enemy name SHALL use the matching rank colour. The in-world combat label SHALL also use the rank colour.

### Requirement: Compact world HUD

The hero and party HUD cards SHALL show a known god's public name below the class with an icon for the god's observed disposition. Status tooltips SHALL identify the effect source with a pictogram and its localized name. Closing the seasonal event dialog SHALL dismiss the weather tooltip until the player deliberately interacts with the weather control again.

### Requirement: Hospital couch rest

A hero or adventurer in the hospital SHALL reserve a free couch while recovering from defeat or waiting out a healing cooldown with at most a quarter of their health. The scene SHALL place the character lying on the reserved couch. The reservation SHALL become available when the character no longer needs recovery or leaves the room.

### Requirement: Accordion appearance

The button accordion SHALL show its bellows, button panels, and hand strap on the equipped model and use a thumbnail of that model.
