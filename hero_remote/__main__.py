import argparse
import json
from dataclasses import asdict

from .demo import simulate_combat
from .scenarios import run_suite


COMBAT_ACTIONS = {
    "attack": "атакует", "defend": "защищается", "flee": "пытается сбежать",
    "potion": "пьёт зелье", "strike": "бьёт скалкой", "magic": "пробует магию",
    "distract": "отвлекает противника",
}


def main():
    parser = argparse.ArgumentParser(description="Контрольные ситуации Hero Remote")
    parser.add_argument("--seed", type=int, default=1, help="начальное состояние генератора")
    parser.add_argument("--json", action="store_true", help="вывести отчёт в формате JSON")
    parser.add_argument("--demo", action="store_true", help="показать журнал автономного боя")
    args = parser.parse_args()
    if args.demo:
        world, journal = simulate_combat(args.seed)
        if args.json:
            print(json.dumps({"seed": args.seed, "decisions": journal,
                              "events": [asdict(event) for event in world.events],
                              "finished": world.combat is None}, ensure_ascii=False, indent=2))
        else:
            for row in journal:
                actor = "Герой" if row["actor_id"] == "hero" else "Противник"
                print(f'Раунд {row["round"]} | {actor} ({row["hp"]} HP) '
                      f'{COMBAT_ACTIONS[row["action_id"]]}')
            for event in world.events:
                if event.kind == "victory":
                    print(f'Победа. Герой получает {event.details["xp"]} опыта.')
                elif event.kind == "defeat":
                    print("Герой потерпел поражение. Его отнесли в госпиталь.")
                elif event.kind == "round_resolved" and event.details["escaped"]:
                    escaped = ", ".join("герой" if actor == "hero" else "противник"
                                        for actor in event.details["escaped"])
                    print(f"Поле боя покинули: {escaped}.")
            print(f"Здоровье героя после прогона: {world.hero.hp}/{world.hero.max_hp}")
            if world.combat:
                print("Бой не завершился за 600 секунд симуляции.")
        return int(world.combat is not None)
    results = run_suite(seed=args.seed)
    if args.json:
        print(json.dumps({"seed": args.seed, "results": results}, ensure_ascii=False, indent=2))
    else:
        for row in results:
            status = "OK" if row["passed"] else "ОШИБКА"
            print(f'{status:>6}  {row["id"]}  {row["title"]}')
        print(f'Пройдено {sum(row["passed"] for row in results)} из {len(results)}, seed={args.seed}')
    return 0 if results and all(row["passed"] for row in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
