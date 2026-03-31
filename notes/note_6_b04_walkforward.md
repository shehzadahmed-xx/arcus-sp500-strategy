# Note 6: B04 — Walk-Forward Validation (Decision Gate)

**Date:** 2026-03-14
**Test:** B04 (Critical gate — PASSED)
**Runtime:** 785 seconds (13.1 min)
**Crypto equivalent:** Note 9 (Walk-Forward Mode Selection)

---

## What We Tested

Walk-forward validation: 15-month train, 9-month test. Test all 4 configs (LO, LO_VG, LS, LS_VG) in-sample, then validate out-of-sample. Also test oracle mode selection (pick best IS mode per stock) and sector heuristic. 452 stocks completed.

This is the DECISION GATE — determines which strategy configuration to deploy.

## Results

### B04.1 — All-Config OOS Comparison

| Config | Avg OOS Return | % Profitable OOS |
|--------|---------------|-----------------|
| **LS** | **14.1%** | **74.2%** |
| LS_VG | 13.5% | 73.2% |
| LO | 10.9% | 69.8% |
| LO_VG | 10.0% | 68.3% |

LS wins on OOS return AND OOS profitability. This is surprising given B01 showed LO is better for 69% of individual stocks in-sample.

### B04.2 — Overfit Ratios (IS → OOS)

| Config | Overfit Ratio | Interpretation |
|--------|--------------|----------------|
| LO | 1.69× | Moderate |
| LO_VG | 1.67× | Moderate |
| LS | 1.58× | **Lowest** |
| LS_VG | 1.54× | **Lowest** |

LS has the LOWEST overfit ratio. Adding shorts doesn't increase overfitting — it reduces it. The short component adds genuine information that generalizes out-of-sample.

Compare to crypto: 2.3× overfit ratio. Equities at 1.54-1.69× are substantially more robust.

### B04.6 — Oracle Mode Selection

If we could perfectly pick the best IS mode per stock:
- Oracle OOS return: 12.5%
- Oracle overfit ratio: **6.44×** (MASSIVE overfitting)

Mode distribution of oracle picks:
| Mode | % Selected |
|------|-----------|
| LO | 64.2% |
| LS | 28.3% |
| LS_VG | 5.5% |
| LO_VG | 2.0% |

**The oracle UNDERPERFORMS blanket LS** (12.5% vs 14.1%). Per-stock mode selection overfits at 6.44× — choosing the best IS mode doesn't translate out-of-sample. This is the same finding as crypto Note 9: the "optimal" per-stock choice is noise.

### B04.7 — Final Strategy Comparison

| Strategy | Avg OOS Return |
|----------|---------------|
| **All LS** | **14.8%** |
| All LS+VG | 14.2% |
| Sector heuristic | 14.1% |
| Oracle | 12.5% |
| All LO | 11.6% |
| All LO+VG | 11.3% |

**WINNER: All LS at 14.8% average OOS return.**

## The Equity Paradox (Inverse of Crypto)

In crypto:
- Individual level: LS wins (96% of assets)
- Portfolio level: LO wins (Sharpe 5.53 vs 4.26, DD 1.4% vs 4.9%)
- Reason: shorts create correlated positions during crashes

In equities:
- Individual level: **LO wins** (69% of assets)
- **OOS average: LS wins** (14.8% vs 11.6%)
- Reason: the 31% of stocks where LS wins have LARGE gains that more than compensate

This is a different paradox. LS loses on most stocks but wins on average because the short component's gains, when they hit, are outsized. The equity risk premium makes shorts rarer winners but bigger winners when they work (because they're catching genuine reversals against the drift).

**But we don't yet know the PORTFOLIO-LEVEL answer.** The near-zero cross-correlation (0.006) from A05 suggests that the crypto paradox (shorts create correlated positions) may NOT apply to equities. Test D03 (portfolio equity curve) will be definitive.

## Decision

**Deploy LS for equities** — same conclusion as crypto, but for different reasons:
- Crypto: LS wins individually, LO wins portfolio (diversification argument)
- Equities: LO wins individually, LS wins on OOS average (upside asymmetry argument)

The portfolio-level test (D03) is now the most important remaining test. If LS maintains its advantage at the portfolio level (plausible given near-zero correlation), then equities should be deployed as LS. If the crypto paradox repeats despite low correlation, then LO.

---

## Key Numbers

| Metric | Value | Crypto Comparison |
|--------|-------|-------------------|
| Best OOS config | All LS (14.8%) | All LS (Calmar 7.4) |
| Overfit ratio (LS) | 1.58× | 2.3× |
| Oracle overfit | 6.44× | ~6× |
| Per-stock mode selection | Fails (oracle < blanket) | Fails (same) |
| OOS profitable (LS) | 74.2% | ~85% |
