# Divine Prana: A Sign Seen and Meaningful

## ADDED Requirements

### Requirement: Appearance of the sign
A good sign SHALL appear as a column of warm light with a ring on the ground. A bad sign SHALL appear as a cloud with cartoon lightning. The sign effect SHALL have a second layer in its own color. The hero SHALL straighten up and look skyward for a good sign and flinch for a bad sign. Lightning SHALL NOT flash in reduced-motion mode.

#### Scenario: A good sign in the village
- **WHEN** player sends a good sign to the hero in the square
- **THEN** A column of light falls on the hero, the ring spreads on the ground, the hero straightens up and looks up.

#### Scenario: A bad sign
- **WHEN** player sends a bad sign
- **THEN** A cloud with lightning appears above the hero, he shudders and shakes off.

### Requirement: Hero speaks after sign
After each sign, the hero SHALL utter a phrase appropriate to the effect, the situation, and its character; the phrase must be retained in the sign record.

#### Scenario: Treatment for Low Health
- **WHEN** A good sign treats a hero who had less than a quarter of his health.
- **THEN** he thanked the man for saying goodbye, and the phrase remained in his diary.

#### Scenario: Lightning
- **WHEN** hero gets a bad sign
- **THEN** he admits he did wrong, and it's written down.

### Requirement: Any sign is a wake-up call
Every intervention SHALL interrupt the hero’s rest and sleep; the underutilized portion of the paid rest must be returned; the interpretation must be done in reality.

#### Scenario: A Sign to the Sleeper
- **WHEN** hero sleeps in a tavern room and the player sends a good sign with a gift
- **THEN** the hero wakes up, says the wake-up line, receives a gift, and the payment is returned in an unprompted time.

### Requirement: The Brain Signal
Immediately after the interpretation, the server SHALL request Jev analysis (the reason for the interference from the closed list, the fairness of the mark, the optional rule) and DeepSeek's hero phrase to 100 characters and personal inference from the first person to 80 characters. Without models, author string and output should be applied. Models SHALL NOT change the number of the mark.

#### Scenario: The hero did not take care of health
- **WHEN** he received a bad sign, losing almost all health in battle.
- **THEN** analysis calls the reason “not taking care of health”, the hero agrees that the sign is fair, and the conclusion appears in the diary.

#### Scenario: Models are not available
- **WHEN** neither Jev nor DeepSeek are responding.
- **THEN** use of author's phrase and conclusion by effect, the game continues

### Requirement: Conclusion changes behavior
The rule of parsing SHALL push the hero's decisions in his direction 24 game hours, at the same time must be valid no more than three rules, the rule should be stored in the memory of the hero, in the facts of subsequent decisions and in the recorder of episodes.

#### Scenario: After "not taking care of health"
- **WHEN** the hero received the rule to protect health and the next day in battle loses half of his health.
- **THEN** he chooses to defend or retreat more often than before the sign.

#### Scenario: I remember in conversation
- **WHEN** hero talks to adventurer about recent fight
- **THEN** he can mention the conclusion after the sign on the saved fact.

### Requirement: "The hero asks for a sign"
On a decision that changes the hero's day, the hero SHALL freeze and wait for the 60–90 sign for seconds with a visible waiting sign; a good sign leads to a bold fork, a bad one to a cautious one, according to the hero's interpretation. Without the sign, the hero must decide for himself and remember it. The window must appear no more than 1–2 once a game day and SHALL NOT occur in combat, indwelling and hesitation at the prey.

#### Scenario: Fork at the errand
- **WHEN** the hero stands before an unfamiliar errand with an incomprehensible risk
- **THEN** it freezes with the waiting icon, the sign buttons are highlighted, and the player has 75 seconds.

#### Scenario: It's up to you
- **WHEN** window expired without a sign
- **THEN** the hero chooses himself, in the diary of the remark “decided without you”, confidence slightly increased

#### Scenario: No more than two
- **WHEN** the window has been played twice in the past day.
- **THEN** the new fork passes without waiting.

### Requirement: Recording a sign in a diary
The recording of the sign SHALL show the effect with words, the occupation of the hero, his phrase and conclusion - without official terms.

#### Scenario: Reading a diary
- **WHEN** player opens the sign record
- **THEN** he sees what happened, what the hero did, what he said and what conclusion he made.
