# Autonomous Solutions – Character Learning

## ADDED Requirements

### Requirement: Characteristic student
Each hero and adventurer SHALL have their own learning policy, an MLP over the linear prior, training the residual delta. Character weights don't squirm or mix; personal traits enter the network. Delta is tightly confined to the trust area, with zero weights, behavior matches prior. Failure or absence of a student leaves prior behavior without stopping the simulation.

#### Scenario: A cold start
- **WHEN** character created or weights dropped by migration
- **THEN** student works with zero delta, behavior is indistinguishable from linear prior, learning errors do not affect decisions

#### Scenario: Student failure
- **WHEN** libras are invalid, training has fallen or numpy is unavailable
- **THEN** decisions prior, simulation continues, failure is visible in telemetry

### Requirement: Improvement of linear prior
Linear logic SHALL remain the basis of learning and reserve behavior. Coefficients are calibrated by offline regression on recorded episodes; missing features are added (potions, strength, elite enemy techniques for the hero, time of day, pressure of the deadline of the assignment); degenerate situations receive different conditions. Calibration is reproducible and versioned along with the rules.

#### Scenario: The degenerate situation
- **WHEN** in a situation, several actions are permissible, but on the accumulated data, the choice is always the same.
- **THEN** calibration marks the situation for addition with features, rather than silently accepting a constant

#### Scenario: Talking at a cold start
- **WHEN** A hero or adventurer invites another adventurer to talk
- **THEN** local politics evaluates relationships, sociability, life priority, meeting memory, confidence, fear, health and fatigue, and the scene can be played before the first lesson of Jev.

#### Scenario: Reinvitation
- **WHEN** the adventurer rejects the invitation
- **THEN** the next attempt takes into account the pause between the invitations of the same couple, and the decision and its outcome remain available to learning.

### Requirement: Episode Registrar
The server SHALL record significant decisions of heroes and adventurers, including solo forays. The record contains the vector version, action, outcome, tick and episode ID. The case is stored in PostgreSQL separately from the log trimming logic, with a limit on the character.

#### Scenario: Downloading incompatible recordings
- **WHEN** a record with an unknown action or previous version of the features is downloaded
- **THEN** the entry is quarantined and the weights of the other version are excluded from training.

#### Scenario: A magazine cropping
- **WHEN** the history of the world is cut off by the limit
- **THEN** training tuples remain available for calibration and lessons

### Requirement: The Jev lesson
Once in 15–20 active character minutes, the server SHALL send Jev a digest of difficult episodes from the previous lesson: disagreements, defeats, new situations, moments with a deity. The answer is a validated JSON with tags (action from the directory, confidence, no more than one readable rule). Jev does not change the weight directly. If Jev is unavailable, a non-response or budget exhaustion, the lesson is missed, learning continues on the outcomes.

#### Scenario: Teacher's Unhappy Response
- **WHEN** Jev Returns Off-Castre Action or Broken JSON
- **THEN** the tag is dropped, the rest of the lesson tags are applied, the incident is visible in telemetry

#### Scenario: Budget exhausted
- **WHEN** teacher's day limit reached
- **THEN** lessons are suspended until the recovery window, the behavior does not change, the student is completed only on the outcomes

### Requirement: Refactoring calls to providers
Once the student is turned on, the server SHALL remove Jev turn-based calls from the solutions: shadow combat polling and city shift prequels are excluded, menu and combat choices are prioritized for the student. Jev is called only for batch lessons, including significant forklifts of the campaign; DeepSeek remains the narrative for visible tabs. Targeted expense is set by the call metric for active hour of the world and is checked by runs before and after refactoring.

#### Scenario: A comparison of before and after
- **WHEN** the world works an hour before and an hour after refactoring with the same behavior
- **THEN** the number of Jev calls per hour drops by an order of magnitude, and the results of behavior in headless runs do not deteriorate.

### Requirement: Learning on outcomes and superstitions
Real outcomes SHALL be used as a learning signal with less weight than a teacher's tags. Continuous outcomes include health, gold, strength, time and goal fulfillment. Personal signature should be displayed in a diary. Consistent conflicting outcomes should weaken the learned rule.

#### Scenario: The sign was not confirmed
- **WHEN** the rule learned twice in a row led to the worst outcome.
- **THEN** his influence is extinguished to zero, a note of disappointment appears in the diary.

### Requirement: Research and Coverage
The student SHALL be able to get data on rare activities: in safe situations (training, hunting with a margin of health), the politician has a low probability ε chooses the permissible action outside the prompt prior. The study is limited in frequency and only in situations without irreparable risk; in errands and against elite opponents, it is disabled. Without this, the student will never see the outcome of the defense, potion or escape, and will learn only confirmation of the obvious.

#### Scenario: Safe trial
- **WHEN** hero with a reserve of health hunts in a familiar place
- **THEN** from time to time he tries a defense or potion in a round where he offers an attack; the sample is seen in the journal as a practice of reception.

### Requirement: Determinism and Explanation
Learning SHALL be single-threaded and deterministic: fixed seeds, sorted batches. The reason for the solution remains understandable: `reason_code` is formed from prior contributions, the student adds a journaled limited delta. The tests are run with the student switched off by the flag and with a separate loss convergence test.

#### Scenario: A reproducible run
- **WHEN** the same world loses twice with the same seeds.
- **THEN** decisions and weights match

### Requirement: The Social Context of the Decision
The student SHALL have an ID of the person or companion available, a referral, relevant memories, and verified personal beliefs. The outcome of the conversation must be both. The outcome of the joint fight must be separately considered for the assistance observed, including treatment and preventable damage. DeepSeek's narrative MAY describe the recorded experience and actual signs of the character.

#### Scenario: Help changes next choice
- **WHEN** the adventurer rescued another in the completed episode
- **THEN** participants retain communication with a particular partner and may otherwise choose an interlocutor, companion, or method of assistance with a comparable offer.

### Requirement: Personal Inclinations and Experiences
The server SHALL consider the propensities for magic, strength, agility and animals in class selection, skill development and pet development. Practice and outcomes should clarify the preferences of the character.

#### Scenario: Two students
- **WHEN** two students have different propensities and confirmed outcomes of practice.
- **THEN** the choice of available class or skill may vary with the same resources.

### Requirement: Testing the impact of learning
Outcomes SHALL be closed at the observed boundary of the episode or a limited time. Headless rehearsal should compare legal actions from one shot of the training situation. Its hypothetical outcomes should be kept separate from the actual episodes of the character. After warming up, safe learning samples should remain available. A/B should show the number and proportion of decisions actually changed by the student, the availability and coverage of samples, determinism and main outcomes.

#### Scenario: Comparison of permissible actions
- **WHEN** in a safe learning situation, several activities are available.
- **THEN** rehearsal compares them on the same initial state, and the actual sample records only the performed action and its outcome.
