# Note 0 — S&P 500 Pipeline Progress & Initial Observations

**Date:** March 12, 2026
**Status:** Pipeline IN PROGRESS — 173/467 stocks complete (37%)
**PID:** 91784 (`run_all.py --skip-done --skip-cache`)

---

## 1. Pipeline Status

| Metric | Value |
|--------|-------|
| Total stocks | 467 |
| Completed | 173 (37%) |
| Remaining | ~294 |
| Deploy-ready | 38 (22% of completed) |
| Profitable | 159/173 (92%) |
| Calmar >= 1.0 | 156/173 (90%) |
| Unprofitable | 14/173 (8%) |

**Deploy criteria:** IS return > 0 AND Calmar >= 0.8 AND WF profitable folds >= 60% AND MC prob-profit >= 60%

---

## 2. Sector Breakdown (So Far)

| Sector | Done | Profitable | Hit Rate | Deploy | Top Stock |
|--------|------|-----------|----------|--------|-----------|
| Technology | 61 | 60 | 98% | 15 | TER (83.4) |
| Consumer Discretionary | 51 | 48 | 94% | 9 | WYNN (28.3) |
| Consumer Staples | 29 | 21 | 72% | 4 | PM (14.0) |
| Communication | 23 | 20 | 87% | 9 | WBD (67.1) |
| Health Care | 10 | 10 | 100% | 1 | MRK (6.5) |
| **Total** | **173** | **159** | **92%** | **38** | — |

**Missing sectors (not yet reached):** Financials, Industrials, Energy, Materials, Real Estate, Utilities

---

## 3. Market Cap Tier Breakdown

| Tier | Done | Profitable | Hit Rate | Deploy |
|------|------|-----------|----------|--------|
| Mega | 22 | 22 | 100% | 3 |
| Large | 125 | 117 | 93% | 32 |
| Mid | 26 | 20 | 77% | 3 |

**Observation:** Mega-cap stocks are 100% profitable but rarely deploy-ready (only 3/22) — too few trades, low WF%. The DC algorithm makes 3-5 trades in 2 years on MSFT/GOOGL/JNJ because these stocks have low intraday volatility relative to the thresholds.

---

## 4. Top Deploy Candidates (Top 10 by Calmar)

| Rank | Symbol | Sector | Calmar | Return% | DD% | WF% | MC% |
|------|--------|--------|--------|---------|-----|-----|-----|
| 1 | TER | Technology | 83.4 | +302% | 3.6% | 62% | 100% |
| 2 | AMAT | Technology | 70.4 | +79% | 1.1% | 62% | 100% |
| 3 | WBD | Communication | 67.1 | +247% | 3.7% | 62% | 100% |
| 4 | ADI | Technology | 61.8 | +51% | 0.8% | 62% | 100% |
| 5 | LYV | Communication | 54.0 | +82% | 1.5% | 62% | 100% |
| 6 | FOX | Communication | 45.4 | +91% | 2.0% | 88% | 100% |
| 7 | TXN | Technology | 45.2 | +38% | 0.8% | 75% | 100% |
| 8 | FOXA | Communication | 34.0 | +97% | 2.9% | 88% | 100% |
| 9 | WYNN | Cons. Disc. | 28.3 | +41% | 1.5% | 62% | 100% |
| 10 | AAPL | Technology | 22.0 | +69% | 3.1% | 88% | 100% |

---

## 5. Initial Observations vs Crypto

| Factor | Crypto (28 assets) | S&P 500 (173 so far) |
|--------|-------------------|---------------------|
| Profitability rate | 27/28 (96%) | 159/173 (92%) |
| Deploy rate | 11/28 (39%) | 38/173 (22%) |
| Avg trades/asset | ~63 | ~10-15 |
| WF pass rate | Often 50% (regime mismatch) | Often 12-50% |
| Top Calmar | XLM 108.2 | TER 83.4 |
| Key failure mode | WF fails (trending → ranging) | Too few trades + low WF |

**Key difference:** S&P 500 stocks produce fewer trades (lower volatility → fewer DC threshold crossings). This means:
- Higher variance in results (small sample size)
- Many stocks with Calmar > 100 are artifacts (0.00% drawdown on 3-4 trades)
- WF validation is harder (some folds have 0-1 trades)

**Sectors to watch:** Technology dominates (98% profitable, 15 deploy). Consumer Staples is weakest (72% profitable) — defensive, low-vol stocks don't suit DC trend-following.

---

## 6. What Happens Next

Once pipeline completes (467/467):
1. **Note 1 — Baseline Analysis:** Full sector/tier/parameter breakdown
2. **Note 2 — Regime Scaling (v1):** Expect FAIL (same as crypto)
3. **Note 3 — Vol Gating (v2):** Threshold may need tuning for lower-vol equities
4. **Notes 4-6 — Filter tournament, deep analysis, hold time**
5. **Notes 7-9 — Shorting (key question: does equity upward drift kill short edge?)**
6. **Notes 10-12 — Equity-specific: sector analysis, market cap, crypto vs equities comparison**

---

*Pipeline is running autonomously. Next note when 467/467 complete.*
