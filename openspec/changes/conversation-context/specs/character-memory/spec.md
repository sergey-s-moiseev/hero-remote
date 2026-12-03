# Memory: Conversations and Promises

## ADDED Requirements

### Requirement: Memory of conversation
At the end of the conversation, each participant SHALL remember the outcome of the conversation with the tags of the participants, topics and places. The next meeting of the same characters, the narrator should receive the summation of the previous conversation by fact; the reminder should appear no more than one per game week per pair.

#### Scenario: Meeting the next day
- **WHEN** lada and Taia meet in the guild the day after talking about the door-shield
- **THEN** the line may refer to that conversation, and the fact for it is taken from the saved result.

#### Scenario: Frequent meetings
- **WHEN** the same characters meet every day.
- **THEN** the reminder is not heard more than once in a game week.

### Requirement: Promises
Three kinds of promises -- meet, show, treat -- SHALL arise only from decisions and events on the server, and execution and violation should be recorded in the diary and memory of both, and change the design.md relationship.

#### Scenario: Not coming to the meeting
- **WHEN** the character promised to meet and didn’t come.
- **THEN** attitude falls on 3, a comment about the non-appearance appears in the diary

#### Scenario: Showing the thing
- **WHEN** the character promised to show it and put it on the next meeting.
- **THEN** the promise is made, the promise is fulfilled.

#### Scenario: A treat for help
- **WHEN** the character was cured in a common fight and then both ended up in a tavern.
- **THEN** the obligor pays for the mug, the promise is fulfilled
