# The universe in the hero: impulses

## ADDED Requirements

### Requirement: Impulses about the world and the hero
The universe SHALL offer four impulses: "Look around," "Look in," "Spread away," and "Hunting." The first three must immediately produce visible results: the highlight of the seen and the thought of the hero, the story of the object in front of the hero or a little pleasure in the place; "Hunting" - a breakdown towards the enemy with "Fury."

#### Scenario: "Look" at the sign
- **WHEN** the hero stands at the forge and God presses "Look in."
- **THEN** the hero says what kind of forge it is and who is in it, and the sign is illuminated.

#### Scenario: "Look" at the man
- **WHEN** the hero stands in front of the scribe and God presses "Look."
- **THEN** he tells you who he is and exchanges two lines with him.

#### Scenario: "Spread by the water"
- **WHEN** the hero stands by the water and God presses "Spread away."
- **THEN** the hero lets a pancake, others react, the hero's line sounds

#### Scenario: There's nothing remarkable about it
- **WHEN** the hero stands in an empty place and God presses "Look."
- **THEN** petal is not available with the reason "There is nothing to look at here", and nothing is written off

### Requirement: “Hunting” – the breakdown and throwing out of God
On the impulse of "Hunting", the hero SHALL abandon the current occupation and run to the nearest enemy at a speed ×1,5; the order must be maintained. The conquest must end at the moment of pressing. The hero SHALL NOT abandon "Hunting." In the absence of an achievable enemy, the impulse must be inaccessible with the cause "There is no prey near."

#### Scenario: Disruption in the field
- **WHEN** hero goes on an errand next to the hunting ground and God presses "Hunting"
- **THEN** the hero throws the transition and runs to the beast, the camera returns to observation, and after the fight he returns to the assignment.

#### Scenario: Updating the World After Hunting
- **WHEN** the applicable "hunt" completes the indwelling
- **THEN** the tape tells the reason for the completion, and the client continues to receive updates to the world

#### Scenario: There is no enemy nearby
- **WHEN** hero in the village and there is no achievable enemy nearby
- **THEN** petal is not available with the reason "There is no prey near", nothing is written off

### Requirement: "Fury"
Rage SHALL start in the first round of combat and last 5 seconds. The hero gains `max(10, 0.6 × hero damage)` outgoing damage and takes `max(5, 0.6 × average enemy damage)` extra incoming damage (+10 and +5 at level 1). The hero attacks each round and SHALL NOT defend, flee, or drink a potion. A faint red glow and a status icon with a countdown SHALL appear around the hero.

#### Scenario: Fighting under "Fury"
- **WHEN** the hero of the first level under the "Fury" enters the battle
- **THEN** every round he attacks with more damage on the 10, gets more on the 5 and a red halo glows around him.

#### Scenario: Hero of the thirtieth level
- **WHEN** the hero of the thirtieth level under the "Fury" enters into battle
- **THEN** bonuses of more than ten and five are the same share of his strength as he was at the first level.

#### Scenario: The rage is over
- **WHEN** 5 seconds of rage and the fight is on
- **THEN** the glow fades and the hero fights as usual, including defense and flight.

#### Scenario: Victory and defeat
- **WHEN** the hero wins in a fight that begins with rage.
- **THEN** trust grows on 3, and an episode of "Fury" appears in the diary with rounds and damage sustained.

### Requirement: The balance of "Fury"
Long runs of the fight with "Fury" SHALL give more victories than a regular fight with the same enemy, at least 10 percentage points; loss of health in it SHALL NOT exceed 1,25 from a normal fight; defeats should not be more 1,2 from the usual. The breakdown should go to the enemies in the band ±3 level; elite and boss - only with the health of the hero from 70%. The outcome of the rage should be remembered by the hero.

#### Scenario: Stripes aged
- **WHEN** the artist compares eight worlds with and without the Hunt on three bands of levels.
- **THEN** all four indicators in the design.md bands

#### Scenario: Dangerous target
- **WHEN** next to the hero is an elite enemy, and the hero has half the health
- **THEN** the failure goes to the usual enemy, not to the elite.

#### Scenario: The Tough Exodus
- **WHEN** hero was defeated in a battle with fury against a boar
- **THEN** he remembers that, and next time he's going to the boar, he's going to slow down.

### Requirement: "Look around" with a chance of finding
Look around SHALL work at every point: show what you've seen and what you've thought, always, and find something with a chance of 35% adjusted for curiosity and weather, no higher than 70%, no more than one thing per point per game day. The draw should be determined by the seed of the world, day and point.

#### Scenario: Found
- **WHEN** snatch-up
- **THEN** the hero looks around, highlights the find, and it gets into a backpack or in a magazine.

#### Scenario: I didn't find it
- **WHEN** snatching at the point didn't come to light
- **THEN** the hero still looks around, highlights what he saw and says the thought of the place.

#### Scenario: Same point on the same day
- **WHEN** the player presses “Look at the same point on the same game day.”
- **THEN** the new thing is not there, but the thought and lighting are shown.

### Requirement: Payment for the result
The impulse SHALL only write off the prana, and only if it applies here and now. The impracticable pulse button should be turned off and keep the name available. The panel SHALL NOT display a signature under the button off. An impracticable pulse should not write off the prana. The trust should not change from the treatment itself.

#### Scenario: Applicable momentum
- **WHEN** the hero stands at the well and the player presses "Distribute".
- **THEN** 6 Prana is written off, trust does not change, the hero tosses a coin

#### Scenario: In combat
- **WHEN** hero in battle and player presses "Look"
- **THEN** petal is not available with the cause of "not before", prana and trust are not written off

### Requirement: Responds to the hero's brain
The hero's brain SHALL decide whether to accept or refuse the facts of the situation; the refusal must have a reason from a closed list, sound like the hero's voice and cost nothing. Without the provider, a local formula of trust and traits must be applied.

#### Scenario: Refusal in urgent case
- **WHEN** he is a hero with a task with a close deadline and God asks to “spread away”
- **THEN** the hero refuses with a line that once, prana and trust do not write off.

### Requirement: Trust in the Outcome
Trust SHALL grow on 2 when the hero listened and liked it, fall on 2 when it was awkward, and not change in the other cases. "Look around," "Look around" and "Distribute" should keep the populace.

#### Scenario: Stroke the cat
- **WHEN** hero on impulse stroked the cat
- **THEN** trust grows on 2, and the line of the hero remains in the magazine.

### Requirement: Repeated delivery
Re-delivery of the same pulse SHALL return the first result without re-debiting.

#### Scenario: Double-push
- **WHEN** the same tap reaches the server twice.
- **THEN** second request returns the first result, prana is written off once
