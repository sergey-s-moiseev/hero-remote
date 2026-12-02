## ADDED Requirements

### Requirement: World Economy Across Shards

The world SHALL apply a single version of balance settings and settle market and shared reward operations at world scope. Changes in shard count SHALL NOT duplicate a world-owned stock, grant, escrow item, or payout. Shard-local repeatable sources SHALL be included in world-wide supply measurements.

#### Scenario: A sale settles during a transfer

- **WHEN** a seller changes shards while a world auction lot is pending
- **THEN** the lot remains visible at world scope and settlement credits the same seller and buyer exactly once

### Requirement: Stage Balance Calibration

Before production shard capacity is adopted, staging SHALL compare equal resident populations on one and multiple shards. Reports SHALL cover XP and progression by level band, quest availability and waits, gold sources and sinks, market prices and returns, first encounters, and server and client performance.

#### Scenario: Additional shards increase resource supply

- **WHEN** paired trials identify greater per-character resource creation at the same world population
- **THEN** the rollout records the source and validates the adjusted balance against a new paired run
