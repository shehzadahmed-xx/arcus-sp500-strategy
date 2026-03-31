#!/usr/bin/env python3
"""
test_b04_walkforward.py — B04: Walk-Forward Config Validation (DECIDES FINAL STRATEGY)

Priority: #5
Ref: PLAN.md B04, Crypto Note 9 (All-LS wins OOS, Cal 7.4, 2.3x overfit)

Tests (all with 15mo train / remaining OOS):
  1. All long_only OOS
  2. All long_only + best_filter OOS
  3. All long_short OOS
  4. All long_short + best_filter OOS
  5. Heuristic: Calmar threshold (only LS if IS Calmar > X)
  6. Heuristic: sector-based (defensive = LO, cyclical = LS)
  7. Heuristic: vol-based (annual vol > X% -> LS)
  8. Oracle: per-asset best mode on training data

This is THE fork in the road. If equity drift is strong, LO might beat LS OOS.

Usage:
    python test_b04_walkforward.py [--vol-cutoff 0.5] [--train-months 15]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from research_utils import (
    load_cache, load_best_params, get_completed_stocks, split_data,
    fmt, print_header, print_subheader, SP500_DIR,
)
from engine_short import run_with_shorts

RESULTS_DIR = Path(__file__).parent / "results" / "b04_walkforward"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)

# Defensive sectors (low vol, upward drift) vs cyclical
DEFENSIVE_SECTORS = {
    "Consumer Staples", "Utilities", "Health Care", "Real Estate",
}
CYCLICAL_SECTORS = {
    "Technology", "Consumer Discretionary", "Communication",
    "Financials", "Industrials", "Energy", "Materials",
}


def run_mode(df, bp, mode, vol_gate=False, vol_cutoff=0.5):
    """Run a mode and return metrics dict."""
    return run_with_shorts(df, bp, mode=mode, vol_gate=vol_gate, vol_cutoff=vol_cutoff)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--vol-cutoff", type=float, default=0.5)
    parser.add_argument("--train-months", type=int, default=15)
    args = parser.parse_args()

    print("\n" + "█" * 100)
    print("  TEST B04 — WALK-FORWARD CONFIG VALIDATION")
    print("  S&P 500 DC+VWAP-EMA Research Battery")
    print("  >>> THIS DECIDES THE FINAL STRATEGY <<<")
    print("█" * 100)

    completed = get_completed_stocks()
    print(f"\n  Completed stocks: {len(completed)}")
    print(f"  Train period: {args.train_months} months")
    print(f"  Vol cutoff: {args.vol_cutoff}")

    # Load sector info
    from research_utils import load_master_summary
    summary = load_master_summary()
    sym_info = {}
    for _, r in summary.iterrows():
        sym_info[r["symbol"]] = {"sector": r["sector"], "tier": r["tier"]}

    # ── Run walk-forward for all stocks ─────────────────────────────────────
    configs = {
        "LO":      {"mode": "long_only",  "vol_gate": False},
        "LO+VG":   {"mode": "long_only",  "vol_gate": True},
        "LS":      {"mode": "long_short", "vol_gate": False},
        "LS+VG":   {"mode": "long_short", "vol_gate": True},
    }

    all_results = []

    for idx, sym in enumerate(completed):
        try:
            df = load_cache(sym)
            bp = load_best_params(sym)

            if len(df) < 500:
                continue

            train, test = split_data(df, args.train_months)
            if len(train) < 200 or len(test) < 100:
                continue

            sector = sym_info.get(sym, {}).get("sector", "Unknown")
            tier = sym_info.get(sym, {}).get("tier", "unknown")

            row = {"symbol": sym, "sector": sector, "tier": tier}

            # ── In-sample (train) results ──────────────────────────────────
            for cfg_name, cfg in configs.items():
                m_is = run_mode(train, bp, cfg["mode"], cfg["vol_gate"], args.vol_cutoff)
                prefix = f"IS_{cfg_name.replace('+', '_')}"
                row[f"{prefix}_ret"] = m_is["total_return_pct"]
                row[f"{prefix}_cal"] = m_is["calmar_ratio"]
                row[f"{prefix}_trades"] = m_is["total_trades"]

            # ── Out-of-sample (test) results ───────────────────────────────
            for cfg_name, cfg in configs.items():
                m_oos = run_mode(test, bp, cfg["mode"], cfg["vol_gate"], args.vol_cutoff)
                prefix = f"OOS_{cfg_name.replace('+', '_')}"
                row[f"{prefix}_ret"] = m_oos["total_return_pct"]
                row[f"{prefix}_cal"] = m_oos["calmar_ratio"]
                row[f"{prefix}_trades"] = m_oos["total_trades"]
                row[f"{prefix}_dd"] = m_oos["max_drawdown_pct"]
                row[f"{prefix}_wr"] = m_oos["win_rate"] * 100

            all_results.append(row)

            if (idx + 1) % 25 == 0:
                print(f"  Progress: {idx + 1}/{len(completed)} stocks...")

        except Exception:
            continue

    df_results = pd.DataFrame(all_results)

    if len(df_results) == 0:
        print("  No results — check pipeline completion.")
        return

    print(f"\n  Walk-forward completed: {len(df_results)} stocks")

    # ── Analysis 1: All-LO vs All-LS OOS ───────────────────────────────────
    print_header("B04.1 — ALL-CONFIG OOS COMPARISON")

    oos_configs = ["OOS_LO", "OOS_LO_VG", "OOS_LS", "OOS_LS_VG"]
    print(f"\n  {'Config':<10} {'AvgRet':>8} {'MedRet':>8} {'AvgCal':>8} {'MedCal':>8} "
          f"{'Prof%':>6} {'AvgDD':>7} {'AvgTrd':>7}")
    print("  " + "─" * 75)

    for cfg in oos_configs:
        ret_col = f"{cfg}_ret"
        cal_col = f"{cfg}_cal"
        dd_col = f"{cfg}_dd"
        trd_col = f"{cfg}_trades"

        valid = df_results[(df_results[cal_col] < 1e6) & (df_results[cal_col].notna())]
        n = len(valid)
        if n == 0:
            continue

        avg_ret = valid[ret_col].mean()
        med_ret = valid[ret_col].median()
        avg_cal = valid[cal_col].mean()
        med_cal = valid[cal_col].median()
        prof = 100 * (valid[ret_col] > 0).sum() / n
        avg_dd = valid[dd_col].mean() if dd_col in valid.columns else 0
        avg_trd = valid[trd_col].mean()

        print(f"  {cfg:<10} {avg_ret:>7.1f}% {med_ret:>7.1f}% {avg_cal:>8.1f} {med_cal:>8.1f} "
              f"{prof:>5.1f}% {avg_dd:>6.1f}% {avg_trd:>7.1f}")

    # ── Analysis 2: Overfit ratios ─────────────────────────────────────────
    print_header("B04.2 — OVERFIT RATIOS (IS / OOS)")

    for cfg_short in ["LO", "LO_VG", "LS", "LS_VG"]:
        is_col = f"IS_{cfg_short}_cal"
        oos_col = f"OOS_{cfg_short}_cal"

        valid = df_results[
            (df_results[is_col] < 1e6) & (df_results[oos_col] < 1e6) &
            (df_results[is_col] > 0) & (df_results[oos_col] > 0) &
            (df_results[is_col].notna()) & (df_results[oos_col].notna())
        ]

        if len(valid) == 0:
            continue

        is_med = valid[is_col].median()
        oos_med = valid[oos_col].median()
        overfit = is_med / oos_med if oos_med > 0 else float('inf')

        print(f"  {cfg_short:<8}  IS median Cal: {is_med:>6.1f}  "
              f"OOS median Cal: {oos_med:>6.1f}  "
              f"Overfit: {overfit:.2f}×")

    print(f"\n  [Crypto all-LS: IS 17.1, OOS 7.4, overfit 2.3×]")

    # ── Analysis 3: Heuristic — Calmar threshold ──────────────────────────
    print_header("B04.3 — HEURISTIC: CALMAR THRESHOLD FOR LS")

    for threshold in [2, 5, 10, 15, 20]:
        # Use IS LO Calmar to decide: if > threshold, use LS; else LO
        selected_rets = []
        for _, row in df_results.iterrows():
            is_lo_cal = row.get("IS_LO_cal", 0)
            if is_lo_cal > threshold:
                ret = row.get("OOS_LS_ret", 0)
            else:
                ret = row.get("OOS_LO_ret", 0)
            selected_rets.append(ret)

        avg_ret = np.mean(selected_rets)
        n_ls = sum(1 for _, r in df_results.iterrows() if r.get("IS_LO_cal", 0) > threshold)
        print(f"  Threshold={threshold:>3}: {n_ls:>4} stocks get LS, "
              f"OOS avg ret = {avg_ret:>7.1f}%")

    # ── Analysis 4: Heuristic — Sector-based ─────────────────────────────
    print_header("B04.4 — HEURISTIC: SECTOR-BASED MODE")

    sector_rets = []
    for _, row in df_results.iterrows():
        sector = row.get("sector", "Unknown")
        if sector in DEFENSIVE_SECTORS:
            ret = row.get("OOS_LO_ret", 0)
            mode = "LO"
        else:
            ret = row.get("OOS_LS_ret", 0)
            mode = "LS"
        sector_rets.append({"sector": sector, "mode": mode, "ret": ret})

    sdf = pd.DataFrame(sector_rets)
    lo_avg = sdf[sdf["mode"] == "LO"]["ret"].mean()
    ls_avg = sdf[sdf["mode"] == "LS"]["ret"].mean()
    overall_avg = sdf["ret"].mean()
    print(f"\n  Defensive sectors (LO): avg OOS ret = {lo_avg:.1f}%")
    print(f"  Cyclical sectors (LS): avg OOS ret = {ls_avg:.1f}%")
    print(f"  Overall blended:       avg OOS ret = {overall_avg:.1f}%")

    # Compare to all-LO and all-LS
    all_lo = df_results["OOS_LO_ret"].mean()
    all_ls = df_results["OOS_LS_ret"].mean()
    print(f"\n  vs All-LO: {all_lo:.1f}%")
    print(f"  vs All-LS: {all_ls:.1f}%")

    # ── Analysis 5: Heuristic — Vol-based ─────────────────────────────────
    print_header("B04.5 — HEURISTIC: VOL-BASED MODE")

    # Compute annualized vol for each stock
    vol_rets = []
    for _, row in df_results.iterrows():
        sym = row["symbol"]
        try:
            cache = load_cache(sym)
            log_ret = np.log(cache["close"] / cache["close"].shift(1)).dropna()
            ann_vol = log_ret.std() * np.sqrt(252 * 6.5) * 100
        except Exception:
            ann_vol = 30  # fallback

        for vol_thresh in [20, 30, 40, 50]:
            if ann_vol > vol_thresh:
                ret = row.get("OOS_LS_ret", 0)
                mode = "LS"
            else:
                ret = row.get("OOS_LO_ret", 0)
                mode = "LO"
            vol_rets.append({"symbol": sym, "vol_thresh": vol_thresh,
                             "ann_vol": ann_vol, "mode": mode, "ret": ret})

    vdf = pd.DataFrame(vol_rets)
    print(f"\n  {'VolThresh':>10} {'N_LS':>6} {'N_LO':>6} {'AvgRet':>8}")
    print("  " + "─" * 35)
    for thresh in [20, 30, 40, 50]:
        grp = vdf[vdf["vol_thresh"] == thresh]
        n_ls = len(grp[grp["mode"] == "LS"])
        n_lo = len(grp[grp["mode"] == "LO"])
        avg_ret = grp["ret"].mean()
        print(f"  {thresh:>9}% {n_ls:>6} {n_lo:>6} {avg_ret:>7.1f}%")

    # ── Analysis 6: Oracle (per-asset best IS mode) ────────────────────────
    print_header("B04.6 — ORACLE: PER-ASSET BEST IS MODE")

    oracle_rets = []
    for _, row in df_results.iterrows():
        best_mode = "LO"
        best_is_cal = row.get("IS_LO_cal", 0)

        for cfg_short in ["LO_VG", "LS", "LS_VG"]:
            is_cal = row.get(f"IS_{cfg_short}_cal", 0)
            if is_cal < 1e6 and is_cal > best_is_cal:
                best_is_cal = is_cal
                best_mode = cfg_short

        oos_ret = row.get(f"OOS_{best_mode}_ret", 0)
        oos_cal = row.get(f"OOS_{best_mode}_cal", 0)
        oracle_rets.append({
            "symbol": row["symbol"],
            "oracle_mode": best_mode,
            "IS_cal": best_is_cal,
            "OOS_ret": oos_ret,
            "OOS_cal": oos_cal,
        })

    odf = pd.DataFrame(oracle_rets)
    oracle_avg_ret = odf["OOS_ret"].mean()
    oracle_med_cal = odf[odf["OOS_cal"] < 1e6]["OOS_cal"].median() if len(odf) > 0 else 0
    oracle_is_med = odf[odf["IS_cal"] < 1e6]["IS_cal"].median()
    oracle_overfit = oracle_is_med / oracle_med_cal if oracle_med_cal > 0 else float('inf')

    print(f"\n  Oracle avg OOS return:   {oracle_avg_ret:.1f}%")
    print(f"  Oracle median OOS Calmar: {oracle_med_cal:.1f}")
    print(f"  Oracle IS median Calmar:  {oracle_is_med:.1f}")
    print(f"  Oracle overfit ratio:     {oracle_overfit:.2f}×")
    print(f"  [Crypto oracle: OOS Cal ~3.2, overfit ~6×]")

    # Mode distribution
    print_subheader("Oracle Mode Distribution")
    for mode, count in odf["oracle_mode"].value_counts().items():
        print(f"  {mode:<8}: {count:>4} ({100*count/len(odf):.1f}%)")

    # ── Summary: Which strategy wins? ──────────────────────────────────────
    print_header("B04.7 — FINAL STRATEGY RECOMMENDATION")

    strategies = {
        "All LO": df_results["OOS_LO_ret"].mean(),
        "All LO+VG": df_results["OOS_LO_VG_ret"].mean(),
        "All LS": df_results["OOS_LS_ret"].mean(),
        "All LS+VG": df_results["OOS_LS_VG_ret"].mean(),
        "Sector heuristic": overall_avg,
        "Oracle": oracle_avg_ret,
    }

    print(f"\n  {'Strategy':<20} {'AvgOOS_Ret':>12}")
    print("  " + "─" * 35)
    for name, ret in sorted(strategies.items(), key=lambda x: -x[1]):
        marker = " ◄ WINNER" if ret == max(strategies.values()) else ""
        print(f"  {name:<20} {ret:>11.1f}%{marker}")

    winner = max(strategies, key=strategies.get)
    print(f"\n  ► RECOMMENDED STRATEGY: {winner}")
    print(f"  [Crypto finding: All-LS won with Cal 7.4]")

    # ── Save ────────────────────────────────────────────────────────────────
    df_results.to_csv(RESULTS_DIR / "walkforward_results.csv", index=False)
    odf.to_csv(RESULTS_DIR / "oracle_results.csv", index=False)

    print_header("B04 COMPLETE")
    print(f"  Results saved to: {RESULTS_DIR}")
    print()


if __name__ == "__main__":
    main()
