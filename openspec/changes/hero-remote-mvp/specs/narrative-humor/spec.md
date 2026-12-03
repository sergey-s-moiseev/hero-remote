# DeepSeek and Humor

## Purpose
Contextual Russian-language replicas and comic diary based on real-life game events.

The diary requirements for episodes, connected scenes, variety of humor, and language testing describe the following iteration, and their implementation and acceptance is yet to come.

## ADDED Requirements

### Requirement: The voice of the character
A replica request SHALL contain the fact of the scene, the speaker's voice, his stable profile, current state, attitude to the interlocutor if there are up to three related personal memories. For mercenaries and NPCs, the author's description of the manner of speech is used, for the hero - the instruction to speak in the first person. The server uses up to four recent phrases of the speaker to check for repetitions. Texts from this story are not transmitted to the query.

#### Scenario: One Event for Different Heroes
- **WHEN** two characters with different profiles discuss defeat
- **THEN** each request contains a profile and personal memories of its hero, and the server fact of the defeat is preserved in both cases.

#### Scenario: Meeting with a service replica
- **WHEN** in the first 12 seconds after arrival, the character responds to the hero in the same place.
- **THEN** the diary retains the answer. The opening line of the same character is inferior to him, and the introductions of the other characters remain.

### Requirement: Facts Before Narratives
DeepSeek as NarrativeProvider SHALL receive validated events and decisions and return only narrative design. Text does not create items, discounts, orders, relationships and rewards; numbers are substituted from server data.

#### Scenario: A fictional award
- **WHEN** the answer contains an unsolicited field or adds a numerical reward to the replica.
- **THEN** the client leaves the author's cue. The reward is determined by the server event.

### Requirement: Limited Scenes
The server SHALL show the author's line in the accessible scene and can refine it with a single background request. DeepSeek returns one Russian-language line. The hero, mercenaries and individual NPCs can also react in the diary to confirmed events. The replica in the diary uses the speaker's name and a separate field from the fact of the scene.

#### Scenario: Bidding
- **WHEN** hero and Innkeeper Complete Deal
- **THEN** the client immediately shows the author's line, and if the background line is ready before the playback begins and the scene is still available, the client can show it in a conversation and diary, the price is taken from the event of the transaction.

#### Scenario: The hero's reaction in the diary
- **WHEN** the hero chooses a local assignment, fulfills its condition or suffers defeat.
- **THEN** the diary shows the fact and the line under the hero's name. Until the background answer is ready, the author's version is used.

### Requirement: Satire
The game SHALL combine satire of heroic pathos with everyday humor and self-irony: the names of places are based on their purpose, surroundings and owners. Jokes arise from the actions and replicas of the characters. The replicas of the guild, taverns, blacksmiths and coach respond to the current scene and differ in the manner of the character.

#### Scenario: Repeated victory over the boss
- **WHEN** the prize for the boss has already been paid and the hero again defeats him.
- **THEN** the diary explains the absence of a reprise by joking about the reward paid.

#### Scenario: A Normal Fighting Round
- **WHEN** the round ended without running away or a noticeable boss ability
- **THEN** record shows the round number, participants’ actions, damage and satellite assistance according to confirmed data

### Requirement: Names of places
The sign, map and diary SHALL take the name of the place from the server directory. The name of the host or employee is stored as the name of the NPC.

#### Scenario: The name of the tavern
- **WHEN** the hero goes to the tavern and meets the innkeeper
- **THEN** the sign, the map and the arrival record show the name "The Curved Nail." Agatha is designated as the innkeeper in the lines.

### Requirement: Generation by importance
Ordinary events SHALL either use author templates or remain without a replica. The selected events have a separate budget, a response time of up to five seconds and one background attempt. The response to the replica contains exactly one line field `line`. The server receives from 1 to 160 printed characters with letters, no digital characters and no corner brackets. When you refuse, delay or repeat a recent phrase, the author's version is used.

#### Scenario: DeepSeek's saved selection
- **WHEN** deepSeek returns a valid replica or selects an acceptable author's version
- **THEN** it's a system that links text to an event and stores it in the world. You can re-read old events after you restart. You can count the speaker's recent cues on the next generation.

#### Scenario: Voiceover of a new line
- **WHEN** open-play is a replica for the current dialogue or a fresh response from the speaker.
- **THEN** the client voices the selected text with their voice, and the current dialogue with the sound on can wait for the finished response within the generation time, and the background voice does not delay the simulation.

#### Scenario: Talking next to a hero
- **WHEN** NPC or self-employed mercenary says a line
- **THEN** the background reaction is available for generation, display and voice acting in the same place where the hero and the speaker met. Satellite replicas are available next to the hero in the squad. The event is stored in the diary.

### Requirement: Speech synthesis and playback
The server SHALL use local Silero `v5_6_ru` for Russian speech with stable voice, rate, pitch, and pause profiles for heroes, NPCs, and mercenaries. Apply scene-adjusted SSML `<prosody>`, voice-specific `<break>` boundaries, `+` before stressed vowels, and optional `**word**` emphasis. Normalize the peak and encode Opus in Ogg at 96 kbit/s. The client ducks music and effects during speech.

#### Scenario: DeepSeek writes a replica for voiceover
- **WHEN** the server requests a new replica for the character
- **THEN** deepSeek gets a consistent character and scene mood. query requires short spoken phrases, natural pauses, and the spelling of "e." The answer is plain text. The server adds markup.

#### Scenario: Emotions change with the event
- **WHEN** one character speaks after a victory, defeat, warm encounter or during a warning
- **THEN** the synthesis retains the speaker and changes the pace, height and length of pauses to suit the mood, and when the mood is not set, the question and the exclamation get their intonation.

#### Scenario: Repeated NPC Service
- **WHEN** NPC again provides a service with multiple author replicas
- **THEN** the NPC talks all the options before it replays, and the order is kept with the character and goes through the diary trimming.

#### Scenario: Sleeping in a Rented Room
- **WHEN** hero sleeps in Agatha's room
- **THEN** the diary reports on rest and restored health.

#### Scenario: Names and intonation
- **WHEN** the replica has a name, homograph or word with a controversial pronunciation.
- **THEN** the fusion markup stresses and removes the orthoepic ambiguities in the copy of the synthesis text.

#### Scenario: Sex announcers by character
- **WHEN** the performer reads the NPC profile
- **THEN** female characters use only female announcers (`baya`, `kseniya`, `xenia`), male characters only male (`aidar`, `eugene`), mixing of announcers of different sexes in one profile is prohibited

#### Scenario: A new scene during a speech
- **WHEN** the new scene becomes available after the current replica begins to be reproduced
- **THEN** the client lets the current replica end and checks for the new one before it's played, and if the tab is hidden or the player turns off the sound, the speech stops.

#### Scenario: Text delay
- **WHEN** the fight is over, but DeepSeek has not responded.
- **THEN** the result of the battle is already saved and shown; the diary uses a fact or pattern.

#### Scenario: Records of the mining and group
- **WHEN** the hero picks up an object, changes equipment, detects facial expressions, forms a group or makes a deal.
- **THEN** the diary reports the result from the server event, and the equipment records can show quality, repair, breakdown and cost.

#### Scenario: Record of throwing for loot
- **WHEN** play-off
- **THEN** the diary shows the numbers that have fallen and the name of the winner, and the record of the old save throw shows the calculation that was in effect at the time of the event.

### Requirement: Memory of NPC meetings
The replica SHALL use associated episodes from the [of the speaker's personal memory,](../character-memory/spec.md). The system transmits the meeting records available to the character. The transaction between the searchers and the issuance of the room use the author's text.

#### Scenario: Re-meeting at the crossing
- **WHEN** the hero is talking to the caretaker again about a case he has already discussed with her.
- **THEN** the context of a line can include her recollection of a previous encounter and her relationship to the character. If DeepSeek is not available, this is the author's recollection of the current event.

### Requirement: Connected scenes
The delivery, execution and delivery of one assignment SHALL form a connected scene. The context of the next line contains the current stage, its confirmed fact, the last relevant line from that scene if available, and a specific detail from the speaker's experience, if relevant. Author's versions convey the desired meaning at each stage. DeepSeek can refine the chosen line within the previous deadline and budget.

#### Scenario: Timon issues an assignment
- **WHEN** timon orders to pick up a bundle of napkins, and the heroine has not yet been on the market.
- **THEN** the answer that says the package is already in the heroine's possession is rejected in favor of the author's replica.

#### Scenario: The heroine returns to Nela
- **WHEN** when issuing “Coal Bags” Nelya asked to check the bottom of the bags and the task was handed over
- **THEN** the response to the surrender may return to this warning and is based on the result of the current assignment.

### Requirement: Verification of the language of the replica
The server SHALL check the Russian language of the new narrator's responses and the saved generated replicas before showing, voiceover and transmitting into context. The check takes into account the confusion of writings. When rejecting, the author's replica is used. If it is no longer in the save, the diary shows the fact of the event.

#### Scenario: Neli's answer in Chinese
- **WHEN** deepSeek returns Chinese text or downloads it from old save
- **THEN** the text is removed from subtitles, diary, voiceover and future context, using the author's cue or fact of the event.

### Requirement: Content Design
Item names, announcements, short dialogues, and jokes SHALL be pre-prepared and edited, based on the event, the character's manner, and the specific detail of the scene, neutral lines and silence are acceptable for a calm, businesslike or disturbing scene, and live generation is limited by budget.

#### Scenario: The usual changing of the guard
- **WHEN** changing the guard is normal and the hero does not speak with the guard.
- **THEN** the shift is reflected in the behavior of the guard. The diary shows a related line, if it was uttered.

### Requirement: Repeats of jokes and memories
The story of the show SHALL take into account the motif of the joke and the memory that has already been played. This applies to the author's and the generated lines. The strangeness of the character is available to the narrator when the event or specific memory is associated with it. Returning to a familiar motif is appropriate if the new detail changes the meaning of the reference. The duration of the interval between repetitions is selected by the playtest.

#### Scenario: Old phrase added to new
- **WHEN** the narrator begins a relevant line and adds a fragment of a recent statement by the same character.
- **THEN** the server rejects the match if both statements repeat five words in a row. Words that are in the same sequence contained in the confirmed fact of the current scene are permissible.

#### Scenario: Scene again
- **WHEN** semyon recently recalled the same repair, and at the next meeting nothing significant changed.
- **THEN** A paraphrased replay is omitted. Other appropriate lines, a short greeting or silence are allowed.

#### Scenario: Frol is making another assignment
- **WHEN** frol offers an instruction, formalizes its acceptance or accepts a report.
- **THEN** the speaker gets a confirmed fact and only the memory of the current assignment. The text of recent lines is used to check for repetitions. If a boundary mark or a former link of the boundary with dampness appears in the response or saved replica, the client shows the author's version. The name "Forest Mess" is available in the replica of the corresponding assignment.

#### Scenario: Spoons off stage
- **WHEN** the heroine with the habit of collecting spoons performs an errand about a canvas or bags, and not a single spoon is associated with the scene.
- **THEN** the habit is not offered to the narrator as an excuse to make a line, but the comment may be about the finding or the stage of the case.

### Requirement: Humor about gear
Special things SHALL be edited before they're added to the catalogue. Humor relies on a visible detail, origin, or proven property of a thing. DeepSeek gets a relevant fact, a speaker's voice, a reason to replica, and motives already heard. A calm replica is acceptable. The answer uses the current one-line format and passes existing language and plot checks.

#### Scenario: The shield after the departure
- **WHEN** hero used the "Spare exit" shield to cover the retreat, and the event is confirmed
- **THEN** the speaker can play a pen, a latch, or the outcome of the exit, and the replica doesn't attribute a different effect to the shield, and doesn't repeat the signature from the card.

#### Scenario: The equipment was only inspected
- **WHEN** the blacksmith sees for the first time something the hero has not yet used.
- **THEN** the story of a previous victory with this thing is unacceptable. If you reject a model answer, you can get an author's cue.

### Requirement: Significant event feed
The collapsed feed SHALL show the current activity and recent significant changes, including why the goal changed and the outcome when known. Show current travel on the map and in the scene. Skip routine transitions, arrivals, and NPC schedule changes. For meaningful stops, show the location and reason. Log ambushes, escapes, battle outcomes, quest finds, rewards, and signs as separate entries or episode updates.

#### Scenario: The road after the issuance of the order
- **WHEN** the hero took the order and passes several intermediate points.
- **THEN** the line of the current case shows the purpose and reason of the move when known. The tape shows up to the last five significant events.

#### Scenario: Mining in the tape
- **WHEN** hero picks up the subject
- **THEN** the result of a fight or opening of a chest shows the names and total number of items selected.

#### Scenario: A Sign in the Ribbon and Diary
- **WHEN** the hero gets a good or bad sign.
- **THEN** the recording shows the sign's view in text, color and pictogram of the sun or lightning, followed by the actual effect.

#### Scenario: The fight started and the enemy fled
- **WHEN** the hero meets a wild boar-sekach, and the enemy then escapes.
- **THEN** the diary details of the episode include the beginning of the fight, the rounds and related lines.

#### Scenario: Battle Lesson in the Tape and Diary
- **WHEN** combatant remembers the enemy's reception
- **THEN** the tape and the diary show the participant, the opponent and the lesson learned. The tape's re-update continues to show the event as it enters fresh records.

#### Scenario: Meeting the road
- **WHEN** enemy finds the traveler out of safe route
- **THEN** the diary reflects what happened. The hero's tape shows the event if he participated in it or if it changed his plans.

### Requirement: The diary that is being opened
The diary SHALL be opened from a tape without a modal layer. The diary uses a dark frame and a light page of the errand book. The cross button closes the diary. The Hero tab is opened by default. The other characters' independent files are available in the World tab. The Early button loads the previous page. If you make a mistake, the Repeat button is available.

#### Scenario: A commission through several sorties
- **WHEN** the heroine takes the “Coal Bags” from Neli, takes them away in the port and gives them after several crossings of the city border.
- **THEN** the diary shows one episode from a copy of the errand, the episode contains the rendition, the find, the surrender and the actual reward.

#### Scenario: Repair and sale at the blacksmith
- **WHEN** in one visit, the hero repairs equipment and sells spare items.
- **THEN** the hero section shows one visit, and the details show the path, the repairs, the deal, and the related lines.

#### Scenario: Reading Old Events
- **WHEN** the player reads earlier records and the client receives new events or updated text of an existing record.
- **THEN** the new event updates its episode or appears as a new episode, read position and details are saved, and the updated text replaces the previous one with the event ID.

#### Scenario: Filter and Pages
- **WHEN** there are no records of the selected type on the current history page.
- **THEN** the diary allows you to continue searching in earlier pages, a message that you have no records appears after you have exhausted the available history, and a repeat query saves the records you have already shown.

### Requirement: Grouping of journal entries
In the Hero, Peace, Fight and Replica tabs, the diary SHALL show the entire self-record, without a separate title and arrow. The recordings of one episode are combined under a disclosure summary. The summary shows the time, participants, status or outcome and reward if available. The route, rounds, shots and cues are revealed within the group. The type of recording denotes the icon and color.

#### Scenario: Single recording and episode recap
- **WHEN** in the selected diary tab is seen an episode with one uploaded entry
- **THEN** for an attached record, such as a round or a transition on an assignment, the diary immediately shows a summary of the available information and gives you the details. When the rest of the records are uploaded, the diary completes the same episode.

#### Scenario: The outcome of the battle and the extraction
- **WHEN** one side escaped, the battle ended in victory or defeat, or the hero opened the chest.
- **THEN** the title shows the outcome of the event, the name of a known opponent and the resulting prey. Round number, participants' actions and individual selection operations are visible after disclosure.

#### Scenario: Illustration of the recording
- **WHEN** for recording an illustration of the subject, a postcard or a portrait of the interlocutor is available
- **THEN** the diary shows a thumbnail of an object or an interlocutor. In a single entry, the card is immediately visible. In a group, the summary can show a thumbnail of a postcard, and the card itself is available in detail.

#### Scenario: Opening a party entry from the character card
- **WHEN** the player selects a Party History entry in the character card on a tablet or desktop
- **THEN** the journal opens on the Hero tab, expands the matching episode if needed, and scrolls to and focuses the selected entry
- **AND** the regular journal timeline remains available, including earlier pages.

#### Scenario: Party card on a phone
- **WHEN** the player opens the Party tab on a phone
- **THEN** the tab shows the roster with the Party History section hidden.

### Requirement: Local recording time
The tape and the full diary SHALL show the time of the event in the `[HH:MM]` format in the browser time zone. The server stores the real moment of the event separately from the game tick. The old timeless record shows `[—]`.

#### Scenario: Rebooting the diary
- **WHEN** player reopens recording with saved time
- **THEN** the client formats the same moment in their time zone

### Requirement: Reconciling the replica with the gender of the character
Author and generated dialogues SHALL consider the chosen gender of the hero when the SPC addresses or mentions the hero, and in a self-directed mercenary scene, the gender of that character is used.

#### Scenario: Hero returns to the familiar NPC
- **WHEN** NPC recalls a previous meeting or talks about the hero’s action in the past tense
- **THEN** the author's replica is chosen in the appropriate form, the generator gets the gender of the hero and the speaker separately from the fact of the event, the diary and voiceover use the chosen replica.

### Requirement: Journal errors during heartbeat

If a journal entry cannot be rendered, the server SHALL log the error and omit the event from the heartbeat response. The server SHALL still return the snapshot and its other entries. Training entries identify the action recorded by the simulation.

#### Scenario: One journal entry fails
- **WHEN** the journal cannot render an event during heartbeat
- **THEN** the heartbeat returns the snapshot and the server logs the failure
