# Evolution in a hero

## Purpose
The player briefly sees the world through the eyes of an autonomous hero and can push him to action. Time in the body wastes prana, and impulses waste trust.

The parameters are for the first pleist.

## ADDED Requirements

### Requirement: Entry and exit from the hero's body
The client SHALL show "Occupy" with a round button to the right of the negative sign. After the server is confirmed, the camera goes to the eye level. The intervention panel saves the size, the location of the buttons and both bands. The other impact buttons are turned off, and the info button shows the exit pictogram in the same place.

#### Scenario: Voluntary exit
- **WHEN** the player presses the button with the exit pictogram in the intervention panel or in the center of impulses before the prana is exhausted.
- **THEN** the server completes the installation and stops the flow. The client returns the camera's appearance.

### Requirement: Access and End
The system SHALL allow entry from a visible tab with a finished 3D scene with 20 prana stock. During prayer, resurrection or duel in the arena, entry is not available, while the player is in the body, normal signs and call to the arena are not available.

#### Scenario: Second tab
- **WHEN** the player tries to move from the second tab during active settlement
- **THEN** the server saves one active session of the setup. The second tab camera stays in the external surveillance mode.

#### Scenario: Prayer or Loss of Tab
- **WHEN** the hero begins a prayer or the tab loses the lease of observation
- **THEN** the indwelling ends without a penalty, and the prayer is awarded by the usual rules after the exit.

#### Scenario: Reboot
- **WHEN** the server loads the save made during the setup
- **THEN** external surveillance resumes with reserve and confidence

### Requirement: Expenditure of Prana and Forced Exit
The server SHALL write off the total stock of 1 prana for active second of sleep, 2 for quiet practice, 3 for movement and 5 for combat. At zero prana, the settlement ends, and the trust decreases at 5 points to a minimum of 0. The server together saves the remainder of prana, trust and the entry of the exit in the diary.

#### Scenario: Lack of prana on tick
- **WHEN** the remaining prana is not enough for more than one tick of induction
- **THEN** the stock becomes zero, the player returns to the external camera, and trust decreases once.

#### Scenario: Trust below 15
- **WHEN** when entering the body or during the induction, trust is lower than 15.
- **THEN** the prana is reset, the prana is reset, and the client returns the external camera. The diary tells the reason. The impulse that caused the exit does not have time to act. Beyond its price, the trust for such an exit is not written off.

#### Scenario: A pause in peace
- **WHEN** the world is on pause, and the reset session is active.
- **THEN** prana is not written off during this time.

### Requirement: The Hero's Look and Dream
The client SHALL show the world from the level of the hero's eyes, keeping the HUD readable. The camera follows the hero with a smooth turn. When the hero falls asleep, the edges of the screen converge like eyelids. While the hero is asleep, on top of the blackout, you can see smoothly changing colored spots without flashes. When you wake up, the eyelids open if the orbit is still active.

#### Scenario: First-person view
- **WHEN** player looks at the hero's eyes
- **THEN** the client hides floating location names, character names and classes, opponent signatures and damage numbers. Place names also disappear from the map and from the line of the current location. Signs remain visible. Inside the building you can see walls and ceilings. When you leave the body, the client returns signatures and an overview of the interior from above.

#### Scenario: Hero falls asleep during the invasion
- **WHEN** the server reports the beginning of paid sleep in the tavern
- **THEN** the client shows eyelid closure and sleep, and the prana strips and the exit from the body remain available.

#### Scenario: Prana ends in a dream
- **WHEN** the server completes the installation before the hero wakes up.
- **THEN** the client removes the effect of sleep and returns the external camera.

### Requirement: Influence on the choice of hero
The client SHALL show at the bottom right four round pulse buttons with colored pictograms around the exit pictogram button. The center button is reddish and slightly larger than the pulse buttons. The tip of each pulse opens above the entire panel, leaves all the buttons visible and shows the name, description and price range from 5 to 15 trust.

#### Scenario: Caution before a new choice
- **WHEN** A "Caution" pulse is available and the hero chooses between acceptable routes
- **THEN** the hero may choose to take a safer route or continue on the same path.

### Requirement: Consideration and price of momentum
The server SHALL receive impulses throughout the indwelling, including combat and sleep, and at each activation immediately write off a random integer from 5 to 15 trust. The context and character of the hero determine the response. The diary shows the actual price and the result.

#### Scenario: The hero can't respond
- **WHEN** the player sends a pulse in combat, in sleep or in other inappropriate circumstances, such as asking to hurry when in health below 75%
- **THEN** the server writes off trust and records that the hero could not respond.

#### Scenario: The situation has changed
- **WHEN** 12 active seconds did not have a suitable solution or a fight or sleep began earlier, the induction was completed or a new impulse came.
- **THEN** the waiting impulse is terminated. The already written-off trust is retained in the costs.

#### Scenario: Delivery replay
- **WHEN** the client repeats the sent impulse
- **THEN** the server returns the saved state of the request with the same identifier in the current process.

### Requirement: Hidden Treasures
The server SHALL only allow search on the "Look" pulse near an open foray or dungeon room. Some places may contain a hidden stash. The first search in a 40% location has the probability of finding a stash with 8–15 gold. The result is reproduced around the world and place. The usual actions of the hero, the map and the world picture do not reveal the stashes.

#### Scenario: A successful search
- **WHEN** the hero checks the place where the search opens the hidden stash
- **THEN** the server charges gold and writes the result in a diary.

#### Scenario: Re-search
- **WHEN** the player repeats the search in the verified location, including after the reboot
- **THEN** hero reports no find, new throw and re-reward ruled out
