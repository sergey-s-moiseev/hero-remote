# Conditions of life: buffs and debuffes from interaction with the world

## Why
Today, the temporary effects are only signs of God: 13 of temple blessings and 12 of boss curses (`hero_remote/status_effects.py`). The hero's quick actions do not change anything: drinking a mug, sleeping in a tavern, talking, defeat, rain pass without a trace for numbers. Sergey: you need debuffes from interacting with the world - for example, intoxication after alcohol from a hero or an adventurer, a buff of "rest" for a couple of minutes, increasing learning, after sleeping in a tavern, and a couple of dozen buffs and debufs.

Status: Speck. Approved by Sergey as 2026-11-30 direction; implementation not started. All numbers and durations are customizable.

## What Changes
- A catalog of 29 states of life: food and drink, sleep and rest, weather, communication, fighting and hiking, guild and faith, mood, each with a source, duration and numbers.
- Drinking in three steps by the number of mugs; hangover in the morning; “Rest” after sleeping in a tavern increases learning for a couple of minutes; awakened by a sign sleeps poorly and this is also a condition.
- States act on the hero and on all adventurers, are visible in the string of states with a badge and a countdown, fall into the facts of brain decisions and into replicas.
- Six new characteristics for states: learning, courage, sociability, resourcefulness, prices, wear and tear.

## Impact
The new capability `life-effects`; expand `agent-decisions` (States of the decisions) and `web-platform` (state line). Related to [weather](../weather/proposal.md), [sign-impact](../sign-impact/proposal.md) (a broken dream and resentment after the sign) [possession-impulses](../possession-impulses/proposal.md) ("Fury," "Dispersed") [npc-life](../npc-life/proposal.md) (Drunk NPC Goes Home) [character-learning](../character-learning/proposal.md) (learning ability). Touching. `hero_remote/status_effects.py`, `hero_remote/world.py`, `hero_remote/campaign.py`, `hero_remote/solo_adventures.py`, `hero_remote/learning.py`, `hero_remote/learning_student.py`, `hero_remote/narrative.py`, `hero_remote/static/play.js`, `play.css`.
