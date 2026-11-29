# SPDX-FileCopyrightText: Copyright (C) 2026 FALLEN-arch
# SPDX-License-Identifier: GPL-3.0-or-later

"""Headless balance simulator for Neural Miner: Depths.

Plays the real game core with a simple bot policy — manual clicks at a fixed
rate, greedy upgrade purchases, auto-mining, and prestige when the point gain
clears a threshold — and reports pacing milestones.

Usage:
    python tools/simulate.py [--runs 10] [--hours 48] [--clicks-per-sec 2.0]
                             [--prestige-threshold 10] [--seed 0]

Used to sanity-check economy curves before release; not part of the game.
"""

import argparse
import random
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from neural_miner.config import PRESTIGE_UPGRADES, UPGRADES
from neural_miner.core.state import GameState

DEPTH_MILESTONES = [100, 500, 1000, 2500, 5000, 10000]


def upgrade_cost(uid: str, level: int) -> int:
    upg = UPGRADES[uid]
    return int(upg["base_cost"] * (upg["cost_mult"] ** level))


def prestige_upgrade_cost(uid: str, level: int) -> int:
    """Flat costs in the current data model; future scaled costs hook in here."""
    return PRESTIGE_UPGRADES[uid]["cost"]


def run_game(seed: int, hours: float, clicks_per_sec: float, prestige_threshold: int, dt: float = 10.0):
    """Simulate with a coarse tick: auto-mining plus clicks aggregated per tick.

    Pacing milestones resolve to within ``dt`` seconds, which is plenty for
    balance work and keeps long-horizon runs fast.
    """
    state = GameState()
    rng = random.Random(seed)
    milestones: dict = dict.fromkeys(DEPTH_MILESTONES)
    milestones["first_prestige"] = None
    upgrades_bought = 0
    prestiges = 0
    idle_ticks = 0
    total_ticks = 0

    for _tick in range(int(hours * 3600 / dt)):
        total_ticks += 1
        state.advance_auto(dt, rng=rng)

        clicks = clicks_per_sec * dt
        if clicks:
            state.mine_blocks(state.expected_roll(clicks * state.hash_power, rng), rng=rng)

        # Greedy spend: cheapest affordable regular upgrade each tick.
        while True:
            affordable = [
                (upgrade_cost(uid, state.upgrades[uid]), uid)
                for uid in UPGRADES
                if state.upgrades[uid] < UPGRADES[uid]["max_level"]
                and upgrade_cost(uid, state.upgrades[uid]) <= state.credits
            ]
            if not affordable:
                break
            _, uid = min(affordable)
            if state.buy_upgrade(uid):
                upgrades_bought += 1
            else:
                break

        # Prestige upgrades: buy any affordable one.
        for uid, upg in PRESTIGE_UPGRADES.items():
            while (
                state.prestige_upgrades[uid] < upg["max"]
                and state.prestige_points >= upg["cost"]
            ):
                state.buy_prestige_upgrade(uid)

        # Track depth milestones.
        for depth in DEPTH_MILESTONES:
            if milestones[depth] is None and state.max_depth >= depth:
                milestones[depth] = total_ticks * dt / 3600

        # Prestige when it clears the threshold gain.
        if state.can_prestige() and state.prestige_gain() >= prestige_threshold:
            if milestones["first_prestige"] is None:
                milestones["first_prestige"] = total_ticks * dt / 3600
            state.do_prestige()
            prestiges += 1
        else:
            idle_ticks += 1

    return {
        "seed": seed,
        "hours": hours,
        "milestones": milestones,
        "depth": state.max_depth,
        "prestiges": prestiges,
        "prestige_points": state.prestige_points,
        "prestige_level": state.prestige_level,
        "upgrades_bought": upgrades_bought,
        "lifetime_credits": state.lifetime_credits,
        "idle_fraction": idle_ticks / max(1, total_ticks),
        "final_upgrades": dict(state.upgrades),
    }


def fmt_hours(value):
    if value is None:
        return "never"
    if value < 1:
        return f"{value * 60:.0f}min"
    return f"{value:.1f}h"


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--runs", type=int, default=10)
    parser.add_argument("--hours", type=float, default=48)
    parser.add_argument("--clicks-per-sec", type=float, default=2.0)
    parser.add_argument("--prestige-threshold", type=int, default=10)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--dt", type=float, default=10.0, help="simulation tick seconds")
    args = parser.parse_args()

    results = [
        run_game(args.seed + i, args.hours, args.clicks_per_sec, args.prestige_threshold, dt=args.dt)
        for i in range(args.runs)
    ]

    print(f"Neural Miner sim: {args.runs} runs x {args.hours}h, "
          f"{args.clicks_per_sec} clicks/s, prestige >= {args.prestige_threshold} PP\n")

    print("Time to reach depth (median over runs):")
    for depth in DEPTH_MILESTONES:
        values = [r["milestones"][depth] for r in results]
        reached = [v for v in values if v is not None]
        if reached:
            print(f"  {depth:>6,}m  {fmt_hours(statistics.median(reached)):>8}"
                  f"  ({len(reached)}/{len(results)} runs)")
        else:
            print(f"  {depth:>6,}m  never  (0/{len(results)} runs)")

    print(f"\nFirst prestige: {fmt_hours(statistics.median([r['milestones']['first_prestige'] for r in results if r['milestones']['first_prestige'] is not None]))} median"
          f" ({sum(1 for r in results if r['prestiges'])}/{len(results)} runs)"
          if any(r["prestiges"] for r in results) else "\nNo run prestiged.")
    print(f"Prestiges per run (median): {statistics.median(r['prestiges'] for r in results):.0f}")
    print(f"Final max depth (median): {statistics.median(r['depth'] for r in results):,.0f}m")
    print(f"Idle fraction of ticks (median): {statistics.median(r['idle_fraction'] for r in results) * 100:.0f}%")

    best = max(results, key=lambda r: r["depth"])
    print(f"\nBest run seed={best['seed']}: {best['depth']:,.0f}m, P{best['prestige_level']}, "
          f"{best['upgrades_bought']} upgrades, ${best['lifetime_credits']:,.0f} lifetime")
    top = sorted(best["final_upgrades"].items(), key=lambda kv: -kv[1])[:4]
    print("Top upgrades: " + ", ".join(f"{uid} {lvl}" for uid, lvl in top))


if __name__ == "__main__":
    main()
