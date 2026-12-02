# DeepSeek and Humor: Conversation as a Thread

## ADDED Requirements

### Requirement: Conversation is like a thread
The conversation SHALL be the object of the server: the participants, the place, the topic of confirmed facts, the lines in turn, the promises, the sum total. The narrator must receive the topic, the summation of what was said, the last six lines of thread, the participants with voices and relationships, the place, the weather and the list of allowed mentions, and must continue the thread without adding facts.

#### Scenario: Night talk in a tavern
- **WHEN** lada and Tai talk about finding a shield door
- **THEN** each next line responds to the previous one and sticks to the topic rather than starting a new one.

#### Scenario: A Theme Without Fact
- **WHEN** the participants do not have a common fact about the topic
- **THEN** you can have a conversation at the table, and you can have a conversation at the table, and you can have a conversation about events.

#### Scenario: Several adventurers in a tavern
- **WHEN** the hero starts a new conversation and there are several available adventurers in the tavern.
- **THEN** he prefers someone he hasn't spoken to in a long time, and the tavern-adventurers change at night.

#### Scenario: Talking about the find
- **WHEN** after the last conversation, the hero found the equipment and the previous topic was different.
- **THEN** the stuff and potions don't open up the subject of the find. The event that's already been discussed doesn't repeat itself in the next conversation.

### Requirement: Connectivity check
A replica SHALL be rejected if it names a name or object that is not in the subject, thread or fact of the scene. The rejected replica should be replaced by the author's line.

#### Scenario: Alien name
- **WHEN** the narrator's answer mentions Klim, who is not in conversation and in the fact of the scene.
- **THEN** the author's line is shown without this name.

#### Scenario: His name
- **WHEN** the answer refers to Taia, who has already spoken in this thread.
- **THEN** quipment allowed

### Requirement: The narrator's limits
No more than 12 lines SHALL be used per conversation, no more than six of them from the narrator; the rest are author's lines or silence. The increment of input tokens per replica should not exceed 100.

#### Scenario: The seventh line
- **WHEN** the narrator has already written six lines in conversation.
- **THEN** only the author's lines or pauses follow.
