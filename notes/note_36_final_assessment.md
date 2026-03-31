# Note 36: Final Assessment — Three-Division Research Review

**Date:** 2026-03-14
**Scope:** All 3 divisions (Crypto 1-min, Tick Data, S&P 500)
**Total:** 497 assets, 65 tests, 75 notes, 0 successful modifications

---

## 1. What This Research Actually Proved

The algorithm is real. Not "probably works" — it demonstrably works across three structurally different market environments (crypto perps, US equities, precious metal perps) with two years of data on two of them. Most algorithmic strategies collapse the moment you test them outside the original dataset. This one strengthens.

The system has 4 parameters. After 65 attempts to add a 5th, the answer is clear: there is no 5th parameter.

---

## 2. Division by Division

### Crypto (28 assets, 730 days) — The Strongest Division

730 days spans a full bull-bear-recovery cycle. 28 assets separates individual luck from systematic edge.

**Compelling:**
- The 4:1 threshold asymmetry emerging from optimization without being told to is a genuine discovery. The optimizer found the same structural answer across 28 different assets independently.
- Short-only profitable on 27/28 assets. That's not luck. That's direction-agnostic regime detection working exactly as theorized.
- The Five Laws held up across every subsequent test. Laws derived from data that then predict behavior on new data — the scientific method working.
- Walk-forward: 6/6 periods positive.
- Cross-asset correlation 0.624 → ~8 independent bets. Portfolio DD drops from 200+ days to 12-22 days.

**Cautious about:**
- Funding rate drag (~24% estimated annual on LS) modeled but never lived through. If you run LS during a prolonged bull market with 0.03%/8h funding, the math changes significantly. Single biggest unknown.
- $500K capacity ceiling is real and constraining for a fund. At Arcus scale not a concern today, but limits where this goes.
- 2.3× overfit ratio on LS — not alarming, but real-world performance will be ~40% lower than backtest suggests.
- Only one full cycle tested (bull→bear). Multi-year sideways grind untested.

### S&P 500 (467 stocks, 730 days) — The Most Surprising Division

The equity results are the most academically interesting because they're unexpected. Nobody designs a trend-following algorithm for equities and gets a swing trader with 63.5% WR and near-zero cross-correlation. The algorithm discovered something about equity microstructure that wasn't designed in.

**Compelling:**
- 0.006 cross-correlation producing 52.9 effective independent bets is extraordinary. Makes the portfolio Sharpe of 8.92 credible — genuine diversification, not illusion.
- 0.94× overfit ratio — Year 2 slightly better than Year 1. When you fit on year 1 and year 2 is better, the edge is probably real. This almost never happens in quant research.
- Survives 30% crash stress tests, 0.50%/side fee stress tests, 10,000 Monte Carlo shuffles.
- Death zone finding (trades <5d = 11-35% WR, trades 40d+ = 90% WR, N=123) is statistically solid.
- 103 deploy-ready from 467 (22% hit rate) is honest filtering.

**Cautious about:**
- 13 trades/year per stock means wide confidence intervals on individual metrics. Need the portfolio (50+ stocks, 650+ trades/year) for meaningful statistics.
- "Deploy-ready" 103 stocks selected in-sample — most fragile part. Some will underperform out-of-sample by regression to the mean.
- Portfolio Sharpe 8.92 / DD 0.2% needs realistic simulation with capital constraints. Sum of independent backtests overstates returns.
- Living through real equity DC performance now with personal account — that's the only true test.

### Tick Data (2 assets, 43 days) — The Weakest Division by Far

43 days with 11-13 trades per asset is not enough for strong conclusions. Everything in Notes 1-5 is directionally interesting but statistically underpowered.

**Compelling:**
- Cross-division patterns hold: volatility → behavioral mode mapping confirmed. XAG behaves like crypto (trend), PAXG like equities (swing). Theoretically coherent.
- Cost insensitivity at 12× current fee. Structural, not data-dependent.
- Mean-reverting trade outcomes (XAG 80% WR after loss, PAXG 57%) matching equity pattern is consistent.
- Parameter stability at ±20%: 100% profitable for both deployed configs.

**Genuinely worried about:**
- 43 days includes a silver price spike ($64 → $121, +88%). XAG results may capture one extraordinary macro event, not a repeatable edge. A 6.1% annualized daily vol asset moving 88% in 43 days is not a normal period.
- PAXG walk-forward: 50% success. At 1.3 trades/week, 4 OOS folds of 7 days = ~1-2 trades per fold. One trade per fold is a coin flip, not signal detection.
- Funding rates on XAGUSDT/PAXGUSDT unmodeled. With 35-44h avg hold times, meaningful drag.

**Honest assessment:** The tick data research is a good start, not a conclusion. The bugs found and fixed (10× position sizing, double EMA, optimizer not writing config) were more valuable than the strategy signals. Need 90-180 days before findings are statistically credible.

---

## 3. The Single Most Important Finding

**The exit mechanism is untouchable.** Every single test across all three divisions — hold time filter, session gating, vol gating, minimum hold, trailing stops, RSI-dynamic sell — that tried to override or delay the exit made things worse.

The sell threshold is not a profit-taking rule. It's a trend-change detection rule. When the signal says the trend reversed, it's right more often than any override rule.

This is the one finding with highest confidence across all market conditions.

---

## 4. What the Research Is Missing

1. **Live slippage quantification.** Every backtest assumes fill at the bar's close. DC signals often trigger mid-candle on a fast move. Actual fill could be 0.1-0.3% worse than modeled. On a 40-55% WR strategy, this matters.

2. **The funding rate problem is unresolved.** Crypto Note 14 estimates ~24% annual drag. For precious metals, no estimate exists. Funding rate asymmetry (highest when shorts are most profitable) is the strategy's biggest structural risk — acknowledged but not fully modeled.

3. **Correlation regime problem.** Crypto correlation jumps from 0.624 to near-1.0 during crashes. Equity crashes also synchronize. The backtest includes 2022-2024 drawdown periods — but did it include a real panic?

4. **Portfolio-level capacity.** The combined strategy (28 crypto + 103 equities + 2 precious metals) has different capacity than each individually. The research treats them as independent alpha streams, which they may not be during systemic events.

---

## 5. Note on Leverage

The crypto bot was running at 3.5× (406 simulated liquidations in backtest). The tick data bot runs at 5×. The research correctly identified "reduce to 1×" as P0 priority. This pertains to a different crypto deployment context and has been noted separately — not the current S&P 500 or tick data research scope.

---

## 6. Bottom Line

The DC+VWAP-EMA strategy is the most rigorously tested algorithmic framework built from scratch across this research program. Same tests across divisions, no cherry-picking, failures documented alongside wins.

**For Arcus Capital fund use:** S&P 500 division (long-only, top 50 stocks, 1× leverage) is most deployment-ready. 730 days, 467 stocks, 0.006 cross-correlation, stress-tested. Crypto division is second — real edge but funding rates and capacity constraints matter at fund scale.

**Precious metals bots:** Live, correctly implemented, bugs fixed. Run for 90 more days then re-evaluate. Don't make capital allocation decisions on 43 days with one macro event (silver doubling) baked in.

**The right next step isn't more notes** — it's getting the crypto and equity strategies generating real live PnL so there's ground truth to compare against. The backtest is as good as it's going to get. The question now is: does reality match the model?

**The system has 4 parameters. It needs exactly 4 parameters. The research phase is complete. Move to deployment.**

---

*This note covers all 3 divisions. No script — assessment only.*
*Cross-references: Crypto Notes 1-35, Tick Notes 1-5, SP500 Notes 1-35*
