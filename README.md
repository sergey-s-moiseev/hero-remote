# The Wayward

[Official site](https://wayward.moses-team.ru/) · [License](LICENSE)

![Two adventurers walk through Orakulovo at dusk](hero_remote/static/art/landing/orakulovo-at-dusk.webp)

**The Wayward** is a browser RPG experiment by **Sergei Moiseev**, inspired by tabletop parodies of fantasy role-playing games. It takes its cues from the moments when a simple quest turns into an argument about the reward, or when the hero brings a kitchen utensil to a fight and somehow wins.

## A hero with a life of their own

You create an adventurer, give them a past, and become their god. Your hero has a temperament and remembers what happens to them. A bad fight can make them more cautious. A good companion can change who they want beside them next time. The other adventurers have lives and priorities of their own, so the town keeps moving even when you close the tab.

- **Give your hero a past.** Choose a look and write or generate a backstory. That history helps shape the character they become.
- **Earn their trust.** They can pray to you, and you can answer with a sign. The way you intervene shapes how they remember you and how much they trust you.
- **Read what happened.** Your hero chooses quests, companions, and fights. The journal follows the choices they made and what came of them.

![Adventurers discuss a guild contract by lantern light](hero_remote/static/art/landing/guild-table.webp)

## About the author

I'm **Sergei Moiseev**, the creator of The Wayward. I wanted to see what a fantasy RPG would look like if the hero had their own reasons for taking a quest and the player had to earn their trust. I'm building the character simulation and the world of Orakulovo around that idea. The humor comes from watching people with strong opinions try to make a living in a town that expects them to be heroes.

[Sergei Moiseev on GitHub](https://github.com/sergey-s-moiseev)

The project code is covered by [The Wayward Noncommercial License](LICENSE). The [asset license register](LICENCES.md) describes the terms for third-party materials.

The hero and other adventurers act on their traits, memories, and habits. Each has a small NumPy network that refines its action scores after the first in-game day. Jev reviews difficult episodes in batches. DeepSeek writes short lines about events that have already happened while the game is visible.

## MVP documentation

- [MVP proposal and scope](openspec/changes/hero-remote-mvp/proposal.md)
- [Architecture, decisions, and open questions](openspec/changes/hero-remote-mvp/design.md)
- [Initial rules and settings](openspec/changes/hero-remote-mvp/mvp-rules.md)
- [Resolution of 13 audit findings](openspec/changes/hero-remote-mvp/audit-resolution.md)
- [Development milestones and tasks](openspec/changes/hero-remote-mvp/tasks.md)
- [Visual style and references](openspec/changes/hero-remote-mvp/visual-guide.md)
- [Testable visual requirements](openspec/changes/hero-remote-mvp/specs/visual-direction/spec.md)
- [Specification index](openspec/specs/README.md)
- [Sources and estimation assumptions](openspec/changes/hero-remote-mvp/references.md)

## Character asset production

Use Meshy to generate universal base bodies **without clothing, weapons, or equipment**. Create clothing and comic props such as rolling pins and pot lid shields separately, fit them in Blender, and equip them in the game. Check rig compatibility, attachment points, and fit in motion. Use clothed concept art to guide the final look. [Modular bodies and equipment](openspec/changes/hero-remote-mvp/specs/character-equipment/spec.md)

## Languages

Use Language on the character creation screen or in Settings to switch between English and Russian. You can also open the game with `?lang=en` or `?lang=ru`. The preference belongs to the browser and both languages use the same saved world. [Localization specification](openspec/changes/localization/specs/web-platform/spec.md)

## Status

The campaign begins in Orakulovo, with a guild, parties of up to three, trading, a smithy, and a dungeon with fog of war and four bosses. The hero can take a local quest at the ferry crossing or quarry, rest at the Crooked Nail, recover at the hospital after a defeat, and pray at the Temple of the Quiet Candle. The HUD shows divine trust alongside prana. Select the portrait to see equipment, inventory, skills, and companions. [MVP rules](openspec/changes/hero-remote-mvp/mvp-rules.md)

The specifications live in the active `hero-remote-mvp` change. Both provider adapters have been tested with live requests. Comparing behavior and cost over a full in-game hour remains a separate experiment. [Local campaign acceptance](openspec/changes/hero-remote-mvp/local-acceptance.md)

## Run the local simulation

Run from the project root with Python 3.11 or later. These commands require no extra dependencies.

```sh
python3 -m hero_remote --demo --seed 42
python3 -m hero_remote --seed 42
python3 -m hero_remote --seed 42 --json
python3 -m unittest discover -s tests
```

With `--demo`, the hero and opponent choose their own actions in a practice fight. Without it, the simulation runs 12 reference scenarios. Add `--json` for a detailed combat log or check results. Reuse the same seed to reproduce a run. These commands require no provider keys.

## Check provider adapters

```sh
python3 -m hero_remote.probe --provider jev
python3 -m hero_remote.probe --provider deepseek
```

The commands use fixture responses by default. Add `--live` to make a paid request for one decision. With `--provider auto`, the probe tries Jev first and falls back to DeepSeek after a technical error, within a total deadline of three seconds. Each run is capped at $0.01. The ledger uses the configured PostgreSQL database or the local `.bench/usage.sqlite3` file. Reservations remain open if the actual cost is unknown. DeepSeek estimates use the highest rate before discounts.

The local tactics policy executes combat decisions. In practice and familiar low-risk fights, it occasionally tries defending, using a potion, or retreating and records the result with the round. The character's training data stores damage, health, elapsed time, gold, and supplies separately from the journal.

## Working with OpenSpec

Run from the project root.
```sh
openspec status --change hero-remote-mvp
openspec validate hero-remote-mvp --strict --no-interactive
openspec show hero-remote-mvp
```
Use the OpenSpec apply and archive workflows after implementation and verification. Keep specification-only changes open.

Write specifications and documentation in English. Keep OpenSpec structural headings and normative keywords. See the design document for decisions, open questions, and tunable parameters. [OpenSpec configuration](openspec/config.yaml)

## Before selling the game

Verify the terms for Suno music, ImageGen portraits and icons, Meshy models, and Mixamo animations. Silero's `v5_6_ru` model is available under CC BY-NC-SA 4.0. Obtain a commercial license from Silero or disable its server voice in the commercial build.

Record the date and outcome for each `verify` entry in the asset register and the action taken for each `no` entry. Close these entries before selling the game. [Asset license register](LICENCES.md)

## Browser campaign

### Docker Compose staging environment

The simulation, HTTP API, and static files share one FastAPI/Uvicorn process on Python 3.14. A visible tab receives world snapshots over HTTP. HTML, CSS, and JavaScript render the interface, and the Godot 4.6.3 Compatibility web export renders the 3D scene. The app connects to PostgreSQL 16 over the internal Compose network via `psycopg`. The `postgres_data` volume retains saves and balance settings when containers are recreated.

Install Godot 4.6.3 and the matching official web export templates on the build machine. Run `./tools/export_web.sh` to export into `.bench/godot`. Docker copies that export into the application image.

Docker builds the painted portraits from the source sheets and includes them in the application image. To generate them for a local run outside Docker, install Node.js, FFmpeg, and `cwebp`, then run `node tools/build_catalog_portraits.mjs`. [Source portrait sheets](openspec/changes/hero-remote-mvp/references/visual/catalog-portraits/README.md)

```sh
./tools/export_web.sh
mkdir -p -m 700 .keys/compose
(set -C; openssl rand -hex 24 > .keys/compose/postgres)
(set -C; openssl rand -hex 24 > .keys/compose/admin)
chmod 644 .keys/compose/postgres .keys/compose/admin
docker compose -p hero-remote-stage up -d --build --wait
```

Create the secrets during the first setup. The `.keys/compose` directory uses mode 0700. Compose exposes the files as readable secrets to unprivileged container users.

The default port for a self-hosted development instance is `8876`. Change it with `HERO_REMOTE_PORT`. Check database connectivity with `/health`. When updating, re-export Godot if the scene changed, then restart with Compose and `--build`. Run a single application instance for this volume.

The standard Compose configuration disables decision and dialogue providers. To enable Silero speech synthesis, prepare the model as described below and run the following command.

```sh
docker compose -p hero-remote-stage -f compose.yaml -f compose.speech.yaml up -d --build --wait
```

### HTTPS on staging

The local staging address is `https://hero-remote.test`. Add `127.0.0.1 hero-remote.test` to `/etc/hosts` and start the HTTPS configuration.

```sh
docker compose -p hero-remote-stage -f compose.yaml -f compose.speech.yaml -f compose.https.yaml up -d --build --wait
docker compose -p hero-remote-stage -f compose.yaml -f compose.speech.yaml -f compose.https.yaml cp caddy:/data/caddy/pki/authorities/local/root.crt .bench/hero-remote-root.crt
```

Add `compose.ai.yaml` to the same Compose file list to test Jev and DeepSeek. Compose mounts the existing `.keys/jev.ai` and `.keys/deepseek.api` files as secrets. Jev lessons use a $0.50 daily budget. DeepSeek narration uses a $10 budget. PostgreSQL stores campaign saves and staging expenses.

```sh
docker compose -p hero-remote-stage -f compose.yaml -f compose.speech.yaml -f compose.https.yaml -f compose.ai.yaml up -d --build --wait
```

In `local` mode, Caddy issues a certificate from its local CA. To open the site in a browser, add the root certificate exported above to the machine's trust store. Ports 80 and 443 bind to loopback by default. The browser selects a saved world using the cookie for the domain.

To update an existing HTTPS staging deployment, re-export Godot and rebuild only the application container. PostgreSQL and Caddy continue running in the same Compose project.

```sh
./tools/export_web.sh
docker compose -p hero-remote-stage -f compose.yaml -f compose.speech.yaml -f compose.https.yaml up -d --build --no-deps --wait app
curl --cacert .bench/hero-remote-root.crt -fsS https://hero-remote.test/api/version
curl --cacert .bench/hero-remote-root.crt -fsS https://hero-remote.test/api/view
```

`/api/version` reports the version in the running container. `/api/view` reports the scene URL for that version and whether server speech is available. Port 8766 belongs to the standalone Python setup.

To let Caddy obtain and renew a Let's Encrypt certificate, set `HERO_REMOTE_TLS_ISSUER=letsencrypt`, `HERO_REMOTE_DOMAIN` to the public DNS name, and `HERO_REMOTE_HTTPS_BIND=0.0.0.0`. Point DNS at the server and allow incoming traffic on ports 80 and 443. Caddy stores certificates in the `caddy_data` volume.

### Admin console

Sign in as `admin` with the password stored in `.keys/compose/admin`. For a standalone server, set `HERO_REMOTE_ADMIN_PASSWORD_FILE` or `HERO_REMOTE_ADMIN_PASSWORD`. Open `/admin` on the instance you administer.

The console shows shared-world activity, current simulation alerts, character details, and confirmed AI costs and recorded tokens over the last 30 days in UTC. The economy report groups saved player-wallet movements by day and source from the start of tracking. It excludes demo worlds. Wallet movements include transfers such as trades and stakes. The price index tracks a fixed basket of base prices for a potion, gear repair, a piece of equipment, and tavern rest. The first recorded basket costs 100 index points.

The action log keeps balance changes, fortress demo launches, and save deletions. To roll back a balance change, open its entry, review the changes relative to the current balance, and confirm. The rollback adds a new entry. Deleting a hero removes the associated save. Gold history and AI usage history remain available.

To inspect the fortress on a separate staging instance, run the app with `HERO_REMOTE_DEMO_WORLDS=1`. Select a newly created hero in the admin console, choose the Fortress Demo action, and confirm using the full ID in the list. The hero moves to a separate demo world, gets the key, and starts at the gate. Use the usual delete action to remove the demo hero afterward.

The console controls starting gold, the retreat threshold, the healing cooldown, the price and duration of rest, rewards for the main quest and first boss victory, and the chance of equipment dropping from a regular enemy. Updated settings apply at the next eligible action in each world. Starting gold applies when creating a hero. Existing timers and granted rewards retain their values.

Use the trial in the balance panel to compare draft and published settings on a new hero or a copy of a selected hero and the shared NPC roster. Both runs use the same simulation duration. The trial omits other player characters and saves no changes to the live world.

In the fitting tool, select a character, an in-game pose, and any gear from the catalog. Drag items and use the numeric controls to adjust their position, rotation, scale about the garment center, grip points, and body proportions. Adjustments apply to every character of that gender. Save writes `hero_remote/equipment_fit.json`, which ships in the application image. An empty file uses the default fit. The game reads the saved data at page load. The staging container cannot write into the checkout, so download the file from it and add it to the repository. Override the path with `HERO_REMOTE_FIT_FILE`. Open `/admin/fitting` on that instance.

### Migrate saves from SQLite

Stop the source server to freeze its state. Use SQLite's backup command, which accounts for the write-ahead log. The former staging database is `.bench/worlds-stage-8876.sqlite3`. The standalone server uses `.bench/worlds.sqlite3` by default.

```sh
sqlite3 .bench/worlds-stage-8876.sqlite3 '.backup .bench/worlds-stage-migration.sqlite3'
sqlite3 .bench/worlds-stage-migration.sqlite3 'PRAGMA journal_mode=DELETE;'
docker compose -p hero-remote-stage stop app
docker compose -p hero-remote-stage up -d --wait db
docker compose -p hero-remote-stage build app
docker compose -p hero-remote-stage run --rm --no-deps -T \
  -v "$PWD/.bench/worlds-stage-migration.sqlite3:/migration.sqlite3:ro" \
  app python -m tools.migrate_worlds /migration.sqlite3
docker compose -p hero-remote-stage up -d --wait
```

Migration retains owner IDs, revisions, world state, and any settings in the source. Reimporting the same file skips identical rows. A conflicting row for the same owner rolls back the entire import. Reopen the game at the original address so the browser sends the saved owner cookie.

### Reset staging worlds after a catalog change

After stopping the app, `python -m tools.wipe_worlds /backup/worlds.sqlite3` reads the PostgreSQL connection from Compose, verifies a backup of worlds and balance settings, deletes the worlds in one transaction, and reports the number of rows. Choose a new backup path in a writable directory. For a separate SQLite instance, pass the source database path with `--sqlite`.

To roll back, deploy the previous image with its matching backup. Balance settings, provider usage records, and certificates remain in their respective staging stores.

### Run from Python

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m uvicorn hero_remote.game_server:app --host 127.0.0.1 --port 8766
```

The hero and mercenaries continue acting while the server is running, even after the browser closes. On restart, compatible worlds resume from their saved ticks. This setup stores worlds in `.bench/worlds.sqlite3` by default. For PostgreSQL 16, install `requirements-postgres.txt` and set `HERO_REMOTE_POSTGRES_DSN`.

Install the official Godot 4.6.3 Compatibility web templates and run `./tools/export_web.sh` before starting the server. If the export is unavailable, the browser displays a top-down map. To hear audio, turn sound on in Settings.

The Dialogue slider controls speech volume separately from music and effects. The hero waits for a line to finish. When speech is off or unavailable, the text length determines the delay.

Short sounds mark actions, loot, quests, combat, and divine signs. Effects play more quietly during speech. The `tools/vendor_effects.py` script collects effects from CC0 libraries. The generated tavern ambience is in `godot/assets/tavern_loop.wav` and its settings are in `tools/build_audio_assets.py`. [Sound sources](LICENCES.md)

For server speech, install the extra dependencies and download the Russian Silero model `v5_6_ru`. It runs on the server CPU without an API key. The hero, NPCs, and mercenaries have individual voice, pace, pitch, and pause profiles. DeepSeek receives the speaker's traits and the scene's mood and writes short spoken lines. The server adds SSML, stress markers (`+` before a stressed vowel), and expressive emphasis (`**word**`). It encodes the line as Opus. The client ducks music and effects during speech.

```sh
mkdir -p .bench/voices
# Download https://models.silero.ai/models/tts/ru/v5_6_ru.pt (see snakers4/silero-models)

# to .bench/voices/v5_6_ru.pt

```

Restart the server and turn sound on in the game. The browser can use Russian system voices when Silero is unavailable. Translated English dialogue can use an English system voice. The Silero `v5_6_ru` model is available under CC BY-NC-SA 4.0. [Silero v5.6 license](https://github.com/snakers4/silero-models/blob/9190f49/LICENSE)

`python3 -m hero_remote.experiment` compares local tactics in practice fights. `python3 -m hero_remote.behavior_probe` rehearses paired comparisons with two providers, two instruction languages, and two option orders. The campaign uses the local policy by default. The experiment's `--live` option enables paid requests within the total `--cap`.

The hero, mercenaries, and named NPCs have individual traits, life priorities, sociability, caution, memories, and relationships. Fighting and talking together change relationships. The local policy uses them when choosing companions, responding to recruitment, and making decisions in town. Personality and memory persist with the world.

Set `HERO_REMOTE_NARRATIVE_BUDGET_USD` to enable DeepSeek narration. For conversations and journal reactions, DeepSeek receives the facts of the scene, the speaker's traits and state, the relationship to the listener, and up to three relevant memories. It writes a short line in the background. The hero and mercenaries comment on individual journal events, and ongoing conversations can receive another line. The key lives in `.keys/deepseek.api`.

Set `HERO_REMOTE_JEV_TEACHER_BUDGET_USD` to enable Jev lessons. Every 18 active minutes per character, the server sends several completed episodes in one request. Validated labels supplement training on game outcomes. The lesson budget resets at midnight UTC.

`HERO_REMOTE_JEV_IMPULSE_BUDGET_USD` sets a separate daily Jev budget for Look Around, Inspect, and Unwind. The action waits up to three seconds. If Jev is unavailable or slow, the hero uses the local policy. Hunt always resolves locally.

The guild and named local NPCs choose quests for heroes and independent adventurers based on level and available targets. Characters accept quests within three levels of their own. An accepted quest keeps its level until turn-in. Local quest givers alternate and offer a different quest after turn-in when possible.

Between expeditions, the hero may choose a pastime. The forest, stream, and quarry offer hunting and loot. The hero can order ale for two gold at the tavern or stay to talk at the guild. Recent activities and the hero's traits affect how often these scenes recur.

The shared ledger records confirmed costs and outstanding reservations. It stops new calls at 95% of the provider limit, including the estimated next call ($4.75 for Jev and $9.50 for DeepSeek). Hourly and daily limits still apply. Staging uses PostgreSQL and the standalone server uses `.bench/usage.sqlite3`. When the API is unavailable or a budget is exhausted, the game uses local decisions and authored lines. The following command sets a separate five-cent budget for each provider.

```sh
HERO_REMOTE_JEV_TEACHER_BUDGET_USD=0.05 HERO_REMOTE_NARRATIVE_BUDGET_USD=0.05 \
  .venv/bin/python -m uvicorn hero_remote.game_server:app --host 127.0.0.1 --port 8766
```


Player heroes meet on the shared surface. Each has an owner, memory, network, and progress. The adventurer roster and encounter occupancy are shared. Nearby heroes can talk or agree to an expedition. Dungeons have separate instances. To submit an invitation, send `POST /api/world/expedition` with the other hero's public ID from `shared_actors` in `partner_id`.

Use these commands to verify learning and rehearse allowed actions.

```sh
python3 tools/character_learning_bench.py --legacy-rev 29899bc --verify-replay --require-learning
python3 tools/character_learning_bench.py --rehearse
```

`HERO_REMOTE_CHARACTER_LEARNING=0` disables learning and lessons while continuing to record episodes. `HERO_REMOTE_LEARNING_EXPLORE=0` disables random exploration. The protected `/api/admin/learning` endpoint reports active seconds, accepted labels, failures, and Jev requests.
