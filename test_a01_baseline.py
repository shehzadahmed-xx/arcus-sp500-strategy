#!/usr/bin/env python3
"""
test_a01_baseline.py — A01: Full Baseline Analysis (467 stocks)

Priority: #1 (must run first — foundation for everything)
Ref: PLAN.md A01, Crypto Note 1

Analyses:
  1. Overall profitability & deploy rates
  2. Per-sector breakdown (11 GICS sectors)
  3. Per-tier breakdown (mega / large / mid)
  4. Parameter distributions (buy_th, sell_th, ema, vwap)
  5. Vol vs alpha correlation (crypto r=0.768)
  6. Trade count vs Calmar artifacts
  7. Y1 vs Y2 split (first 365d vs last 365d)
  8. Quarterly sub-return analysis
  9. Top deploy candidates ranked

Usage:
    python test_a01_baseline.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

# ── Setup ────────────────────────────────────────────────────────────────────
sys.path.insert(0, str(Path(__file__).parent))
from research_utils import (
    load_master_summary, get_completed_stocks, load_cache, load_best_params,
    run_backtest, split_data, compute_vol_regime, fmt, print_header, print_subheader,
    SP500_DIR, MULTI_DIR,
)

RESULTS_DIR = Path(__file__).parent / "results" / "a01_baseline"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)


# ── 1. Load & Clean Data ────────────────────────────────────────────────────

def load_data():
    """Load MASTER_SUMMARY.csv and clean it."""
    df = load_master_summary()

    # Convert numeric columns
    numeric_cols = [
        "buy", "sell", "ema", "trades", "win_pct", "ret_pct", "dd_pct",
        "calmar", "pf", "score", "consistency", "ann_vol_pct", "avg_trade_dur_h",
        "wf_pct_prof", "wf_ret_std", "wf_avg_fixed_ret", "wf_avg_fixed_calmar",
        "mc_prob_profit", "mc_median_ret", "mc_median_dd", "mc_median_calmar",
    ]
    for c in numeric_cols:
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="coerce")

    # Convert quarterly sub-returns
    for q in ["sub_ret_q1", "sub_ret_q2", "sub_ret_q3", "sub_ret_q4"]:
        if q in df.columns:
            df[q] = pd.to_numeric(df[q], errors="coerce")

    return df


# ── 2. Overall Summary ─────────────────────────────────────────────────────

def analysis_overall(df: pd.DataFrame):
    """Overall profitability and deploy rates."""
    print_header("A01.1 — OVERALL BASELINE SUMMARY")

    n = len(df)
    profitable = df[df["ret_pct"] > 0]
    deploying = df[df["deploy"] == "yes"]

    # Calmar stats (filter out inf/extreme artifacts)
    valid_calmar = df[(df["calmar"].notna()) & (df["calmar"] < 10000) & (df["trades"] >= 5)]

    print(f"\n  Total stocks:           {n}")
    print(f"  Profitable:             {len(profitable)}/{n} ({100*len(profitable)/n:.1f}%)")
    print(f"  Unprofitable:           {n - len(profitable)}/{n} ({100*(n-len(profitable))/n:.1f}%)")
    print(f"  Deploy-ready:           {len(deploying)}/{n} ({100*len(deploying)/n:.1f}%)")
    print(f"  Avg trades/stock:       {df['trades'].mean():.1f}")
    print(f"  Median trades/stock:    {df['trades'].median():.0f}")
    print(f"  Stocks with <5 trades:  {len(df[df['trades'] < 5])}/{n}")
    print(f"  Stocks with <10 trades: {len(df[df['trades'] < 10])}/{n}")

    if len(valid_calmar) > 0:
        print(f"\n  Calmar (≥5 trades, <10k):")
        print(f"    Mean:                 {valid_calmar['calmar'].mean():.2f}")
        print(f"    Median:               {valid_calmar['calmar'].median():.2f}")
        print(f"    Std:                  {valid_calmar['calmar'].std():.2f}")
        print(f"    p25 / p75:            {valid_calmar['calmar'].quantile(0.25):.2f} / {valid_calmar['calmar'].quantile(0.75):.2f}")
        print(f"    Min / Max:            {valid_calmar['calmar'].min():.2f} / {valid_calmar['calmar'].max():.2f}")

    print(f"\n  Return (%):")
    print(f"    Mean:                 {df['ret_pct'].mean():.2f}%")
    print(f"    Median:               {df['ret_pct'].median():.2f}%")
    print(f"    Std:                  {df['ret_pct'].std():.2f}%")

    print(f"\n  Max Drawdown (%):")
    print(f"    Mean:                 {df['dd_pct'].mean():.2f}%")
    print(f"    Median:               {df['dd_pct'].median():.2f}%")

    print(f"\n  Win Rate (%):")
    print(f"    Mean:                 {df['win_pct'].mean():.1f}%")
    print(f"    Median:               {df['win_pct'].median():.1f}%")

    # Walk-forward stats
    wf_valid = df[df["wf_pct_prof"].notna()]
    if len(wf_valid) > 0:
        print(f"\n  Walk-Forward (% profitable folds):")
        print(f"    Mean:                 {wf_valid['wf_pct_prof'].mean():.1f}%")
        print(f"    ≥60%:                 {len(wf_valid[wf_valid['wf_pct_prof'] >= 60])}/{len(wf_valid)}")

    # Monte Carlo stats
    mc_valid = df[df["mc_prob_profit"].notna()]
    if len(mc_valid) > 0:
        print(f"\n  Monte Carlo (prob profit):")
        print(f"    Mean:                 {mc_valid['mc_prob_profit'].mean():.1f}%")
        print(f"    ≥60%:                 {len(mc_valid[mc_valid['mc_prob_profit'] >= 60])}/{len(mc_valid)}")

    return {"n": n, "profitable": len(profitable), "deploy": len(deploying)}


# ── 3. Per-Sector Breakdown ────────────────────────────────────────────────

def analysis_sectors(df: pd.DataFrame):
    """Per-GICS-sector breakdown."""
    print_header("A01.2 — SECTOR BREAKDOWN")

    sectors = df.groupby("sector")
    rows = []

    for sector, grp in sorted(sectors, key=lambda x: -len(x[1])):
        n = len(grp)
        prof = len(grp[grp["ret_pct"] > 0])
        dep = len(grp[grp["deploy"] == "yes"])
        valid = grp[(grp["calmar"].notna()) & (grp["calmar"] < 10000) & (grp["trades"] >= 5)]
        med_calmar = valid["calmar"].median() if len(valid) > 0 else 0
        avg_trades = grp["trades"].mean()
        avg_ret = grp["ret_pct"].mean()

        # Top stock in sector
        top = grp.sort_values("calmar", ascending=False)
        top_sym = top.iloc[0]["symbol"] if len(top) > 0 else "—"
        top_cal = top.iloc[0]["calmar"] if len(top) > 0 else 0

        rows.append({
            "sector": sector, "n": n,
            "profitable": prof, "hit_rate": 100 * prof / n if n > 0 else 0,
            "deploy": dep, "med_calmar": med_calmar,
            "avg_trades": avg_trades, "avg_ret": avg_ret,
            "top_stock": top_sym, "top_calmar": top_cal,
        })

    result = pd.DataFrame(rows)

    # Print table
    print(f"\n  {'Sector':<28} {'N':>4} {'Prof':>5} {'Hit%':>6} {'Dep':>4} "
          f"{'MedCal':>8} {'AvgTrd':>7} {'AvgRet':>8} {'TopStock':>10} {'TopCal':>10}")
    print("  " + "─" * 100)
    for _, r in result.iterrows():
        top_cal_str = f"{r['top_calmar']:.1f}" if r['top_calmar'] < 10000 else "inf"
        print(f"  {r['sector']:<28} {r['n']:>4} {r['profitable']:>5} "
              f"{r['hit_rate']:>5.1f}% {r['deploy']:>4} "
              f"{r['med_calmar']:>8.1f} {r['avg_trades']:>7.1f} "
              f"{r['avg_ret']:>7.1f}% {r['top_stock']:>10} {top_cal_str:>10}")

    result.to_csv(RESULTS_DIR / "sector_breakdown.csv", index=False)
    return result


# ── 4. Per-Tier Breakdown ──────────────────────────────────────────────────

def analysis_tiers(df: pd.DataFrame):
    """Per market-cap tier breakdown."""
    print_header("A01.3 — MARKET CAP TIER BREAKDOWN")

    tier_order = ["mega", "large", "mid"]
    rows = []

    for tier in tier_order:
        grp = df[df["tier"] == tier]
        n = len(grp)
        if n == 0:
            continue
        prof = len(grp[grp["ret_pct"] > 0])
        dep = len(grp[grp["deploy"] == "yes"])
        valid = grp[(grp["calmar"].notna()) & (grp["calmar"] < 10000) & (grp["trades"] >= 5)]
        med_calmar = valid["calmar"].median() if len(valid) > 0 else 0
        avg_trades = grp["trades"].mean()

        rows.append({
            "tier": tier, "n": n,
            "profitable": prof, "hit_rate": 100 * prof / n,
            "deploy": dep, "med_calmar": med_calmar,
            "avg_trades": avg_trades,
        })

    result = pd.DataFrame(rows)

    print(f"\n  {'Tier':<8} {'N':>4} {'Prof':>5} {'Hit%':>6} {'Dep':>4} {'MedCal':>8} {'AvgTrd':>7}")
    print("  " + "─" * 50)
    for _, r in result.iterrows():
        print(f"  {r['tier']:<8} {r['n']:>4} {r['profitable']:>5} "
              f"{r['hit_rate']:>5.1f}% {r['deploy']:>4} "
              f"{r['med_calmar']:>8.1f} {r['avg_trades']:>7.1f}")

    result.to_csv(RESULTS_DIR / "tier_breakdown.csv", index=False)
    return result


# ── 5. Parameter Distributions ─────────────────────────────────────────────

def analysis_params(df: pd.DataFrame):
    """Parameter distributions (buy_th, sell_th, ema, vwap)."""
    print_header("A01.4 — PARAMETER DISTRIBUTIONS")

    # Buy threshold
    print_subheader("Buy Threshold (%)")
    buy_pct = df["buy"]
    print(f"  Mean: {buy_pct.mean():.3f}%  Median: {buy_pct.median():.3f}%  "
          f"Std: {buy_pct.std():.3f}%  Range: [{buy_pct.min():.3f}, {buy_pct.max():.3f}]")

    # Buy threshold histogram (binned)
    bins = [0, 1, 2, 3, 4, 5, 7, 10, 15, 100]
    labels = ["0-1%", "1-2%", "2-3%", "3-4%", "4-5%", "5-7%", "7-10%", "10-15%", "15%+"]
    buy_bins = pd.cut(buy_pct, bins=bins, labels=labels, right=False)
    dist = buy_bins.value_counts().sort_index()
    for label, count in dist.items():
        bar = "█" * (count // 3) if count > 0 else ""
        print(f"  {label:>8}: {count:>4} {bar}")

    # Sell threshold
    print_subheader("Sell Threshold (%)")
    sell_pct = df["sell"]
    print(f"  Mean: {sell_pct.mean():.3f}%  Median: {sell_pct.median():.3f}%  "
          f"Std: {sell_pct.std():.3f}%  Range: [{sell_pct.min():.3f}, {sell_pct.max():.3f}]")

    # EMA period
    print_subheader("EMA Period")
    ema = df["ema"]
    print(f"  Mean: {ema.mean():.0f}  Median: {ema.median():.0f}  "
          f"Std: {ema.std():.0f}  Range: [{ema.min():.0f}, {ema.max():.0f}]")

    bins_ema = [0, 20, 50, 100, 200, 300, 500, 1000]
    labels_ema = ["1-20", "20-50", "50-100", "100-200", "200-300", "300-500", "500+"]
    ema_bins = pd.cut(ema, bins=bins_ema, labels=labels_ema, right=False)
    dist_ema = ema_bins.value_counts().sort_index()
    for label, count in dist_ema.items():
        bar = "█" * (count // 3) if count > 0 else ""
        print(f"  {label:>8}: {count:>4} {bar}")

    # VWAP reset period
    print_subheader("VWAP Reset Period")
    if "vwap" in df.columns:
        vwap_dist = df["vwap"].value_counts()
        for val, count in vwap_dist.items():
            pct = 100 * count / len(df)
            print(f"  {str(val):>8}: {count:>4} ({pct:.1f}%)")

    # Buy/sell ratio
    print_subheader("Buy/Sell Threshold Ratio")
    ratio = df["buy"] / df["sell"].replace(0, np.nan)
    ratio = ratio.dropna()
    print(f"  Mean: {ratio.mean():.2f}  Median: {ratio.median():.2f}  "
          f"Range: [{ratio.min():.2f}, {ratio.max():.2f}]")

    # Save param summary
    param_summary = pd.DataFrame({
        "param": ["buy_th", "sell_th", "ema", "buy_sell_ratio"],
        "mean": [buy_pct.mean(), sell_pct.mean(), ema.mean(), ratio.mean()],
        "median": [buy_pct.median(), sell_pct.median(), ema.median(), ratio.median()],
        "std": [buy_pct.std(), sell_pct.std(), ema.std(), ratio.std()],
        "min": [buy_pct.min(), sell_pct.min(), ema.min(), ratio.min()],
        "max": [buy_pct.max(), sell_pct.max(), ema.max(), ratio.max()],
    })
    param_summary.to_csv(RESULTS_DIR / "param_distributions.csv", index=False)


# ── 6. Vol vs Alpha Correlation ────────────────────────────────────────────

def analysis_vol_alpha(df: pd.DataFrame):
    """Correlate annual vol with Calmar / return."""
    print_header("A01.5 — VOLATILITY vs ALPHA CORRELATION")

    valid = df[(df["ann_vol_pct"].notna()) & (df["ann_vol_pct"] > 0) &
               (df["calmar"].notna()) & (df["calmar"] < 10000) & (df["trades"] >= 5)]

    if len(valid) < 5:
        print("  Insufficient data for vol-alpha analysis (need ann_vol_pct)")

        # Fallback: compute vol from cached data for completed stocks
        print("\n  Computing vol from cached data for completed stocks...")
        completed = get_completed_stocks()
        vol_data = []

        for sym in completed[:50]:  # Cap at 50 for speed
            try:
                cache = load_cache(sym)
                log_ret = np.log(cache["close"] / cache["close"].shift(1)).dropna()
                ann_vol = log_ret.std() * np.sqrt(252 * 6.5) * 100
                row = df[df["symbol"] == sym]
                if len(row) > 0 and row.iloc[0]["trades"] >= 5:
                    cal = row.iloc[0]["calmar"]
                    ret = row.iloc[0]["ret_pct"]
                    if cal < 10000:
                        vol_data.append({"symbol": sym, "ann_vol": ann_vol, "calmar": cal, "ret_pct": ret})
            except Exception:
                continue

        if len(vol_data) >= 10:
            vdf = pd.DataFrame(vol_data)
            r_cal, p_cal = stats.pearsonr(vdf["ann_vol"], vdf["calmar"])
            r_ret, p_ret = stats.pearsonr(vdf["ann_vol"], vdf["ret_pct"])
            print(f"  Vol vs Calmar:  r = {r_cal:.3f}  (p = {p_cal:.4f})  [crypto: 0.768]")
            print(f"  Vol vs Return:  r = {r_ret:.3f}  (p = {p_ret:.4f})")
            print(f"  N = {len(vdf)} stocks")
            vdf.to_csv(RESULTS_DIR / "vol_alpha_correlation.csv", index=False)
        else:
            print(f"  Only {len(vol_data)} stocks with valid vol data — skipping.")
        return

    r_cal, p_cal = stats.pearsonr(valid["ann_vol_pct"], valid["calmar"])
    r_ret, p_ret = stats.pearsonr(valid["ann_vol_pct"], valid["ret_pct"])
    print(f"  Vol vs Calmar:  r = {r_cal:.3f}  (p = {p_cal:.4f})  [crypto: 0.768]")
    print(f"  Vol vs Return:  r = {r_ret:.3f}  (p = {p_ret:.4f})")
    print(f"  N = {len(valid)} stocks")

    # Per-sector vol-alpha
    print_subheader("Vol vs Calmar — Per Sector")
    for sector, grp in valid.groupby("sector"):
        if len(grp) >= 5:
            r, p = stats.pearsonr(grp["ann_vol_pct"], grp["calmar"])
            print(f"  {sector:<28}  r = {r:.3f}  (p = {p:.3f}, n = {len(grp)})")


# ── 7. Trade Count Artifacts ───────────────────────────────────────────────

def analysis_trade_artifacts(df: pd.DataFrame):
    """Flag stocks with extreme Calmar from too few trades."""
    print_header("A01.6 — TRADE COUNT ARTIFACTS")

    # Stocks with Calmar > 1000 AND < 10 trades
    artifacts = df[(df["calmar"] > 1000) & (df["trades"] < 10)]
    reliable = df[(df["calmar"] > 0) & (df["calmar"] < 1000) & (df["trades"] >= 5)]

    print(f"\n  Artifact stocks (Calmar > 1000, trades < 10): {len(artifacts)}")
    if len(artifacts) > 0:
        print(f"\n  {'Symbol':<8} {'Trades':>7} {'Calmar':>10} {'Ret%':>8} {'DD%':>8} {'Sector':<25}")
        print("  " + "─" * 70)
        for _, r in artifacts.head(20).iterrows():
            cal_str = f"{r['calmar']:.0f}" if r['calmar'] < 1e6 else "inf"
            print(f"  {r['symbol']:<8} {r['trades']:>7.0f} {cal_str:>10} "
                  f"{r['ret_pct']:>7.1f}% {r['dd_pct']:>7.2f}% {r.get('sector', ''):>25}")

    # Trade count distribution
    print_subheader("Trade Count Distribution")
    bins = [0, 3, 5, 10, 15, 20, 30, 50, 100, 500]
    labels = ["0-2", "3-4", "5-9", "10-14", "15-19", "20-29", "30-49", "50-99", "100+"]
    trade_bins = pd.cut(df["trades"], bins=bins, labels=labels, right=False)
    for label, count in trade_bins.value_counts().sort_index().items():
        bar = "█" * (count // 3) if count > 0 else ""
        print(f"  {label:>8}: {count:>4} {bar}")

    # Minimum trade count for reliable results
    print_subheader("Calmar by Trade Count Bucket (≥5 trades only)")
    for lo, hi in [(5, 10), (10, 15), (15, 20), (20, 30), (30, 50), (50, 500)]:
        bucket = df[(df["trades"] >= lo) & (df["trades"] < hi) & (df["calmar"] < 10000)]
        if len(bucket) > 0:
            print(f"  {lo}-{hi} trades: n={len(bucket):>3}  "
                  f"median Calmar={bucket['calmar'].median():.1f}  "
                  f"mean ret={bucket['ret_pct'].mean():.1f}%")


# ── 8. Y1 vs Y2 Split ─────────────────────────────────────────────────────

def analysis_y1_y2(df: pd.DataFrame):
    """First-half vs second-half returns using quarterly sub-returns."""
    print_header("A01.7 — Y1 vs Y2 SPLIT (Quarterly Sub-Returns)")

    # Use sub_ret_q1+q2 = Y1, sub_ret_q3+q4 = Y2
    has_q = df[["sub_ret_q1", "sub_ret_q2", "sub_ret_q3", "sub_ret_q4"]].notna().all(axis=1)
    valid = df[has_q].copy()

    if len(valid) < 5:
        print("  Insufficient quarterly sub-return data for Y1/Y2 analysis.")
        print("  Running Y1/Y2 from cached data for completed stocks...")

        completed = get_completed_stocks()
        y1y2_data = []

        for sym in completed:
            try:
                cache = load_cache(sym)
                bp = load_best_params(sym)
                mid = cache.index[0] + pd.DateOffset(months=12)
                y1 = cache[cache.index < mid]
                y2 = cache[cache.index >= mid]
                if len(y1) < 100 or len(y2) < 100:
                    continue
                res1 = run_backtest(sym, y1, bp)
                res2 = run_backtest(sym, y2, bp)
                y1y2_data.append({
                    "symbol": sym,
                    "y1_ret": res1.metrics["total_return_pct"],
                    "y1_trades": res1.metrics["total_trades"],
                    "y1_calmar": res1.metrics["calmar_ratio"],
                    "y2_ret": res2.metrics["total_return_pct"],
                    "y2_trades": res2.metrics["total_trades"],
                    "y2_calmar": res2.metrics["calmar_ratio"],
                })
            except Exception:
                continue

        if len(y1y2_data) >= 5:
            ydf = pd.DataFrame(y1y2_data)
            print(f"\n  N = {len(ydf)} stocks")
            print(f"\n  {'Period':<8} {'AvgRet':>8} {'MedRet':>8} {'AvgTrd':>8} {'Prof%':>7}")
            print("  " + "─" * 45)
            for period, ret_col, trade_col in [("Y1", "y1_ret", "y1_trades"), ("Y2", "y2_ret", "y2_trades")]:
                avg_ret = ydf[ret_col].mean()
                med_ret = ydf[ret_col].median()
                avg_trd = ydf[trade_col].mean()
                prof_pct = 100 * (ydf[ret_col] > 0).sum() / len(ydf)
                print(f"  {period:<8} {avg_ret:>7.1f}% {med_ret:>7.1f}% {avg_trd:>8.1f} {prof_pct:>6.1f}%")

            # Overfit ratio: Y1 vs Y2 Calmar
            valid_cal = ydf[(ydf["y1_calmar"] < 10000) & (ydf["y2_calmar"] < 10000) &
                            (ydf["y1_calmar"] > 0) & (ydf["y2_calmar"] > 0)]
            if len(valid_cal) > 0:
                overfit = valid_cal["y1_calmar"].median() / valid_cal["y2_calmar"].median()
                print(f"\n  Overfit ratio (Y1/Y2 median Calmar): {overfit:.2f}×")
                print(f"  [crypto baseline: ~2.3× overfit]")

            ydf.to_csv(RESULTS_DIR / "y1_y2_split.csv", index=False)
        return

    # If quarterly data is available in MASTER_SUMMARY
    valid["y1_ret"] = valid["sub_ret_q1"].fillna(0) + valid["sub_ret_q2"].fillna(0)
    valid["y2_ret"] = valid["sub_ret_q3"].fillna(0) + valid["sub_ret_q4"].fillna(0)

    print(f"\n  N = {len(valid)} stocks with quarterly data")
    print(f"\n  Y1 avg return: {valid['y1_ret'].mean():.1f}%")
    print(f"  Y2 avg return: {valid['y2_ret'].mean():.1f}%")
    print(f"  Y1 profitable: {(valid['y1_ret'] > 0).sum()}/{len(valid)}")
    print(f"  Y2 profitable: {(valid['y2_ret'] > 0).sum()}/{len(valid)}")


# ── 9. Deploy Candidates ──────────────────────────────────────────────────

def analysis_deploy(df: pd.DataFrame):
    """Top deploy candidates ranked by Calmar."""
    print_header("A01.8 — TOP DEPLOY CANDIDATES")

    deploy = df[df["deploy"] == "yes"].copy()

    if len(deploy) == 0:
        # Fall back to manual filtering
        deploy = df[
            (df["ret_pct"] > 0) &
            (df["calmar"] >= 0.8) &
            (df["calmar"] < 10000) &
            (df["wf_pct_prof"] >= 60) &
            (df["mc_prob_profit"] >= 60) &
            (df["trades"] >= 5)
        ].copy()

    if len(deploy) == 0:
        print("  No stocks meet deploy criteria.")
        # Show top 20 by Calmar as candidates
        top = df[(df["ret_pct"] > 0) & (df["calmar"] < 10000) & (df["trades"] >= 5)]
        top = top.sort_values("calmar", ascending=False).head(20)
        print(f"\n  Top 20 by Calmar (≥5 trades, profitable):")
    else:
        deploy = deploy.sort_values("calmar", ascending=False)
        top = deploy.head(30)
        print(f"\n  {len(deploy)} stocks meet deploy criteria. Top 30:")

    print(f"\n  {'Rank':>4} {'Symbol':<8} {'Sector':<20} {'Tier':<6} {'Cal':>8} "
          f"{'Ret%':>8} {'DD%':>8} {'Trd':>5} {'WR%':>5} {'WF%':>5} {'MC%':>5}")
    print("  " + "─" * 95)
    for rank, (_, r) in enumerate(top.iterrows(), 1):
        cal_str = f"{r['calmar']:.1f}" if r['calmar'] < 10000 else "inf"
        wf = f"{r['wf_pct_prof']:.0f}" if pd.notna(r.get("wf_pct_prof")) else "—"
        mc = f"{r['mc_prob_profit']:.0f}" if pd.notna(r.get("mc_prob_profit")) else "—"
        print(f"  {rank:>4} {r['symbol']:<8} {r.get('sector', ''):>20} {r.get('tier', ''):>6} "
              f"{cal_str:>8} {r['ret_pct']:>7.1f}% {r['dd_pct']:>7.2f}% "
              f"{r['trades']:>5.0f} {r['win_pct']:>4.0f}% {wf:>5} {mc:>5}")

    top.to_csv(RESULTS_DIR / "top_deploy_candidates.csv", index=False)


# ── 10. Walk-Forward & Monte Carlo Summary ─────────────────────────────────

def analysis_validation(df: pd.DataFrame):
    """Walk-forward and Monte Carlo validation summary."""
    print_header("A01.9 — VALIDATION SUMMARY (WF & MC)")

    # Walk-forward
    wf = df[df["wf_pct_prof"].notna()]
    if len(wf) > 0:
        print_subheader("Walk-Forward Validation")
        print(f"  Stocks with WF data:    {len(wf)}")
        print(f"  WF ≥ 60% (pass):        {len(wf[wf['wf_pct_prof'] >= 60])}/{len(wf)} "
              f"({100*len(wf[wf['wf_pct_prof'] >= 60])/len(wf):.1f}%)")
        print(f"  WF ≥ 75%:               {len(wf[wf['wf_pct_prof'] >= 75])}/{len(wf)}")
        print(f"  WF = 0% (all fail):     {len(wf[wf['wf_pct_prof'] == 0])}/{len(wf)}")
        print(f"  Avg WF%:                {wf['wf_pct_prof'].mean():.1f}%")

        # WF by sector
        print_subheader("WF Pass Rate by Sector")
        for sector, grp in wf.groupby("sector"):
            pass_rate = len(grp[grp["wf_pct_prof"] >= 60]) / len(grp) * 100
            print(f"  {sector:<28}  {len(grp[grp['wf_pct_prof'] >= 60])}/{len(grp)} "
                  f"({pass_rate:.0f}%)")

    # Monte Carlo
    mc = df[df["mc_prob_profit"].notna()]
    if len(mc) > 0:
        print_subheader("Monte Carlo Simulation")
        print(f"  Stocks with MC data:    {len(mc)}")
        print(f"  MC ≥ 60% (pass):        {len(mc[mc['mc_prob_profit'] >= 60])}/{len(mc)} "
              f"({100*len(mc[mc['mc_prob_profit'] >= 60])/len(mc):.1f}%)")
        print(f"  MC = 0% (all fail):     {len(mc[mc['mc_prob_profit'] == 0])}/{len(mc)}")
        print(f"  Avg MC%:                {mc['mc_prob_profit'].mean():.1f}%")


# ── 11. Comparison vs Crypto ───────────────────────────────────────────────

def analysis_crypto_compare(overall: dict, df: pd.DataFrame):
    """Side-by-side comparison with crypto baseline (Note 1)."""
    print_header("A01.10 — EQUITY vs CRYPTO COMPARISON")

    valid = df[(df["calmar"].notna()) & (df["calmar"] < 10000) & (df["trades"] >= 5)]

    n = overall["n"]
    prof_pct = 100 * overall["profitable"] / n if n > 0 else 0
    dep_pct = 100 * overall["deploy"] / n if n > 0 else 0

    print(f"\n  {'Metric':<30} {'Crypto (28)':>15} {'Equity ({n})':>15}")
    print("  " + "─" * 60)
    print(f"  {'Profitability rate':<30} {'96%':>15} {prof_pct:>14.1f}%")
    print(f"  {'Deploy rate':<30} {'39%':>15} {dep_pct:>14.1f}%")
    print(f"  {'Median Calmar (≥5 trades)':<30} {'12.7':>15} "
          f"{valid['calmar'].median() if len(valid) > 0 else 0:>14.1f}")
    print(f"  {'Avg trades/asset':<30} {'~63':>15} {df['trades'].mean():>14.1f}")
    print(f"  {'Vol-alpha r':<30} {'0.768':>15} {'TBD':>15}")
    print(f"  {'Top Calmar':<30} {'XLM 108.2':>15} {'TBD':>15}")
    print(f"  {'WF pass rate (≥60%)':<30} {'50%':>15} {'TBD':>15}")


# ── Main ───────────────────────────────────────────────────────────────────

def main():
    print("\n" + "█" * 100)
    print("  TEST A01 — FULL BASELINE ANALYSIS")
    print("  S&P 500 DC+VWAP-EMA Research Battery")
    print("█" * 100)

    df = load_data()
    print(f"\n  Loaded {len(df)} stocks from MASTER_SUMMARY.csv")
    print(f"  Sectors: {df['sector'].nunique()}")
    print(f"  Tiers: {df['tier'].nunique()}")

    # Run all analyses
    overall = analysis_overall(df)
    analysis_sectors(df)
    analysis_tiers(df)
    analysis_params(df)
    analysis_vol_alpha(df)
    analysis_trade_artifacts(df)
    analysis_y1_y2(df)
    analysis_deploy(df)
    analysis_validation(df)
    analysis_crypto_compare(overall, df)

    # Save full cleaned data
    df.to_csv(RESULTS_DIR / "full_baseline.csv", index=False)

    print_header("A01 COMPLETE")
    print(f"  Results saved to: {RESULTS_DIR}")
    print(f"  Files: sector_breakdown.csv, tier_breakdown.csv, param_distributions.csv,")
    print(f"         vol_alpha_correlation.csv, y1_y2_split.csv, top_deploy_candidates.csv,")
    print(f"         full_baseline.csv")
    print()


if __name__ == "__main__":
    main()
