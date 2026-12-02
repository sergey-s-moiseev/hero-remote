## ADDED Requirements

### Requirement: Quest-Derived World Knowledge

New and returning characters SHALL receive a concise briefing derived from world facts and relevant posted, accepted, completed, or expired quests. The simulation SHALL identify whether each fact is public, shard-local, or personal and preserve its source and time. Characters SHALL use relevant facts when choosing quests and routes.

#### Scenario: Another adventurer has taken a commission

- **WHEN** an adventurer has accepted a commission and a newcomer asks what needs doing
- **THEN** the newcomer can learn that the job is underway and consider other available work without treating the accepted job as completed

### Requirement: Walkable Visitor Placement and Queues

Heroes, adventurers, and NPCs SHALL use separate reachable visitor positions around service points. Placement SHALL respect floors, boundaries, furniture, service posts, and movement paths. When safe positions are full, visitors SHALL use reachable waiting positions or another valid service path. Service completion SHALL follow the authoritative queue or appointment.

#### Scenario: Several visitors reach a full quest office

- **WHEN** more visitors arrive to turn in quests than the room can hold
- **THEN** overflow waits in reachable space, entrances remain passable, and visitors complete eligible turn-ins without occupying the same position
