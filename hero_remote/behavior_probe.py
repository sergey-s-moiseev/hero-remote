"""Измеряет влияние языка инструкции и порядка вариантов на новых решениях."""
import argparse
from dataclasses import asdict, replace
from itertools import product
import json
from statistics import median
from uuid import uuid4

from .credentials import load_credentials
from .decisions import Mind, Traits, choose
from .probe import PROVIDERS, RATES, rehearsal_transport
from .routing import Budget, DecisionRouter


def observations(seed):
    cases = (
        ("risk", "combat", "survive", "bravery", {"hp": 20, "max_hp": 100,
         "enemy_hp": 30, "exit_available": True}, ("attack", "flee")),
        ("loot", "chest", "loot", "greed", {"hp": 100, "max_hp": 100},
         ("open_chest", "bypass")),
        ("explore", "route", "explore", "curiosity", {}, ("explore", "familiar_route")),
    )
    for label, situation, goal, trait, facts, options in cases:
        for strength in (10, 90):
            mind = Mind.from_seed("hero", seed)
            mind.traits = Traits(**{trait: strength})
            yield label, strength, mind.observe(situation, goal, facts, options)


def measure(seed, live=False, cap="0.02"):
    if live:
        from .ledger import configured_probe_budget
        budget = configured_probe_budget(cap)
        credentials = load_credentials()
        if set(PROVIDERS) - set(credentials):
            raise ValueError("Для сравнения нужны ключи Jev и DeepSeek")
    else:
        budget = Budget(cap)
        credentials = dict.fromkeys(PROVIDERS, "offline")
    rows = []
    for (case, strength, observation), language, reversed_order, name in product(
            observations(seed), ("ru", "en"), (False, True), PROVIDERS):
        if reversed_order:
            observation = replace(observation, actions=tuple(reversed(observation.actions)))
        kwargs = {"language": language}
        if not live:
            kwargs["transport"] = rehearsal_transport(name, choose(observation))
        adapter = PROVIDERS[name](credentials[name], **kwargs)
        router = DecisionRouter(adapter if name == "jev" else None, adapter if name == "deepseek" else None,
                                budget=budget, rates=RATES)
        result = router.decide(observation, str(uuid4()), world_id="behavior-probe")
        rows.append({"case": case, "trait_value": strength, "language": language,
                     "order": list(observation.actions), "provider": name,
                     "decision": result.decision.action_id if result.decision else None,
                     "reason": result.reason, "attempts": [asdict(attempt) for attempt in result.attempts]})
    summary = {}
    for name in PROVIDERS:
        subset = [row for row in rows if row["provider"] == name]
        samples = [attempt["elapsed_ms"] for row in subset for attempt in row["attempts"]
                   if attempt["status"] == "ok"]
        summary[name] = {"decisions": len(samples), "cases": len(subset),
                         "median_ms": round(median(samples), 2) if live and samples else None}
    return {"mode": "live" if live else "rehearsal", "seed": seed, "accounted_usd":
            str(budget.total_usd) if live else "0", "summary": summary, "rows": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--cap", default="0.02", help="общий лимит запуска в долларах")
    args = parser.parse_args()
    report = measure(args.seed, args.live, args.cap)
    print(json.dumps(report, ensure_ascii=False, indent=2, default=str))
    return int(any(row["decision"] is None for row in report["rows"]))


if __name__ == "__main__":
    raise SystemExit(main())
