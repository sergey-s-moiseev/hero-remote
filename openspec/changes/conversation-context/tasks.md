# Connected conversations - challenges

## 1. Conversation as an object
- [x] 1.1 `Conversation` in the campaign and in the general world: participants, theme, replicas, promises, outcome, state; storage up to 200 conversations (design.md, 1–2 solutions).
- [x] 1.2 Selecting a topic from facts by priority; moving to a related topic.

## 2. The Narrator
- [x] 2.1 `narrative.py`: Prompt with theme, summary, last six replicas, participants, location, weather and list of permitted mentions (solution 3).
- [x] 2.2 Connectivity check by list of allowed mentions; author's line upon refusal (solution 4); limit six narrator's replicas per conversation.

## 3. Memory and promises
- [x] 3.1 Recording of conversation in memory of participants; the result of the past conversation by fact at the meeting; limit of reminders (solution 5).
- [x] 3.2 Three types of promises: originating from server decisions and events, execution, violation, journal entries and memory (6 solution).
- [x] 3.3 `meet` is a hero and adventurer schedule; short threads in the squad on the route (7 solution).

## 4. Interface.
- [x] 4.1 Scene: thread with the topic and the last lines, marking of a promise; an episode of a conversation in a diary; the same markup in 2D.

## 5. Tests and acceptances
- [x] 5.1 Critical Path Tests: Refusal of a Remark with a Wrong Name, Limits on Replicas and Conversations, Three Types of Promises (Performance and Violation), Deterministic Reminder.
- [ ] 5.2 Counters: conversations on topics, the share of rejected by connectivity, fulfilled and broken promises, additional tokens per replica.
- [ ] 5.3 On the stand: a nighttime conversation in the tavern holds the topic and refers to his lines; the next day the character reminds of the conversation; the promise to meet is fulfilled and broken with the replica; a conversation in a squad on the route. attach footage.
- [ ] 5.4 `openspec validate conversation-context --strict`, full unittest, lean-review by diff.

Exit Criterion: Strict verification passes; unittest passes; replica expense has grown no more than 100 input tokens; 5.3 frames are attached.
