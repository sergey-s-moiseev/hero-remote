# The Wayward

The Wayward is a browser game experiment created by **Sergei Moiseev** and inspired by tabletop fantasy parodies.

You create an adventurer, give them a past, and become their god. They choose their own quests, companions, and fights. You can send a sign now and then. Their journal records what happened next.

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

Open [the landing page](http://localhost:8876/) or [API documentation](http://localhost:8876/docs). The local service uses SQLite by default.

For a smoke test that does not require Godot exports or the production art library, run:

```sh
PYTHONPATH=tests python -m unittest test_cli test_server.LandingTests test_god_onboarding test_admin_overview
```

## License

[The Wayward Noncommercial License 1.1](LICENSE) is available in English and Russian. It permits noncommercial use, modification, and forks. Sergei Moiseev reserves commercial rights to the project and its adaptations. Sharing or submitting covered changes grants him permission to reuse and commercially exploit them under the license terms.

Third-party materials have their own terms. This release includes [PT Serif under the SIL Open Font License](hero_remote/static/fonts/OFL-PTSerif.txt) and sound effects documented in the [asset license register](LICENCES.md).
