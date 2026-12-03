## ADDED Requirements

### Requirement: World and Shard Ownership

The runtime SHALL assign each resident character to at most one active surface shard and keep a shared world clock, versioned balance, economy, market, and world story state. Encounters, room capacity, and local presence SHALL belong to their shard. Each authoritative action SHALL have a single writer and a stable identity across retries.

#### Scenario: The same shared milestone is completed on two shards

- **WHEN** both shards submit completion for the same global milestone
- **THEN** the world applies the milestone once and publishes the same settled state to both shards

### Requirement: Capacity-Aware Assignment and Consolidation

Assignment SHALL consider resident occupancy, service capacity, encounter availability, and party cohesion. An additional shard SHALL open when existing shards reach configured thresholds. A low-population shard SHALL drain to compatible shards using a separate sustained threshold. A draining shard SHALL release its runtime only after resident transfers and outstanding commitments are resolved.

#### Scenario: Merge interrupted during a group move

- **WHEN** a group is transferred after reaching a safe stop and the server restarts during the operation
- **THEN** restart resumes or completes the same transfer, moves the group together, and preserves the same characters, progress, and outstanding receipts

#### Scenario: A destination is full during draining

- **WHEN** a proposed destination can no longer accept a group within capacity
- **THEN** the group waits in its current shard or is reassigned together to another eligible destination


### Requirement: Incidental greetings in the shared world
Nearby heroes MAY greet one another when a new encounter begins. Incidental greetings SHALL respect a 40-second cooldown per hero and a four-minute cooldown per pair, measured in game ticks corresponding to real time.

#### Scenario: The square stays crowded
- **WHEN** two heroes remain near each other or meet again during either cooldown
- **THEN** no new greeting occurs. When another greeting is eligible, the client receives a matching greeting and reply selected from the shared collection, avoiding recently used lines when alternatives exist.
