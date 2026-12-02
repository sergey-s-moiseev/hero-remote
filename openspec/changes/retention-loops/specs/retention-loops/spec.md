# Holding loops

## ADDED Requirements

### Requirement: Digest of absence
After six hours of absence, the next entry SHALL show "Vesti Orakulovo" if there are events for release during the period. The title indicates the absence period in years, days, hours or minutes. The release has an introductory paragraph and a maximum of three short headings.

#### Scenario: Hero and Peace in the Absence
- **WHEN** player returns after a long absence
- **THEN** the series names the hero and briefly recounts key events with him and in the city: prayers in and out of the temple are counted separately, ordinary fights and visits are grouped together, and the subject, interlocutor or opponent are named only when there is a confirmed event.

#### Scenario: A very long absence
- **WHEN** part of the game magazine was removed by limit.
- **THEN** the accumulated counters and key facts are stored in a compact form, they reboot and combine with the remaining events without recounting, the release is still placed in one screen at the usual interface scale.

#### Scenario: Edition Editorial
- **WHEN** deepSeek is available within budget and request time
- **THEN** it edits the feed as a newspaper chronicle, a tavern or a reportage, and the server stores the links and numerical data from the summary, and if you make an error, timeout, or fail, the player gets a release of template text.

### Requirement: The design of the newsletter
The interface SHALL show the issue as a newspaper strip with a headline, date, links inside the text and small prints at the headings. The tips are opened when hovered, from the keyboard and touch. The icons and images are taken from the game resources.

#### Scenario: Reader looks at details
- **WHEN** the player opens a link to a person, opponent, thing, potion, place or event
- **THEN** you can see a portrait or thumbnail, and you can see a little bit of game information, and you can see a link to your character in the city news, and you can read and close the issue without a separate page of details.

### Requirement: Seasonal holidays
The world SHALL keep a calendar of four holidays for the game year (holiday - game month at the beginning of the season ≈ 5 real hours): harvest festival, foreign goods fair, ship arrival and night map tournament. During the holiday should change NPC classes, board offers, lots and auction prices, replicas and scenery of the square; after the holiday in the magazine should remain the result.

#### Scenario: Harvest Festival
- **WHEN** first-season
- **THEN** in the garland square, the greenie trades richer, on the harvest commission board, and the free pie gives "Satiety."

#### Scenario: Fair
- **WHEN** the foreign goods fair comes
- **THEN** rare lots appear at auction, prices are higher for the city fee, and a foreigner talks to a hero

#### Scenario: The outcome of the holiday
- **WHEN** holiday
- **THEN** the log record of the result, and the scenery removed

### Requirement: Guild Hall of Honor
The world SHALL track seasonal points for heroes and adventurers under the design rules. Record the results in the journal, awarding gold to the leader and including a line from the losing neighbor. Show the top three with medals, time left, and last season’s prize. Use the journal tab style for the season selector. Align action button centers on the minimap rim, placing the Hall of Honor opposite the quest log on the right.

#### Scenario: Race
- **WHEN** tai hands out more errands than a hero in a season
- **THEN** she heads the board, gets a prize, and the hero's diary records how far he's been beaten.

#### Scenario: Reset season
- **WHEN** season
- **THEN** the table is zeroed, last season remains a tab

#### Scenario: Member's card
- **WHEN** player picks a name on the board
- **THEN** the card opens with the seat, points, class, level, health, characteristics and rotating model in the participant's equipment, and when the snapshot of last season is available, the card shows the state at the end of that season.

#### Scenario: Downloading a participant model
- **WHEN** card opens
- **THEN** the portrait remains visible until the first frame of the model, and the characteristics are shown with the pictograms, and when choosing another participant, a loaded viewing scene is used.

### Requirement: Caching client resources

Versioned images, styles, scripts and scene assemblies SHALL use persistent addresses within the client version. The browser must reuse these files from a long cache. API responses and download errors SHALL NOT be stored in the client cache.

#### Scenario: Re-showing of the portrait
- **WHEN** the same character appears in a dialogue, squad or card.
- **THEN** the interface uses a single portrait address, and if you make a mistake, the personal image opens up the base portrait.

### Requirement: Story quarters
The world SHALL lead one stage story at once: 4–6 stages to a real quarter, promoted by heroic actions with time cues. The end of the story must forever change the city - the trail from the set: a memorial plaque, a new point, departure or return of the NPC. The first story should be "The Extinguished Lighthouse" of the base speck.

#### Scenario: Stage advanced by case
- **WHEN** hero delivered oil to the lighthouse
- **THEN** the story moves to the second stage, and the digest and board mention progress

#### Scenario: City trail
- **WHEN** the story of the "extinguished lighthouse" is completed
- **THEN** there's a lighthouse on the pass, there's a board at the watchman's, and you can see it all the way through.

#### Scenario: One story
- **WHEN** neighborhood history
- **THEN** the second one doesn't start until the end.
