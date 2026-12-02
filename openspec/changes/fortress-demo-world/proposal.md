# Demo world for the fortress

## Why
The Fortress of the Mountain Shutter (levels of 30–50) is simulated in its entirety, but no one saw it in the game: from 29-th to 30-th level, you need 3,4 million experience, and the key is issued only for five errands. Sergey can not judge the fortress without seeing it. You need to give him a way to open it on the stand in a minute without changing the rules of the game and without touching other worlds.

Status: Speck. Approved by Sergey as a 2026-11-29 direction; implementation has not started.

## What Changes
- Administrative action "Demo of the fortress" for the chosen hero: 30-th level, permanent key, money, potions, equipment, the hero is at the gate and enters the fortress himself.
- The action is only available when the `HERO_REMOTE_DEMO_WORLDS=1` environment variable is turned on (on the stand; turned off by default) and requires explicit confirmation by the hero ID.
- The demo world is marked by an event in the journal and seen in the administration's Heroes list; removed by an existing removal action.
- The button is on the administration page.

## Impact
The new capability `demo-worlds`. The change adds an administrative route, a separate campaign preparation, a button and setting up the stand environment.The optional tag in the save envelope distinguishes the demo when restarted.The general rules of the game and the balance are maintained.
