# General simulation of heroes

## ADDED Requirements

### Requirement: The total surface of the world
Player heroes and a single lineup of adventurers SHALL meet on the common surface of the world. The server authoritatively determines the position, the phase of the world, the availability of adventurers and the employment of general meetings. The management and private data of the hero remain tied to the owner. The individual dungeon retains the boundaries of the instance.

#### Scenario: Two owners
- **WHEN** two owners enter the same area of the common surface
- **THEN** the server shows them each other's agreed positions, and they can influence each other through a permissible joint scene.

### Requirement: Joint sortie of heroes
The available heroes nearby SHALL be able to take a joint foray on the surface, and the server should apply the observed action and its consequences to both participants, preserve personal memory and protect the group from re-crediting.

#### Scenario: Rebuilding the Common Scene
- **WHEN** server restarted
- **THEN** previously saved heroes and canonical adventurers keep personal data and re-enter the same surface.
