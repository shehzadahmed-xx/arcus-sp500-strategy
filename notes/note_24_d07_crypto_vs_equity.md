# Note 24: D07 — Crypto vs Equities Head-to-Head

**Date:** 2026-03-14
**Test:** D07 (PASSED, 0.0 min — reads pre-computed data)

---

## Side-by-Side Comparison

| Metric | Crypto (28 assets) | Equities (467 stocks) |
|--------|--------------------|-----------------------|
| Assets | 28 | 467 |
| Profitability | 96% | 91.6% |
| Median Calmar (≥5 trades) | 12.7 | 8.8 |
| Avg trades/asset | 63 | 9.8 |
| Avg buy threshold | 4.3% | 6.5% |
| Avg sell threshold | 2.1% | 4.8% |
| Avg EMA period | 227 | 245 |
| Buy/sell ratio | 4:1 | ~1.3:1 |
| Cross-asset correlation | 0.624 | 0.006 |
| Effective independent bets | 8 | 52.9 |
| Short profitable % | 96% | 68.5% |
| Win rate | 44-46% | 63.5% |
| LS OOS Calmar | 7.4 | TBD (portfolio) |
| Overfit ratio | 2.3× | 1.58× |

## Interpretation

The DC algorithm produces two structurally different strategies:

**Crypto mode:** High-frequency trend-follower. 4:1 asymmetric thresholds. 44% win rate, 130 trades, payoff from letting winners run and cutting losers fast. High cross-correlation (0.624) means portfolio diversification is limited.

**Equity mode:** Low-frequency swing trader. ~1:1 symmetric thresholds. 63.5% win rate, 13 trades, payoff from high precision. Near-zero cross-correlation (0.006) means portfolio diversification is massive.

**The algorithm adapts its behavior to the market it's fed.** This is the deepest confirmation that DC+VWAP-EMA is a general-purpose regime detector, not a directional predictor.

**For the fund:** Two independent alpha streams. Crypto for absolute return (higher individual Calmar), equities for risk-adjusted return (higher Sharpe, lower DD through diversification). Combined, they provide genuine multi-asset diversification.
