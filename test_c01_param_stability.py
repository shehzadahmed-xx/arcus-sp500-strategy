#!/usr/bin/env python3
"""
test_c01_param_stability.py — C01: Parameter Stability (Perturbation Test)

Priority: #14
Ref: PLAN.md C01

For top 20 deploy candidates: perturb buy_th ±10%, ±20%; sell_th ±10%, ±20%;
ema_period ±20%. Tests if optimum is a peak or plateau.

Usage:
    python test_c01_param_stability.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from research_utils import (
    load_cache, load_best_params, get_completed_stocks, make_params,
    run_backtest, fmt, print_header, print_subheader, SP500_DIR,
    BacktestEngine, Params,
)

RESULTS_DIR = Path(__file__).parent / "results" / "c01_param_stability"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)

PERTURBATIONS = {
    "buy_threshold": [0.80, 0.90, 1.00, 1.10, 1.20],
    "sell_threshold": [0.80, 0.90, 1.00, 1.10, 1.20],
    "ema_period": [0.80, 0.90, 1.00, 1.10, 1.20],
}


def get_top_candidates(n=20):
    """Get top N deploy candidates by Calmar."""
    from research_utils import load_master_summary
    summary = load_master_summary()
    valid = summary[
        (summary["calmar"] < 10000) & (summary["trades"] >= 5) & (summary["ret_pct"] > 0)
    ]
    ranked = valid.sort_values("calmar", ascending=False).head(n)
    return ranked["symbol"].tolist()


def main():
    print("\n" + "█" * 100)
    print("  TEST C01 — PARAMETER STABILITY (PERTURBATION TEST)")
    print("  S&P 500 DC+VWAP-EMA Research Battery")
    print("█" * 100)

    candidates = get_top_candidates(20)
    print(f"\n  Testing top {len(candidates)} deploy candidates")
    print(f"  Perturbation factors: {list(PERTURBATIONS['buy_threshold'])}")

    all_results = []

    for sym in candidates:
        try:
            df = load_cache(sym)
            bp = load_best_params(sym)
            if len(df) < 500:
                continue

            # Baseline
            base = run_backtest(sym, df, bp)
            base_cal = base.metrics["calmar_ratio"]
            base_ret = base.metrics["total_return_pct"]

            # Perturb each parameter independently
            for param_name, factors in PERTURBATIONS.items():
                for factor in factors:
                    bp_mod = bp.copy()

                    if param_name == "buy_threshold":
                        bp_mod["buy_threshold"] = bp["buy_threshold"] * factor
                    elif param_name == "sell_threshold":
                        bp_mod["sell_threshold"] = bp["sell_threshold"] * factor
                    elif param_name == "ema_period":
                        bp_mod["ema_period"] = max(5, int(bp["ema_period"] * factor))

                    try:
                        result = run_backtest(sym, df, bp_mod)
                        m = result.metrics
                        cal_change = ((m["calmar_ratio"] - base_cal) / base_cal * 100
                                      if base_cal > 0 and base_cal < 1e6 else 0)

                        all_results.append({
                            "symbol": sym,
                            "param": param_name,
                            "factor": factor,
                            "pct_change": (factor - 1) * 100,
                            "base_calmar": base_cal,
                            "perturbed_calmar": m["calmar_ratio"],
                            "calmar_change_pct": cal_change,
                            "base_ret": base_ret,
                            "perturbed_ret": m["total_return_pct"],
                            "trades": m["total_trades"],
                        })
                    except Exception:
                        continue

        except Exception:
            continue

    df_results = pd.DataFrame(all_results)
    if len(df_results) == 0:
        print("  No results.")
        return

    # ── Per-parameter sensitivity ──────────────────────────────────────────
    print_header("C01.1 — PARAMETER SENSITIVITY")

    for param in ["buy_threshold", "sell_threshold", "ema_period"]:
        print_subheader(f"Sensitivity: {param}")
        grp = df_results[df_results["param"] == param]

        print(f"\n  {'Change':>8} {'N':>5} {'AvgΔCal%':>10} {'MedΔCal%':>10} {'StdΔCal%':>10}")
        print("  " + "─" * 50)

        for factor in PERTURBATIONS[param]:
            sub = grp[grp["factor"] == factor]
            valid = sub[sub["base_calmar"] < 1e6]
            n = len(valid)
            if n == 0:
                continue
            avg = valid["calmar_change_pct"].mean()
            med = valid["calmar_change_pct"].median()
            std = valid["calmar_change_pct"].std()
            pct = (factor - 1) * 100
            print(f"  {pct:>+7.0f}% {n:>5} {avg:>9.1f}% {med:>9.1f}% {std:>9.1f}%")

    # ── Most sensitive parameter ───────────────────────────────────────────
    print_header("C01.2 — MOST SENSITIVE PARAMETER")

    for param in ["buy_threshold", "sell_threshold", "ema_period"]:
        at_10 = df_results[(df_results["param"] == param) &
                           (df_results["factor"].isin([0.90, 1.10]))]
        valid = at_10[at_10["base_calmar"] < 1e6]
        if len(valid) > 0:
            avg_impact = abs(valid["calmar_change_pct"]).mean()
            print(f"  {param:<20}: avg |ΔCalmar| at ±10% = {avg_impact:.1f}%")

    # ── Per-stock cliff detection ──────────────────────────────────────────
    print_header("C01.3 — CLIFF DETECTION (±20% change causes >50% Calmar drop)")

    cliffs = df_results[
        (df_results["factor"].isin([0.80, 1.20])) &
        (df_results["calmar_change_pct"] < -50) &
        (df_results["base_calmar"] < 1e6)
    ]

    if len(cliffs) > 0:
        print(f"\n  {len(cliffs)} cliff events found:")
        print(f"  {'Symbol':<8} {'Param':<18} {'Change':>8} {'BaseCal':>8} {'NewCal':>8} {'ΔCal%':>8}")
        print("  " + "─" * 60)
        for _, r in cliffs.head(20).iterrows():
            print(f"  {r['symbol']:<8} {r['param']:<18} {r['pct_change']:>+7.0f}% "
                  f"{r['base_calmar']:>8.1f} {r['perturbed_calmar']:>8.1f} "
                  f"{r['calmar_change_pct']:>7.1f}%")
    else:
        print("  No cliff events — parameters have wide plateaus. Good sign.")

    # ── Save ────────────────────────────────────────────────────────────────
    df_results.to_csv(RESULTS_DIR / "perturbation_results.csv", index=False)

    print_header("C01 COMPLETE")
    print(f"  Results saved to: {RESULTS_DIR}")
    print(f"  [Target: ±10% perturbation causes <30% Calmar change]")
    print()


if __name__ == "__main__":
    main()
