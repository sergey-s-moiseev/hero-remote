## ADDED Requirements

### Requirement: Persistent Personal Experience

The simulation SHALL retain decision-ready memories by stable character ID, independently of the recent event log. A memory SHALL record its subject, time, observed outcome, and provenance. It SHALL be retrievable by relevant character, deity, location, or situation after a restart or shard transfer.

#### Scenario: Recall a rescue years later

- **WHEN** a character meets a former rescuer after log rotation, restart, and transfer
- **THEN** the rescue remains available to the decision and can affect the character's choice of companion

### Requirement: Consolidation and Chronicle

The simulation SHALL consolidate recurring experience older than 90 real days while preserving conclusions, evidence counts, and representative supporting and contradictory episodes. Durable milestones and lessons that still shape decisions SHALL remain retrievable. The player SHALL be able to revisit major episodes in the hero's chronicle.

#### Scenario: Archive is unavailable

- **WHEN** an external archive is unreachable during an encounter with an old companion
- **THEN** the hero can use preserved memories and continue making decisions from the simulation's database
