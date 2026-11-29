"""Воспроизводимый A/B кампании и изолированный пилот учителя Jev."""

import argparse
from collections import Counter
from concurrent.futures import Future
from dataclasses import asdict
from decimal import Decimal
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
PILOT_LIMIT = Decimal("0.50")
PILOT_RUN = "character-learning-pilot"
OUTCOMES = {
    "victory": "hero_victories", "defeat": "hero_defeats",
    "quest_reward": "hero_contracts", "local_quest_reward": "hero_contracts",
    "adventurer_solo_victory": "solo_victories", "adventurer_solo_defeat": "solo_defeats",
    "adventurer_solo_reward": "solo_contracts",
}


def _digest(value):
    return sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def _decisions(campaign):
    for actor_id, branch in [("hero", campaign), *sorted(campaign.solo_worlds.items())]:
        yield actor_id, [[event.tick, event.actor_id, event.details["situation"],
                          event.details["action"], event.details["reason_code"]]
                         for event in branch.world.events if event.kind == "decision"]


def _advance(campaign, seconds, *, before_tick=None, warmup=None):
    from hero_remote.world import TICK_SECONDS

    cold_digest = None
    cold_seconds = min(seconds, warmup - TICK_SECONDS) if warmup is not None else None
    for tick in range(1, round(seconds / TICK_SECONDS) + 1):
        now = tick * TICK_SECONDS
        if before_tick is not None:
            before_tick(now)
        campaign.advance(now)
        if now == cold_seconds:
            cold_digest = _digest(list(_decisions(campaign)))
    return cold_digest


def _metrics(campaign):
    counts = dict.fromkeys(OUTCOMES.values(), 0)
    for event in campaign.world.events:
        if (event.kind == "victory" and event.details.get("rewards_suppressed")
                and event.details.get("enemy", "").startswith("training-")):
            continue
        if outcome := OUTCOMES.get(event.kind):
            counts[outcome] += 1
    hero = campaign.world.hero
    return {**counts, "hero_hp": hero.hp, "hero_gold": hero.gold, "hero_level": hero.level,
            "hero_trips": hero.trips, "world_ticks": campaign.world.tick,
            "decision_digest": _digest(list(_decisions(campaign))),
            "trimmed_world_events": campaign.world.event_offset}


class ImmediateLessons:
    def __init__(self, teacher, *, only_actor=None, max_requests=None):
        self.teacher = teacher
        self.only_actor = only_actor
        self.max_requests = max_requests
        self.results = []

    def __call__(self, world_id, actor_id, episodes):
        if ((self.only_actor is not None and actor_id != self.only_actor)
                or (self.max_requests is not None and len(self.results) >= self.max_requests)):
            return None
        result = self.teacher.teach(world_id, actor_id, episodes)
        self.results.append((actor_id, episodes, result))
        future = Future()
        future.set_result(result)
        return future


def _learning(seed, seconds, enabled, lessons=None):
    from hero_remote.campaign import Campaign
    from hero_remote.learning import EPSILON, WARMUP_SECONDS
    from hero_remote.store import dump_campaign

    campaign = Campaign(seed)
    campaign.learning.enabled = enabled
    campaign.learning.epsilon = EPSILON if enabled else 0.
    campaign.learning.world_id = f"learning-bench-{seed}"
    campaign.learning.submit = lessons
    cold = _advance(campaign, seconds, warmup=WARMUP_SECONDS)
    actors = campaign.learning.characters
    actions = Counter()
    for state in actors.values():
        actions.update(row["action"] for row in state.rows.values() if row["source"] == "exploration")
    telemetry = Counter()
    for state in actors.values():
        telemetry.update(state.telemetry)
    saved = dump_campaign(campaign)
    encoded = {"ensure_ascii": False, "separators": (",", ":")}
    saved_bytes = len(json.dumps(saved, **encoded).encode())
    corpus_bytes = len(json.dumps(saved["learning"], **encoded).encode())
    decisions = telemetry["student_available"]
    changed = telemetry["student_changed"]
    actors_report = {
        actor_id: {"active_seconds": state.seconds, "recorded": state.sequence,
                   "retained": len(state.rows), "telemetry": state.telemetry,
                   "model_digest": _digest(state.model.to_dict()) if state.model is not None else None}
        for actor_id, state in sorted(actors.items())
    }
    return {**_metrics(campaign), "cold_decision_digest": cold,
            "exploration_actions_retained": dict(actions), "actors": actors_report,
            "student_decisions": decisions, "student_changed": changed,
            "student_changed_share": changed / decisions if decisions else 0.,
            "student_comparable": telemetry["student_comparable"],
            "probe_opportunities": telemetry["probe_opportunities"], "probes": telemetry["exploration"],
            "saved_world_bytes": saved_bytes, "learning_bytes": corpus_bytes}


def _legacy(seed, seconds):
    from hero_remote.behavior import BehaviorChoices
    from hero_remote.campaign import Campaign
    from hero_remote.probe import RATES
    from hero_remote.providers import JevProvider, _encode
    from hero_remote.routing import Budget, DecisionRouter

    class OfflineProvider:
        def __init__(self, budget, *, exploratory=False):
            self.clock = 0.
            self.preferred = None
            self.counts = Counter()
            self.sequence = 0
            self.router = DecisionRouter(JevProvider("offline-fixture", transport=self.post), None,
                                         budget=budget, rates=RATES,
                                         monotonic=lambda: self.clock, wall_time=lambda: self.clock)
            self.exploratory = exploratory

        def post(self, url, key, payload, timeout):
            self.counts[payload["state"]["situation"]] += 1
            criteria = payload["questions"]["decision"]["criteria"]
            selected = self.preferred or next(iter(criteria))
            return {"model": JevProvider.model, "answers": {"decision": {
                "type": "choice", "choice": selected, "confidence": 1.}},
                "usage": {"input_tokens": len(_encode(payload)) // 3, "output_tokens": 16}}

        def try_submit(self, world_id, observation, deadline):
            self.sequence += 1
            future = Future()
            future.set_result(self.router.decide(observation, str(self.sequence),
                                                 world_id=world_id, deadline=deadline,
                                                 exploratory=self.exploratory))
            return future

    budget = Budget(PILOT_LIMIT)
    behavior = OfflineProvider(budget)
    combat = OfflineProvider(budget, exploratory=True)
    campaign = Campaign(seed)
    campaign.attach_behavior_provider(behavior, "legacy")
    campaign.attach_combat_provider(combat, "legacy")
    original_request = BehaviorChoices._request

    def request(choices, key, token, observation, deadline):
        # В исходной версии ключ паттерна оканчивается выбранным локально действием.
        behavior.preferred = json.loads(token[-1])[-1]
        return original_request(choices, key, token, observation, deadline)

    def set_clock(now):
        behavior.clock = combat.clock = now

    with patch.object(BehaviorChoices, "_request", request):
        _advance(campaign, seconds, before_tick=set_clock)
    calls = behavior.counts + combat.counts
    return {**_metrics(campaign), "offline_transport_requests": sum(calls.values()),
            "requests_by_situation": dict(calls), "live_requests": 0}


def _archived_legacy(revision, seeds, seconds):
    commit = subprocess.check_output(["git", "rev-parse", "--verify", "--end-of-options", revision + "^{commit}"],
                                     cwd=ROOT, text=True).strip()
    files = subprocess.check_output(["git", "ls-tree", "-r", "--name-only", commit, "hero_remote"],
                                    cwd=ROOT, text=True).splitlines()
    archive = subprocess.check_output(["git", "archive", commit, "--", *[f for f in files if f.endswith(".py")]],
                                      cwd=ROOT)
    with TemporaryDirectory(prefix="hero-legacy-") as path, tarfile.open(fileobj=BytesIO(archive)) as tree:
        tree.extractall(path, filter="data")
        output = subprocess.check_output([sys.executable, __file__, "--legacy-root", path,
                                          "--seconds", str(seconds), "--seeds", *map(str, seeds)], text=True)
    return {"commit": commit, "runs": json.loads(output)}


def _ab(seeds, seconds, *, legacy_revision=None, replay=False):
    from hero_remote.learning_teacher import ScriptedTeacher

    def scripted(seed):
        lessons = ImmediateLessons(ScriptedTeacher())
        result = _learning(seed, seconds, True, lessons)
        result["digest_lessons"] = len(lessons.results)
        result["labels"] = sum(len(lesson.labels) for _, _, lesson in lessons.results)
        return result

    prior = [_learning(seed, seconds, False) for seed in seeds]
    learning = [scripted(seed) for seed in seeds]
    totals_prior = {key: sum(row[key] for row in prior) for key in set(OUTCOMES.values())}
    totals_learning = {key: sum(row[key] for row in learning) for key in totals_prior}
    passed = all(totals_learning[key] <= before if key.endswith("_defeats") else totals_learning[key] >= before
                 for key, before in totals_prior.items() if not key.endswith("_victories"))
    report = {"seeds": seeds, "active_seconds_per_world": seconds, "live_requests": 0,
              "cold_start_decisions_equal": all(a["cold_decision_digest"] is not None and
                                                a["cold_decision_digest"] == b["cold_decision_digest"]
                                                for a, b in zip(prior, learning, strict=True)),
              "outcome_gate_passed": passed, "prior_totals": totals_prior, "learning_totals": totals_learning,
              "prior": prior, "learning": learning}
    report["learning_gate_passed"] = (any(row["student_changed"] for row in learning)
                                      and any(row["probes"] for row in learning))
    if replay:
        def replay_state(rows):
            return [{key: value for key, value in row.items() if key not in {"saved_world_bytes", "learning_bytes"}}
                    for row in rows]

        report["replay_equal"] = replay_state(learning) == replay_state([scripted(seed) for seed in seeds])
    if legacy_revision:
        legacy = report["legacy"] = _archived_legacy(legacy_revision, seeds, seconds)
        report["legacy_totals"] = {key: sum(row[key] for row in legacy["runs"]) for key in totals_prior}
        active_hours = len(seeds) * seconds / 3600
        old_calls = sum(row["offline_transport_requests"] for row in legacy["runs"])
        lessons = sum(row["digest_lessons"] for row in learning)
        report["legacy_requests_per_active_hour"] = old_calls / active_hours
        report["projected_jev_lessons_per_active_hour"] = lessons / active_hours
        report["projected_call_reduction"] = old_calls / lessons if lessons else None
    return report


def _pilot(seed, seconds, actor):
    from hero_remote.credentials import load_credential
    from hero_remote.ledger import SQLiteBudget
    from hero_remote.learning_teacher import JevTeacher
    from hero_remote.probe import RATES

    key = load_credential("jev")
    if key is None:
        raise ValueError("Отсутствует ключ Jev")
    budget = SQLiteBudget(PILOT_LIMIT, run_id=PILOT_RUN)
    lessons = ImmediateLessons(JevTeacher(key, budget=budget, rate=RATES["jev"]),
                               only_actor=actor, max_requests=1)
    metrics = _learning(seed, seconds, True, lessons)
    report = {"seed": seed, "actor": actor, "active_seconds": seconds, "budget_usd": str(PILOT_LIMIT),
              "accounted_run_usd": str(budget.total_usd), "metrics": metrics,
              "lessons": [{**asdict(result), "cost_usd": str(result.cost_usd), "episodes": len(episodes)}
                          for _, episodes, result in lessons.results]}
    return report, int(not any(result.labels for _, _, result in lessons.results))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", type=int, nargs="+")
    parser.add_argument("--seconds", type=int)
    parser.add_argument("--legacy-rev", help="ревизия с пошаговыми адаптерами Jev")
    parser.add_argument("--verify-replay", action="store_true")
    parser.add_argument("--require-learning", action="store_true")
    parser.add_argument("--rehearse", action="store_true", help="сравнить действия в независимых копиях учебной сцены")
    parser.add_argument("--live-jev", action="store_true", help="один платный урок на новом синтетическом мире")
    parser.add_argument("--actor", default="hero")
    parser.add_argument("--legacy-root", help=argparse.SUPPRESS)
    args = parser.parse_args()
    seeds = args.seeds or ([42] if args.live_jev else [1, 7, 42])
    seconds = args.seconds if args.seconds is not None else (1200 if args.live_jev else 3600)
    if seconds <= 0:
        parser.error("секунды должны быть положительными")
    sys.path.insert(0, args.legacy_root or str(ROOT))
    if args.legacy_root:
        report, exit_code = [_legacy(seed, seconds) for seed in seeds], 0
    elif args.rehearse:
        from hero_remote.learning_rehearsal import training_rehearsal

        report, exit_code = {"trials": training_rehearsal(seeds), "live_requests": 0}, 0
    elif args.live_jev:
        if len(seeds) != 1 or args.legacy_rev or args.verify_replay:
            parser.error("пилот принимает одно семя и запускается отдельно от A/B")
        try:
            report, exit_code = _pilot(seeds[0], seconds, args.actor)
        except ValueError as error:
            parser.error(str(error))
    else:
        report = _ab(seeds, seconds, legacy_revision=args.legacy_rev, replay=args.verify_replay)
        checks = ("learning_gate_passed", "outcome_gate_passed", "cold_start_decisions_equal")
        exit_code = int(args.verify_replay and not report["replay_equal"]
                        or args.require_learning and not all(report[key] for key in checks))
    print(json.dumps(report, ensure_ascii=False, sort_keys=True, indent=2))
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
