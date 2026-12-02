# Challenge to the arena: release

## ADDED Requirements

### Requirement: Challenge for 75 Prana
The arena button SHALL be next to the "Occupy" button without changing the width of the scene. The server must accept the call with a margin of 75 Prana and after [reload the call](../../../hero-remote-mvp/specs/arena-duel/spec.md#requirement-recharging-the-arena-call) regardless of location, occupation and trust. The call must write off 75 Prana and up to 15 available Trust Points. Repeated the same request must return the saved result.

#### Scenario: Not enough Prana
- **WHEN** prana stock is less than 75 and no match yet
- **THEN** the button is disabled and next to it says "75 Prana Needs." The server rejects the call and saves the current activity and resources.

#### Scenario: Hero is busy, trust is exhausted
- **WHEN** the hero of 75 Prana, there is no trust and he is involved in combat, resting, walking along the route or doing other things.
- **THEN** the server interrupts the current session and stops the hero at the call site.

#### Scenario: Stock above call price
- **WHEN** player calls up hero with 80 Prana
- **THEN** hero enters the arena with 5 Prana

### Requirement: Rival
The server SHALL select a free, comparable adventurer within three levels, and if there is no suitable adventurer, the search must use a separate sparring partner of the hero level.

#### Scenario: All adventurers are busy
- **WHEN** hero with stock from 75 Prana sends a challenge and there are no free comparable adventurers
- **THEN** after the search, the hero moves to the arena to the sparring partner.

### Requirement: Prize
A victory SHALL award `10 + 2 × hero level` gold. It SHALL also have a 0.15 chance to award an Epic item and a 0.02 chance to award a Legendary item. The prize item SHALL be usable by the hero's class and bear an arena mark. The arena SHALL NOT award experience.

#### Scenario: Winning without a thing
- **WHEN** 10 level hero wins and the draw of the thing did not fall
- **THEN** he gets 30 gold. Trustback is up to 5 points and depends on actually written off trust.

#### Scenario: The Legendary Thing
- **WHEN** the joke falls on the "Legendary"
- **THEN** the hero receives gold and a piece of 5-ranked quality "Legendary" with a trace of the arena, and the episode in the diary calls it

#### Scenario: Backpack full
- **WHEN** there is no place to put the prize and no replacement.
- **THEN** hero gets gold in triple the selling price instead.

### Requirement: Search for rivals and teleportation
When a call is made, the server SHALL write off the price and run a four-second search at the call site, the client must immediately show the search effect of the stopped hero, and after the search, the server must transfer the hero to the arena, and the client must switch the camera to the site, and in battle, the client must turn the fighters to each other and show them from a perspective without overlapping the site.

#### Scenario: A challenge
- **WHEN** the player presses the available call button
- **THEN** the character stops, the effect and state of the search are visible for four seconds, then the camera switches to the arena.

#### Scenario: Less traffic
- **WHEN** the "Less Motion" switch is switched on
- **THEN** no flash, sparks are half as short, transfer time is the same

#### Scenario: 2D mode
- **WHEN** game
- **THEN** in the tape there are lines about finding an opponent and transferring to the arena

### Requirement: Match in its own copy
Each match SHALL be played in its own instance of the arena, regardless of the number of heroes on the surface; the state is occupied and the queue SHALL NOT be. Alien match should not be visible from the common map. The match should not add appeals to the provider beyond the usual fight.

#### Scenario: Fifty calls at once
- **WHEN** fifty heroes send a challenge in the same second.
- **THEN** every match starts after a four-second search, no one gets rejected.

#### Scenario: Alien viewer
- **WHEN** the owner of another hero looks at the ring of the arena from the common map during someone else's match
- **THEN** he sees an empty playground with flags and residents, not someone else's fight.

#### Scenario: AI spending
- **WHEN** the performer compares the number of calls to the provider per hour with and without matches
- **THEN** zero

### Requirement: The mating of two heroes
If there is a challenge from another character with a level difference of no more than three, they SHALL become rivals to each other; each pays its own call price. The rule must be disabled by setting up `arena_pair_heroes`.

#### Scenario: Ey and Ey at the same time
- **WHEN** ui sends a call and after a second does the same Yi, and their levels differ by no more than three.
- **THEN** both pay the call price and are transferred to the common copy after four seconds of searching, the fight begins after both arrive.

#### Scenario: The search didn't cross
- **WHEN** the call came after the search for Ei ended.
- **THEN** each gets an adventurer opponent, and the matches are in different copies.

### Requirement: The area on the map
The Flush Circle arena SHALL be a surface point above the guild, behind the road, towards the mountains, with its own models: a circle, a fence, flag posts, benches, a referee's table, a gate. The fight should be shown from a low chamber in three quarters; during the match, the infestation and signs should be closed; after the end, the hero should return to the guild.

#### Scenario: On the map
- **WHEN** player
- **THEN** the arena is visible above the guild, across the street, and the hero can walk to it.

#### Scenario: Audience
- **WHEN** match-up
- **THEN** free NPCs and residents gather on the benches, they applaud when hit, and as a result they diverge.

#### Scenario: 2D mode
- **WHEN** game
- **THEN** call, rounds and outcome are lined with the same numbers

#### Scenario: A duel in the diary
- **WHEN** player opens the tab of the fight after the match
- **THEN** the transfer, rounds and summaries are all part of the same episode as the result. Rounds are available on disclosure.
