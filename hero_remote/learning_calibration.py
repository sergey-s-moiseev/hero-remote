"""Офлайн-калибровка линейных оценок по журналу или корпусу решений."""
from __future__ import annotations

import argparse
import json
import math
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

from .decisions import ACTION_CATALOG
from .learning import FEATURE_NAMES, FEATURE_VERSION, PRIOR_VERSION, reward
from .learning_student import np
from .world import TICK_SECONDS


CALIBRATION_VERSION = 1
LEGACY_FEATURES = ("bias", "hp/200", "enemy_hp/200", "potion_available", "flee_available")


@dataclass(frozen=True)
class Record:
    episode: str
    tick: int
    situation: str
    features: dict[str, list[float]]
    action: str
    prior: str | None
    outcome: float


def _legacy_records(snapshot, actor_id):
    decisions = Counter()
    observations, resolutions = {}, {}
    pending = None
    for event in snapshot["events"]:
        if event["actor_id"] != actor_id:
            continue
        details = event["details"]
        if event["kind"] == "decision":
            situation = details.get("situation", "unknown")
            decisions[situation] += 1
            if situation == "combat":
                pending = details.get("action"), event["tick"]
        elif event["kind"] == "round_resolved" and pending is not None:
            key = details["encounter_id"], details["round_id"]
            if details["choices"].get(actor_id) == pending[0]:
                resolutions[key] = (pending, event)
            pending = None
        elif event["kind"] == "combat_observation":
            key = details["encounter"], details["round"]
            observations[key] = details

    actions = sorted({action for obs in observations.values() for action in obs["options"]
                      if action in ACTION_CATALOG})
    # Отдельные коэффициенты каждого действия. Доступность действий входит
    # в признаки, а фактически выбранное действие используется только как метка.
    names = tuple(f"{action}:{feature}" for action in actions for feature in LEGACY_FEATURES)
    rows = []
    for key, ((chosen, tick), resolved) in sorted(resolutions.items(), key=lambda pair: pair[1][0][1]):
        obs = observations.get(key)
        if obs is None or chosen not in obs["options"] or set(obs["options"]) - set(actions):
            continue
        available = (1., obs["hp"] / 200, obs["enemy_hp"] / 200,
                     float("potion" in obs["options"]), float("flee" in obs["options"]))
        features = {
            candidate: [value if action == candidate else 0. for action in actions for value in available]
            for candidate in sorted(obs["options"])
        }
        damage = resolved["details"]["damage"]
        outcome = reward({
            "hp": -damage.get(actor_id, 0),
            "damage_dealt": sum(amount for target, amount in damage.items() if target != actor_id),
            "seconds": (resolved["tick"] - tick) * TICK_SECONDS,
            "escaped": float(actor_id in resolved["details"]["escaped"]),
        })
        rows.append(Record(str(key[0]), tick, "combat", features, chosen, None, outcome))
    return names, rows, {
        "source": "legacy_journal",
        "world": snapshot.get("name"),
        "revision": snapshot.get("revision"),
        "decisions_by_situation": dict(decisions),
        "combat_observations": len(observations),
        "outcome_target": "round_damage_exchange_and_time",
    }


def _recorded_records(snapshot, actor_id):
    state = snapshot.get("state", snapshot)
    world_rows = state.get("learning", state)
    actor = world_rows.get(actor_id, {})
    rows = []
    for row in actor.get("rows", ()):
        if (row.get("feature_version") != FEATURE_VERSION or row.get("prior_version") != PRIOR_VERSION
                or row.get("outcome") is None):
            continue
        features = row["features"]
        if (row["action"] not in features or row["prior_action"] not in features
                or any(action not in ACTION_CATALOG or len(vector) != len(FEATURE_NAMES)
                       or not all(map(math.isfinite, vector)) for action, vector in features.items())):
            continue
        rows.append(Record(str(row["episode_id"]), row["tick"], row["situation"], features,
                           row["action"], row["prior_action"], reward(row["outcome"])))
    return FEATURE_NAMES, rows, {
        "source": "versioned_corpus", "feature_version": FEATURE_VERSION, "outcome_target": "reward",
        "decisions_by_situation": dict(Counter(row.situation for row in rows)),
    }


def _fit(matrix, targets):
    # Ridge-регрессия с фиксированным числом шагов и без многопоточного BLAS.
    weights = np.zeros(matrix.shape[1])
    gram = np.einsum("ni,nj->ij", matrix, matrix, optimize=False) / len(matrix)
    gram += np.eye(matrix.shape[1]) * 0.002
    rhs = np.einsum("ni,n->i", matrix, targets, optimize=False) / len(matrix)
    step = 1 / np.trace(gram)
    for _ in range(1024):
        weights += step * (rhs - np.einsum("ij,j->i", gram, weights, optimize=False))
    return weights


def _predictions(rows, weights):
    return np.einsum("ni,i->n", np.asarray(rows), weights, optimize=False)


def _models(train, holdout, names):
    labeled = [(vector, float(action == row.action)) for row in train
               for action, vector in sorted(row.features.items())]
    vectors, labels = zip(*labeled)
    imitation = _fit(np.asarray(vectors), np.asarray(labels))
    matched = 0
    for row in holdout:
        candidates = sorted(row.features)
        predicted = _predictions([row.features[action] for action in candidates], imitation)
        _, choice = max(zip(predicted, candidates))
        matched += choice == row.action

    actual = np.array([row.outcome for row in train])
    outcome = _fit(np.asarray([row.features[row.action] for row in train]), actual)
    known_actions = {row.action for row in train}
    supported = [row for row in holdout if row.action in known_actions]
    outcome_stats = {"supported_holdout": len(supported)}
    if supported:
        predicted = _predictions([row.features[row.action] for row in supported], outcome)
        expected = np.array([row.outcome for row in supported])
        outcome_stats.update({
            "rmse": float(np.mean((expected - predicted) ** 2) ** 0.5),
            "constant_train_mean_rmse": float(np.mean((expected - actual.mean()) ** 2) ** 0.5),
        })
    reference = [row for row in holdout if row.prior is not None]
    imitation_stats = {
        "holdout_correct": matched, "holdout_accuracy": matched / len(holdout),
        "coefficients": dict(zip(names, imitation.tolist())),
    }
    if reference:
        imitation_stats["prior_holdout_accuracy"] = sum(row.prior == row.action for row in reference) / len(reference)
    return {"imitation": imitation_stats,
            "outcome": {**outcome_stats, "coefficients": dict(zip(names, outcome.tolist()))}}


def calibrate(snapshot, actor_id="hero", situation=None):
    if np is None:
        raise RuntimeError("Для калибровки требуется NumPy")
    names, rows, provenance = (_legacy_records(snapshot, actor_id) if "events" in snapshot
                               else _recorded_records(snapshot, actor_id))
    if situation is not None:
        rows = [row for row in rows if row.situation == situation]
        provenance["decisions_by_situation"] = {
            situation: provenance["decisions_by_situation"].get(situation, 0),
        }
    rows.sort(key=lambda row: (row.tick, row.episode))
    menus = defaultdict(Counter)
    for row in rows:
        menus[(row.situation, tuple(sorted(row.features)))][row.action] += 1
    coverage = [
        {"situation": situation, "options": list(actions), "played": dict(played),
         "untested": sorted(set(actions) - played.keys()), "degenerate": len(actions) > 1 and len(played) == 1}
        for (situation, actions), played in sorted(menus.items())
    ]
    episodes = tuple(dict.fromkeys(row.episode for row in rows))
    split = max(1, int(len(episodes) * .8))
    training = set(episodes[:split])
    train = [row for row in rows if row.episode in training]
    holdout = [row for row in rows if row.episode not in training]
    return {
        "calibration_version": CALIBRATION_VERSION, "prior_version": PRIOR_VERSION,
        "actor_id": actor_id, "selected_situation": situation, **provenance, "usable_decisions": len(rows),
        "uncalibrated_decisions": sum(provenance["decisions_by_situation"].values()) - len(rows),
        "train_decisions": len(train), "holdout_decisions": len(holdout), "coverage": coverage,
        **(_models(train, holdout, names) if train and holdout else {}),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path)
    parser.add_argument("--actor", default="hero")
    parser.add_argument("--situation", help="калибровать только указанную ситуацию")
    args = parser.parse_args()
    result = calibrate(json.loads(args.snapshot.read_text(encoding="utf-8")), args.actor, args.situation)
    print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False))
    return int("imitation" not in result)


if __name__ == "__main__":
    raise SystemExit(main())
