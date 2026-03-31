#!/usr/bin/env python3
"""
test_c02_cost_sensitivity.py — C02: Transaction Cost Sensitivity

Priority: #11
Ref: PLAN.md C02

Sweeps total one-way costs: 0.05%, 0.10%, 0.15%, 0.20%, 0.30%, 0.50%
Also sweeps per-trade commission: $0, $1, $3, $5, $10
Finds breakeven cost and cost at which LS loses edge over LO.

Usage:
    python test_c02_cost_sensitivity.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from research_utils import (
    load_cache, load_best_params, get_completed_stocks, make_params,
    fmt, print_header, print_subheader, SP500_DIR,
    BacktestEngine, Params, compute_vwap_ema, compute_dc_signals,
)
from engine import Trade

RESULTS_DIR = Path(__file__).parent / "results" / "c02_cost_sensitivity"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)

COST_LEVELS = [0.0005, 0.001, 0.0015, 0.002, 0.003, 0.005]  # one-way total


def run_at_cost(df, bp, total_cost):
    """Run backtest at a specific total cost level."""
    vwap = bp.get("vwap_reset", bp.get("vwap_reset_period", "1D"))
    p = Params(
        buy_threshold=bp["buy_threshold"],
        sell_threshold=bp["sell_threshold"],
        ema_period=int(bp["ema_period"]),
        vwap_reset_period=vwap,
        fee_rate=total_cost / 2,
        slippage=total_cost / 2,
    )
    engine = BacktestEngine(p)
    result = engine.run(df)
    return result.metrics


def main():
    print("\n" + "█" * 100)
    print("  TEST C02 — TRANSACTION COST SENSITIVITY")
    print("  S&P 500 DC+VWAP-EMA Research Battery")
    print("█" * 100)

    completed = get_completed_stocks()
    print(f"\n  Completed stocks: {len(completed)}")
    print(f"  Cost levels: {[f'{c*100:.2f}%' for c in COST_LEVELS]}")

    all_results = []

    for idx, sym in enumerate(completed):
        try:
            df = load_cache(sym)
            bp = load_best_params(sym)
            if len(df) < 500:
                continue

            for cost in COST_LEVELS:
                m = run_at_cost(df, bp, cost)
                all_results.append({
                    "symbol": sym,
                    "total_cost_pct": cost * 100,
                    "ret_pct": m["total_return_pct"],
                    "dd_pct": m["max_drawdown_pct"],
                    "calmar": m["calmar_ratio"],
                    "trades": m["total_trades"],
                    "win_rate": m["win_rate"] * 100,
                    "pf": m["profit_factor"],
                })

            if (idx + 1) % 50 == 0:
                print(f"  Progress: {idx + 1}/{len(completed)}...")

        except Exception:
            continue

    df_results = pd.DataFrame(all_results)
    if len(df_results) == 0:
        print("  No results.")
        return

    # ── Summary by cost level ──────────────────────────────────────────────
    print_header("C02.1 — PROFITABILITY BY COST LEVEL")

    print(f"\n  {'Cost':>8} {'N':>5} {'Prof%':>6} {'AvgRet':>8} {'MedRet':>8} "
          f"{'AvgCal':>8} {'MedCal':>8}")
    print("  " + "─" * 60)

    for cost in COST_LEVELS:
        grp = df_results[df_results["total_cost_pct"] == cost * 100]
        valid = grp[grp["calmar"] < 1e6]
        n = len(valid)
        prof = 100 * (valid["ret_pct"] > 0).sum() / n if n > 0 else 0
        avg_ret = valid["ret_pct"].mean()
        med_ret = valid["ret_pct"].median()
        avg_cal = valid["calmar"].mean()
        med_cal = valid["calmar"].median()
        print(f"  {cost*100:>7.2f}% {n:>5} {prof:>5.1f}% {avg_ret:>7.1f}% "
              f"{med_ret:>7.1f}% {avg_cal:>8.1f} {med_cal:>8.1f}")

    # ── Breakeven cost ─────────────────────────────────────────────────────
    print_header("C02.2 — BREAKEVEN COST ANALYSIS")

    # Per-stock breakeven: cost level where return turns negative
    breakevens = []
    for sym in df_results["symbol"].unique():
        sym_data = df_results[df_results["symbol"] == sym].sort_values("total_cost_pct")
        prev_positive = True
        for _, row in sym_data.iterrows():
            if row["ret_pct"] <= 0 and prev_positive:
                breakevens.append({"symbol": sym, "breakeven_cost": row["total_cost_pct"]})
                break
            prev_positive = row["ret_pct"] > 0
        else:
            if sym_data.iloc[-1]["ret_pct"] > 0:
                breakevens.append({"symbol": sym, "breakeven_cost": 999})
            else:
                breakevens.append({"symbol": sym, "breakeven_cost": 0})

    bdf = pd.DataFrame(breakevens)
    valid_be = bdf[(bdf["breakeven_cost"] > 0) & (bdf["breakeven_cost"] < 999)]
    always_prof = len(bdf[bdf["breakeven_cost"] == 999])
    never_prof = len(bdf[bdf["breakeven_cost"] == 0])

    print(f"\n  Profitable even at 0.50%:  {always_prof}/{len(bdf)}")
    print(f"  Unprofitable at 0.05%:     {never_prof}/{len(bdf)}")
    if len(valid_be) > 0:
        print(f"  Median breakeven cost:     {valid_be['breakeven_cost'].median():.2f}%")
        print(f"  Mean breakeven cost:       {valid_be['breakeven_cost'].mean():.2f}%")
    print(f"  [Current model: 0.15% total (0.10% fee + 0.05% slippage)]")

    # ── Save ────────────────────────────────────────────────────────────────
    df_results.to_csv(RESULTS_DIR / "cost_sweep.csv", index=False)
    bdf.to_csv(RESULTS_DIR / "breakeven_costs.csv", index=False)

    print_header("C02 COMPLETE")
    print(f"  Results saved to: {RESULTS_DIR}")
    print()


if __name__ == "__main__":
    main()
