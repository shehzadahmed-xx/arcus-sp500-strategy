# Note 2: A01 — Full Baseline Analysis

**Date:** 2026-03-14
**Test:** A01 (Critical gate — PASSED)
**Runtime:** 214 seconds
**Crypto equivalent:** Note 1 (DC Strategy Analysis)

---

## Results

### Overall Pipeline

| Metric | Value |
|--------|-------|
| Stocks processed | 467 |
| Completed | 461 |
| Failed | 6 |
| Profitable (IS) | 428/467 (91.6%) |
| Deploy-ready | 102 |
| Median Calmar | 8.77 |
| Median DD | 3.61% |
| Mean return | 43.63% |

91.6% of S&P 500 stocks are profitable in-sample with DC+VWAP-EMA. This is lower than crypto (100%) but still remarkably high for a single strategy on 467 diverse stocks.

### Sector Breakdown

| Sector | N | Profitable | Hit Rate | Med Calmar | Avg Ret | Top Stock |
|--------|---|-----------|----------|------------|---------|-----------|
| Materials | 30 | 30 | **100%** | 5.99 | 43.2% | LIN |
| Utilities | 24 | 24 | **100%** | 10.02 | 36.8% | CMS |
| Technology | 61 | 60 | 98.4% | 11.87 | 79.1% | MSFT |
| Energy | 31 | 30 | 96.8% | 4.59 | 35.6% | WMB |
| Consumer Disc | 51 | 48 | 94.1% | 7.70 | 50.9% | ORLY |
| Real Estate | 32 | 30 | 93.8% | 8.98 | 24.8% | WELL |
| Industrials | 61 | 56 | 91.8% | 10.67 | 46.7% | RTX |
| Financials | 70 | 62 | 88.6% | 12.95 | 35.8% | GL |
| Communication | 23 | 20 | 87.0% | 15.52 | 70.9% | GOOGL |
| Health Care | 55 | 47 | 85.5% | 6.34 | 26.2% | JNJ |
| Consumer Staples | 29 | 21 | **72.4%** | 3.82 | 14.1% | K |

Consumer Staples is the weakest sector (72.4%) — makes sense, these are stable dividend stocks with minimal regime changes.

### Market Cap Tier Breakdown

| Tier | N | Hit Rate | Med Calmar | Avg Trades |
|------|---|----------|------------|------------|
| Mega | 31 | 96.8% | 15.71 | 7.2 |
| Large | 361 | 92.5% | 8.98 | 9.6 |
| Mid | 75 | 85.3% | 5.98 | 12.2 |

Mega-caps work best (96.8% profitable, highest median Calmar). They have the deepest order books and most liquid markets — cleaner price action for DC to read. Mid-caps have more noise, lower hit rate, but more trades.

### Year 1 vs Year 2 (Overfit Check)

| Period | Avg Return | Median Return | % Profitable |
|--------|-----------|---------------|-------------|
| Year 1 | 14.8% | 11.5% | 82.1% |
| Year 2 | 26.6% | 17.8% | 90.5% |

**Overfit ratio: 0.94x** (Y1 median Calmar / Y2 median Calmar)

This is extraordinary. Crypto had 2.3x overfit ratio. Equities at 0.94x means **Year 2 is actually slightly better than Year 1** — the strategy is not overfitting, it's genuinely robust. The equity market in 2025 may have had more favorable regime transitions than 2024, but the directional signal is clear: no degradation over time.

### Vol vs Alpha

- Vol vs Calmar: r = -0.049 (p = 0.76) — **no relationship**
- Vol vs Return: r = 0.644 (p = 0.0000) — **strong positive**

Higher volatility stocks produce higher returns but NOT higher risk-adjusted returns. The DC algorithm captures more total return from volatile stocks, but drawdowns scale proportionally. The Calmar is vol-independent.

### 71 Artifact Stocks

71 stocks have inflated Calmars (>1000) due to near-zero drawdowns and <10 trades. These are statistical artifacts — a stock with 3 winning trades and 0.01% max DD shows Calmar = 50,000. Filtering these is important for honest analysis.

---

## Key Takeaway

The baseline confirms: DC+VWAP-EMA works broadly on US equities (91.6% profitable). The 0.94x overfit ratio is the strongest robustness signal we've seen — better than crypto. The strategy is not overfitting; it's finding genuine regime transitions in equity prices. Mega-caps and high-vol stocks are the sweet spot.
