"""Одно решение учебного боя через выбранный маршрут DecisionProvider."""
import argparse
from dataclasses import asdict
from decimal import Decimal
import json
import sys
from uuid import uuid4

from .credentials import load_credentials
from .decisions import Mind, choose
from .providers import PROMPT_VERSION, DeepSeekProvider, JevProvider
from .routing import Budget, DecisionRouter, Rate
from .world import World


RUN_LIMIT = Decimal("0.01")
# Верхние тарифы за миллион токенов из mvp-rules.md от 2026-11-27.
RATES = {"jev": Rate("0.042", "0"), "deepseek": Rate("0.30", "1.20")}
PROVIDERS = {"jev": JevProvider, "deepseek": DeepSeekProvider}


def rehearsal_transport(name, choice):
    """Подставляет контрольный HTTP-ответ вместо обращения к провайдеру."""
    if name == "jev":
        response = {"model": "jev-offline-fixture",
                    "answers": {"decision": {"type": "choice", "choice": choice.action_id,
                                              "confidence": 0.9}},
                    "usage": {"input_tokens": 480, "output_tokens": 4}}
    else:
        content = {key: value for key, value in asdict(choice).items() if value is not None}
        response = {"model": "deepseek-offline-fixture",
                    "choices": [{"finish_reason": "stop",
                                 "message": {"role": "assistant", "content": json.dumps(content)}}],
                    "usage": {"prompt_tokens": 480, "completion_tokens": 20}}
    return lambda url, api_key, payload, timeout: response


def run_probe(*, seed=42, provider="auto", live=False):
    selected = tuple(PROVIDERS) if provider == "auto" else (provider,)
    world = World(seed)
    world.start_combat()
    facts = world.combat_facts("hero")
    observation = Mind.from_seed("hero", seed).observe(
        "combat", "survive", facts, world.combat_options("hero"), (facts["enemy_kind"],)
    )
    if live:
        from .ledger import configured_probe_budget

        credentials = load_credentials()
        missing = [name for name in selected if name not in credentials]
        if missing:
            raise ValueError("Отсутствует ключ для " + ", ".join(missing))
        adapters = {name: PROVIDERS[name](credentials[name]) for name in selected}
        budget = configured_probe_budget(RUN_LIMIT)
    else:
        choice = choose(observation)
        adapters = {name: PROVIDERS[name]("offline", transport=rehearsal_transport(name, choice))
                    for name in selected}
        budget = Budget(run_limit_usd=RUN_LIMIT)

    router = DecisionRouter(adapters.get("jev"), adapters.get("deepseek"), budget=budget, rates=RATES)
    decision_id = str(uuid4()) if live else f"rehearsal-{seed}"
    result = router.decide(observation, decision_id)
    return {
        "mode": "live" if live else "rehearsal",
        "seed": seed,
        "decision_id": decision_id,
        "role": "decision",
        "prompt_version": PROMPT_VERSION,
        "rules_version": "2026-11-27",
        "deadline_ms": 3000,
        "usd_per_million_tokens": {name: asdict(RATES[name]) for name in selected},
        "requested_provider": provider,
        "provider": result.provider,
        "available_actions": observation.actions,
        "decision": asdict(result.decision) if result.decision else None,
        "reason": result.reason,
        "attempts": [asdict(attempt) for attempt in result.attempts],
        "accounted_usd": str(budget.total_usd) if live else "0",
        "simulated_usage": not live,
        "run_limit_usd": str(RUN_LIMIT),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--provider", choices=("auto", *PROVIDERS), default="auto",
                        help="auto начинает с Jev и при доступном резерве обращается к DeepSeek")
    parser.add_argument("--live", action="store_true",
                        help="отправить реальный платный запрос с лимитом $0.01 на запуск")
    args = parser.parse_args(argv)
    try:
        report = run_probe(seed=args.seed, provider=args.provider, live=args.live)
    except ValueError as error:
        # Сообщения provider/transport обрабатывает маршрутизатор.
        print(f"Ошибка настройки стенда: {error}", file=sys.stderr)
        return 2
    print(json.dumps(report, ensure_ascii=False, indent=2, default=str))
    return int(report["decision"] is None)


if __name__ == "__main__":
    raise SystemExit(main())
