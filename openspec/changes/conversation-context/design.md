# Connected conversations - design

## Context
Remarks writes `Narrator` into `hero_remote/narrative.py`: `dialogue()` receives the scene`conversation` : npc, seq, speaker, line) and screening history `recent_lines`, `use_dialogue()` he checks and remembers what he said. Prompt in `openspec/changes/hero-remote-mvp/design.md` ("Prompt for one line in a game") conveys fact, stage, voice, permitted detail, previous line, and recent motives. Night conversations of the hero - classes `tavern_chat`, `guild_chat`, `tavern_drink` (`NIGHT_SOCIAL_LOCATIONS`, `hero_remote/campaign.py:181`); Conversations between adventurers in a common world`hero_remote/shared_world.py`). Character memory. `Mind.remember()` (`hero_remote/decisions.py`).

## Goals / Non-Goals
Goals:
- The conversation keeps the topic and remembers its lines;
- The words do not disappear: characters remember conversations and reminders are appropriate.
- There are only promises that the server can verify.

Non-Goals:
- Free chat with characters (rule: the player speaks only with signs)
- long dialogues with the replica tree;
- A storyteller who creates new themes or facts.

## Decisions

### 1. Conversation is an object
`Conversation`: `id` participants (art.2–4 ), place, `started_tick`, `topic`, `turns` (who, text, reference to fact), `promises`, `state` (`open`, `ended`), `summary`. Stored in the campaign (`conversations` nothing more 200 the latter) and in the general world for adventurers. The result writes the code with a template on the topic and participants: Lada and Taya talked about the door-shield; Taya promised to show her”.

### 2. Factual theme
The topic is chosen by the server from ready-made facts, according to priority: a fresh event with the participant (arena, track, find, recovery) → order → weather → world event (ship has arrived, crossing is closed) → neutral topics of the tavern (food, count). Participants should know the fact: it is in their memory or observed (weather, place).

### 3. What the narrator gets
The prompt of one line is supplemented by the theme, the summation of what was said (before 60 words, writes code), the last six lines of thread, participants with voices and relationships, place and weather, a list of allowed names and objects. The rule of coherence: continue the thread, you can refer to thread replicas, there are no new facts. Cost: up to +80 input tokens per replica; the number of narrator's in one conversation is no more than six, the rest are author's lines or silence.

### 4. Connectivity check
Existing checks (language, plot, five-word repetitions) are supplemented by a list of allowed references: the names of characters and objects already present in the topic, thread or fact of the scene. Name or object off the list - the replica is rejected, the author's is shown.

### 5. Memory of conversation
At the end of the game, each participant remembers `conversation:<id>` with the tags of the participants, theme and place; important - if there was a promise or topic related to a thing, arena or trail. The next time the same characters meet, the narrator receives the summation of the previous conversation by fact; the reminder is appropriate no more than one per game week per pair.

### 6. Promises
Three kinds, each originating from a solution or server event, never from the text of the model:

| species | When it comes to | Enforcement | Violation |
|---|---|---|---|
| meet | pleasant conversation (attitude has grown) in a tavern or guild | Both are free the same evening the next day: `meet` | −3 attitude, a remark about the non-appearance |
| show off | Talking about something the other person doesn’t have | Next meeting with the wearer: a remark with the fact | If a thing is sold or broken, a replica of the loss, an attitude without change |
| treat | assistance in general combat (treatment, barrier) | next visit to the tavern together: a treat at the expense of the obliged (price of a mug) | ratio −2, replica |

Execution and violation write the server in the diary and in memory of both.

### 7. Where conversations are happening
Night conversations of the hero in the tavern and guild, visits to the workplace, conversations in the squad on the route (short threads up to four lines when two go together longer than 30 seconds), meetings in the tavern on the NPC schedule. The tempo of replicas is 6–10 seconds; display only with an open tab - as now.

### 8. Showdown
The scene shows the thread: the title with the theme ("On the door shield"), up to the last four lines with names, the promise marking. The diary stores the summation and the lines with the episode. In 2D, the same markup.

## Risks / Trade-offs
- Long context is more expensive: limited to six narrator lines per conversation.
- The conversation can be carried on an empty topic: topics without facts do not start.
- Promises create obligations to be fulfilled: three kinds with explicit checks.

## Default-accepted (controversial)
- Up to 12, up to six from the narrator.
- Before 200, conversations in campaign memory.
- A reminder of a past conversation is no more than one per game week for a couple of characters.
- The price of a treat is the price of a mug; a violation is cheaper than a promise to show the thing.
- Themes without facts ("about the weather" in clear weather) are not started.
