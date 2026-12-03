# Conditions of life

## ADDED Requirements

### Requirement: Catalogue of states from life
The server SHALL maintain a catalog of 29 states from interaction with the world in six groups - food and drink, sleep and rest, weather, communication, fights and hikes, guild and mood - each with a source, duration and numbers according to design.md. The state must act on the hero and on all adventurers and must be preserved with the world.

#### Scenario: A tavern circle
- **WHEN** hero drinks first mug
- **THEN** it is the "Jolly": the sociability of +20, the courage of +10 for three minutes.

#### Scenario: Three mugs
- **WHEN** hero drinks third cup in a row
- **THEN** condition becomes "insolent": damage to −2, escape −20, learning ability −40 for six minutes

#### Scenario: Morning after
- **WHEN** “The slack” or “The slack” ends.
- **THEN** the hero falls "Hangover": treatment −20, learning ability −20, courage −10 for five minutes

### Requirement: Visible intoxication
The world view SHALL show intoxication on heroes and adventurers in proportion to the active drink state. The first-person effect SHALL follow the body currently possessed.

#### Scenario: Observing a drunk character
- **WHEN** the server reports drunkenness or stronger intoxication on a visible character
- **THEN** the character sways while the state is active. Light Graphics reduces the motion.

#### Scenario: Possessing a drunk character
- **WHEN** the player possesses a character with an active intoxication state
- **THEN** the world image blurs and bubbles rise while the interface stays sharp. The view effect clears when possession or intoxication ends.

### Requirement: Rest and Learning
Sleeping in a tavern room for at least a minute SHALL impose a "Rest": +25 learning capacity of two and a half minutes. Learnability should multiply the importance of the learning samples and the weight of the teacher's lesson ranging from 0,25 to 3.

#### Scenario: Sleeping down
- **WHEN** he sleeps in a tavern for a minute or longer.
- **THEN** after waking up, his learning capacity is +25, and lessons are learned more during this time.

#### Scenario: A Broken Dream
- **WHEN** the hero's sleep is interrupted by the sign of God
- **THEN** instead of "Rest" he gets "Broken Dream": learning −15, courage −10

### Requirement: Short effect "in the case"
When taking the Guild or Tavern assignment, the hero SHALL receive from +5 "In Action" to courage on 60 seconds if the mood slot is free, and five minutes have passed since the last operation. Continuation of the order SHALL NOT prolong the effect. The old indefinite state should be limited to a minute from the moment of overdraft.

#### Scenario: A long errand
- **WHEN** the hero continues to perform the assignment a minute after the adoption
- **THEN** the effect is complete and does not appear again without taking a new order.

### Requirement: Conditions of weather, communication and combat
A minute in the rain SHALL be "Wet"; a conversation with a growing relationship should be "In good company"; three wins in a row - "In excitement"; defeat - "Wounded." Each state should give numbers from the catalog.

#### Scenario: In the rain
- **WHEN** he's standing in the rain for a minute.
- **THEN** transitions are longer by 10%, treatment is weaker by 10% until it dries under the roof

#### Scenario: Three wins
- **WHEN** the hero won three consecutive fights
- **THEN** damage to +1 and courage of +15, and after the first retreat, the state flies away

### Requirement: Replacement and Reconciliation
The group slot SHALL hold one state; the new should replace the old, the same identifier should update the time; the blessings and curses of the signs should be summed up with the states of life; the event states should be removed only by their event.

#### Scenario: Two states of the same group
- **WHEN** he is in good company and he is fighting.
- **THEN** “In good company” is replaced by “I quarreled.”

#### Scenario: Insomnia
- **WHEN** he didn't sleep the second night.
- **THEN** “Insomnia” is kept until he sleeps.

#### Scenario: Combined bonuses
- **WHEN** temporary states reinforce one characteristic
- **THEN** the server applies the ceilings from design.md to the total bonus

#### Scenario: A personal bonus of group experience
- **WHEN** A hero, adventurer, or other hero gets a share of the experience.
- **THEN** the share is calculated without bonuses, and then increases no more than 10% only due to the recipient's states.

### Requirement: Six new features
The server SHALL read six characteristics of states: learning, courage, sociability, resourcefulness, prices and wear — with the points of application listed in design.md.

#### Scenario: Drunk in the store
- **WHEN** the hero under the "Drunkenness" buys from the blacksmith
- **THEN** he pays 20 percent more.

### Requirement: Memory of states and conclusions
Every overlay and withdrawal of a state SHALL be remembered with cause and outcome. After a noticeable negative state with a clear cause, the brain must be started to parse: cause, rule for the day, hero phrase and personal conclusion in the diary. The generated replica contains up to 100 characters, output to 80. Decisions must be stored in the recorder of episodes with signs of active states.

#### Scenario: Withdrawal after hangover
- **WHEN** the hero passed the “Hangover” after three mugs
- **THEN** the hero concludes not to drink more than two, and the day this conclusion affects his choice in the tavern.

#### Scenario: I remember in conversation
- **WHEN** hero Talks About the Weather With an Adventurer
- **THEN** he might mention getting wet and now he's waiting under the roof.

### Requirement: Balance of states
For long runs, the share of time under each buff SHALL not be higher than 40 %, under the debuff - not higher than 35 %; income and experience should not differ more than 10 % from the world without states; learning per game hour - no more than 25 %.

#### Scenario: The run
- **WHEN** the player compares eight worlds with and without states in six hours of play.
- **THEN** all the indicators in the strips, otherwise the duration is ruled
