#!/usr/bin/env python3
"""Replay eight campaigns with either the old personal or the new shared auction."""

import argparse
import ast
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
from statistics import mean
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from hero_remote import campaign as game
from hero_remote.progression import next_level_xp
from hero_remote.world import DAY_CYCLE_TICKS, TICK_SECONDS


BASELINE = "e77117238e926d2254d2f971a2a2f081c6034d82"
SEEDS = (2, 7, 11, 19, 42, 43, 57, 82)
ROOT = Path(__file__).resolve().parents[1]


def old_market_methods():
    source = subprocess.check_output(["git", "show", f"{BASELINE}:hero_remote/campaign.py"],
                                     cwd=ROOT, text=True)
    definitions = ast.parse(source).body
    campaign = next(row for row in definitions if isinstance(row, ast.ClassDef) and row.name == "Campaign")
    names = {"_run_auction", "_trade", "_unload_pack", "_town"}
    methods = [row for row in campaign.body if isinstance(row, ast.FunctionDef) and row.name in names]
    exports = {}
    exec(compile(ast.Module(body=methods, type_ignores=[]), "baseline-auction", "exec"), vars(game), exports)
    return exports


class PersonalAuctionCampaign(game.Campaign):
    baseline_market = None

    def __init__(self, *args, **kwargs):
        if PersonalAuctionCampaign.baseline_market is None:
            PersonalAuctionCampaign.baseline_market = old_market_methods()
        super().__init__(*args, **kwargs)

    def _run_auction(self, *, item=None, limit=None):
        if item or self.location != "market":
            return False
        self.baseline_market["_run_auction"](self)
        if self.auction:
            self.auction["id"] = -1
        return self.auction is not None

    def _advance_market_auction(self):
        if self.auction and self.location == "market":
            self._run_auction()

    def _town(self):
        self.baseline_market["_town"](self)

    def _trade(self):
        return self.baseline_market["_trade"](self)

    def _unload_pack(self):
        return self.baseline_market["_unload_pack"](self)


def replay(job):
    mode, seed, ticks = job
    campaign = (PersonalAuctionCampaign if mode == "before" else game.Campaign)(seed)
    gold = campaign.world.hero.gold
    total_income = sales = sale_gold = 0
    for tick in range(1, ticks + 1):
        previous = campaign.world.event_offset + len(campaign.world.events)
        campaign.advance(tick * TICK_SECONDS)
        total_income += max(0, campaign.world.hero.gold - gold)
        gold = campaign.world.hero.gold
        for event in campaign.world.events[max(0, previous - campaign.world.event_offset):]:
            if event.kind == "auction_sold":
                sales += 1
                sale_gold += event.details["gold"]
    hero = campaign.world.hero
    experience = hero.xp + sum(next_level_xp(level) for level in range(1, hero.level))
    return {"mode": mode, "seed": seed, "income": total_income, "experience": experience,
            "gold": gold, "sales": sales, "auction_gold": sale_gold,
            "fees": campaign.market_auction.fee_gold, "trips": hero.trips}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ticks", type=int, default=DAY_CYCLE_TICKS * 4)
    parser.add_argument("--workers", type=int, default=2)
    args = parser.parse_args()
    jobs = [(mode, seed, args.ticks) for mode in ("before", "after") for seed in SEEDS]
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        results = list(pool.map(replay, jobs))
    columns = ("income", "experience", "gold", "sales", "auction_gold", "fees", "trips")
    averages = {mode: {key: mean(row[key] for row in results if row["mode"] == mode) for key in columns}
                for mode in ("before", "after")}
    deltas = {key: round(100 * (averages["after"][key] / averages["before"][key] - 1), 2)
              for key in columns if averages["before"][key]}
    print(json.dumps({"baseline": BASELINE, "ticks": args.ticks, "seeds": SEEDS,
                      "averages": averages, "delta_percent": deltas, "runs": results}, indent=2))


if __name__ == "__main__":
    main()
