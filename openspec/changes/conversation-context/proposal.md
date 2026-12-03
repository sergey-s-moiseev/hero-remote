# Conversations with contextual memory

## Why
Today, the line is a single line on the fact of the scene: the narrator receives the fact, the voice of the speaker and one previous line (`Narrator.dialogue()` and `use_dialogue()` in `hero_remote/narrative.py`). Conversations have no topic, do not remember who said what, and there are no promises: the character can not refer to yesterday’s conversation or remind “you said that....” Sergey wants dialogue and communication to be coherent and keep the context.

Status: Speck. Approved by Sergey as a 2026-11-30 direction; implementation has not started.

## What Changes
- Conversation is an object on the server: participants, place, topic, lines in turn, summation, promises; no more than 12 replicas.
- The server chooses the topic from the confirmed facts (weather, find, footprint, arena match, errand, world event) and the model continues the conversation, rather than starting over again: it is given the summation of the topic and the last six lines.
- Connectivity check: in the replica you can only name those and what is already in the topic and previous replicas; otherwise, the author's line.
- Memory: Participants remember the conversation; the next time they meet, the narrator gets the result.
- Promises: Three types that arise only from the facts of the server (meet in the evening, show the thing, treat for help); performance and violation change attitude and fall into the diary.
- The scene tape shows the conversation with the topic and the last lines; the diary keeps the result.

## Impact
Expanding. `narrative-humor` (coherence), `character-memory` (Remembering conversations and promises) `web-platform` (tape of conversation) `gameplay-loop` (Pledge meetings). Relying on existing nighttime conversations`tavern_chat`, `guild_chat` into `hero_remote/campaign.py` and [npc-life](../npc-life/proposal.md). Touching. `hero_remote/narrative.py`, `hero_remote/campaign.py`, `hero_remote/decisions.py`, `hero_remote/store.py`, `hero_remote/journal.py`, `hero_remote/static/play.js`, `index.html`, `play.css`.
