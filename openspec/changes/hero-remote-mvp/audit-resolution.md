# Closure of audit observations

2026-11-27 Editorial Board. All 13 comments are closed by **at the** specification level. This is not a report of executed tests: implementation tasks and acceptance scenarios remain open. Start numbers are collected in [mvp-rules.md](mvp-rules.md); mandatory requirements are in capability specs. Historical audit is not rewritten.

| ID | The problem at stake | Requirements and scenarios |
|---|---|---|
| HR-A01 | The order of simulation and waiting for AI | [simulation-runtime](specs/simulation-runtime/spec.md), [agent-decisions](specs/agent-decisions/spec.md) |
| HR-A02 | Memory and habits don't have a full renewal contract | [character-memory](specs/character-memory/spec.md), [agent-decisions](specs/agent-decisions/spec.md), [character-identity](specs/character-identity/spec.md) |
| HR-A03 | Shield and separate clothing not mixed with gaming slots | [gameplay-loop](specs/gameplay-loop/spec.md), [character-equipment](specs/character-equipment/spec.md) |
| HR-A04 | Intervention in an unavailable solution or lack of effect | [divine-intervention](specs/divine-intervention/spec.md), [agent-decisions](specs/agent-decisions/spec.md) |
| HR-A05 | The Life Cycle of NPC and Monsters | [world-content](specs/world-content/spec.md) |
| HR-A06 | Tasks and a packed backpack | [gameplay-loop](specs/gameplay-loop/spec.md) |
| HR-A07 | Multiple tab activity and pause time | [player-session](specs/player-session/spec.md), [simulation-runtime](specs/simulation-runtime/spec.md) |
| HR-A08 | Habit Effectiveness Has No Verified Thresholds | [observability-evaluation](specs/observability-evaluation/spec.md) |
| HR-A09 | Class Selection and the Ultimate Purpose of MVP | [character-identity](specs/character-identity/spec.md), [gameplay-loop](specs/gameplay-loop/spec.md) |
| HR-A10 | Migration of saves and compatibility of assets | [web-platform](specs/web-platform/spec.md) |
| HR-A11 | Cost limit for the entire service | [observability-evaluation](specs/observability-evaluation/spec.md) |
| HR-A12 | The first launch path and user states | [player-session](specs/player-session/spec.md) |
| HR-A13 | Dependencies of stages and status of references | [tasks](tasks.md), [corrected](mvp-rules.md) |

## Accepted simplifications

Round-the-clock combat with a total waiting time; five permanent traits and variable mood/preferences; a closed belief catalog; one set of clothing from individual models; one active quest; guest session; one server process. New floors, crafting, vector memory and arbitrage models are not added.

Jev remains the primary solution provider after the owner is clarified: DeepSeek is a storyteller and limited solution reserve; a single validator, a common deadline, individual roles and aggregate limits; no storyteller text changes the world. There is no claim that DeepSeek is cheaper than Jev.

Minor remarks have also been corrected: examples of the roller-coaster, the guest's regulatory status, full paths to the config, the sleeve angle in the original shirt assignment. The reference PNG after text change is not regenerated; posture and landing reconciliation is required before production. The PNG is not a proven model.

## Mandatory admission

- **HR-A01**: Delay Jev's response; send lightning and a fatal strike simultaneously; make sure a single, definitive outcome is not dependent on random network order.
- **HR-A02**: One outcome is repeated and reprocessed: memory and traits change once; the new threat eliminates the old habit.
- **HR-A03**: The character changes weapons and armor with a full backpack: the shield remains in the correct slot, the clothes do not disappear, the items are not lost.
- **HR-A04**: Help/punishment in pause, temple, 1 HP and inaccessible Jev give a certain result without empty write-off.
- **HR-A05**: The second post-cleaning trip provides an accessible cycle and transfers memories between different beings.
- **HR-A06**: A hero with a full backpack finds the quest loot or loses access to the target and continues the cycle without endless attempts.
- **HR-A07**: One tab is hidden, the other is active: the world is not frozen; after the last tab, it is frozen once.
- **HR-A08**: A lower-cost mode is not accepted if it slows progress or makes characters indistinguishable.
- **HR-A09**: A cautious hero doesn’t get stuck in front of specialization forever; after a boss, there is a certain goal or understandable conclusion to an MVP.
- **HR-A10**: After changing the catalog, the old hero is loaded correctly or receives an understandable failure without destroying the save.
- **HR-A11**: Creating multiple guest worlds does not result in unlimited requests from the provider.
- **HR-A12**: The user opens the game again or loses touch and understands whether the hero is saved and whether the simulation is underway.
- **HR-A13**: The stand does not invent its own rules, and having a PNG is not considered a proven fit or a finished 3D model.

1 implements the rules before AI is compared; 5 adjusts them by measurements; Graphics technical slice precedes mass generation; Structural validation OpenSpec checks the design, but does not prove balance, performance, AI quality and model compatibility. Tests are performed within tasks.md.
