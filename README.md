# The Wayward

[Official site · wayward.moses-team.ru](https://wayward.moses-team.ru/) · [License](LICENSE)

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

## What is in this repository

- `hero_remote/` contains the Python simulation, FastAPI service, and browser interface.
- `godot/` contains the Godot client source. `tools/` contains developer and asset build tools.
- `tests/` contains simulation and service tests. `openspec/` contains project specifications.

This source release runs the headless simulation, its API, and the illustrated landing page. It does not bundle the playable 3D export or the full production asset library. The complete 3D build and asset integration tests require additional models, textures, animations, and audio. Music, reusable Mixamo animation data, the server voice model, and internal production references are outside this publication. Some specification links refer to those separate production inputs.

## Run locally

Use Python 3.14 and run from the repository root. The demo and local service do not need paid API credentials.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m hero_remote --demo --seed 42
python -m uvicorn hero_remote.game_server:app --host 127.0.0.1 --port 8876
```

The self-hosted service serves the landing page at `/` and API documentation at `/docs`. It uses SQLite by default.

For a smoke test that does not require Godot exports or the production art library, run:

```sh
PYTHONPATH=tests python -m unittest test_cli test_server.LandingTests test_god_onboarding test_admin_overview
```

## License

[The Wayward Noncommercial License 1.1](LICENSE) is available in English and Russian. It permits noncommercial use, modification, and forks. Sergei Moiseev reserves commercial rights to the project and its adaptations. Sharing or submitting covered changes grants him permission to reuse and commercially exploit them under the license terms.

Third-party materials have their own terms. This release includes [PT Serif under the SIL Open Font License](hero_remote/static/fonts/OFL-PTSerif.txt) and sound effects documented in the [asset license register](LICENCES.md).
