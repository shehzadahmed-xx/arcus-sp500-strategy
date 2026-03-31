"""
research_utils.py — Shared utilities for S&P 500 DC+VWAP-EMA research.

Provides:
    load_cache(symbol)      → pd.DataFrame (1-hour OHLCV from cached parquet)
    load_best_params(symbol) → dict (best optimization params)
    load_master_summary()    → pd.DataFrame (MASTER_SUMMARY.csv)
    get_completed_stocks()   → list[str] (symbols with results)
    STOCK_MAP                → dict (symbol → StockConfig with name/sector/tier)

Usage:
    from research_utils import load_cache, load_best_params, get_completed_stocks
"""

from __future__ import annotations

import json
import sys
import glob
from pathlib import Path

import numpy as np
import pandas as pd

# ── Paths ────────────────────────────────────────────────────────────────────

SP500_DIR    = Path("/Users/shehzad/Desktop/SP500")
MULTI_DIR    = SP500_DIR / "multi_asset"
SUMMARY_CSV  = MULTI_DIR / "MASTER_SUMMARY.csv"

# ── Import engine from a reference stock ──────────────────────────────────────

_ENGINE_PATH = SP500_DIR / "AAPL" / "backtest"
if str(_ENGINE_PATH) not in sys.path:
    sys.path.insert(0, str(_ENGINE_PATH))

from engine import BacktestEngine, Params, Trade, BacktestResult  # noqa: E402
from engine import compute_vwap_ema, compute_dc_signals            # noqa: E402

# ── Import stock metadata ────────────────────────────────────────────────────

if str(MULTI_DIR) not in sys.path:
    sys.path.insert(0, str(MULTI_DIR))

try:
    from sp500_stocks import STOCKS, STOCK_MAP  # noqa: E402
except ImportError:
    STOCKS = []
    STOCK_MAP = {}


# ── Data loading (from cached parquet — NO re-download) ─────────────────────

def load_cache(symbol: str) -> pd.DataFrame:
    """
    Load cached 1-hour OHLCV data for a symbol from parquet files.
    Returns DataFrame with columns: open, high, low, close, volume.
    Index: DatetimeIndex (UTC).
    """
    cache_dir = SP500_DIR / symbol / "backtest" / "cache"
    pattern = str(cache_dir / f"{symbol}_*.parquet")
    files = sorted(glob.glob(pattern))

    if not files:
        raise FileNotFoundError(f"No cache files for {symbol} at {cache_dir}")

    dfs = [pd.read_parquet(f) for f in files]
    df = pd.concat(dfs, axis=0)

    # Clean up
    if df.index.tz is not None:
        df.index = df.index.tz_localize(None)
    df = df[~df.index.duplicated(keep="first")]
    df = df.sort_index()

    # Ensure standard columns
    for col in ["open", "high", "low", "close", "volume"]:
        if col not in df.columns:
            raise ValueError(f"Missing column '{col}' in {symbol} cache")

    return df


def load_best_params(symbol: str) -> dict:
    """Load best optimization params from results/best_params.json."""
    path = SP500_DIR / symbol / "backtest" / "results" / "best_params.json"
    if not path.exists():
        raise FileNotFoundError(f"No best_params.json for {symbol}")

    with open(path) as f:
        data = json.load(f)

    if isinstance(data, list):
        data = data[0]

    return data


def make_params(bp: dict) -> Params:
    """Convert a best_params dict to a Params object."""
    vwap = bp.get("vwap_reset", bp.get("vwap_reset_period", "1D"))
    return Params(
        buy_threshold=bp["buy_threshold"],
        sell_threshold=bp["sell_threshold"],
        ema_period=int(bp["ema_period"]),
        vwap_reset_period=vwap,
    )


def load_master_summary() -> pd.DataFrame:
    """Load MASTER_SUMMARY.csv into a DataFrame."""
    return pd.read_csv(SUMMARY_CSV)


def get_completed_stocks() -> list[str]:
    """Return list of symbols that have completed the pipeline (have best_params.json)."""
    completed = []
    for d in sorted(SP500_DIR.iterdir()):
        if d.is_dir() and (d / "backtest" / "results" / "best_params.json").exists():
            completed.append(d.name)
    return completed


def run_backtest(symbol: str, df: pd.DataFrame, bp: dict) -> BacktestResult:
    """Run baseline backtest with given params on given data."""
    p = make_params(bp)
    engine = BacktestEngine(p)
    return engine.run(df)


def split_data(df: pd.DataFrame, train_months: int = 15):
    """Split data into training and test periods."""
    start = df.index[0]
    split_date = start + pd.DateOffset(months=train_months)
    train = df[df.index < split_date]
    test = df[df.index >= split_date]
    return train, test


# ── Vol regime computation (adapted from crypto engine_multifilter.py) ───────

def compute_vol_regime(
    df: pd.DataFrame,
    vol_window: int = 30,
    vol_lookback: int = 90,
    low_vol_cutoff: float = 0.7,
):
    """
    Compute vol regime classification.

    Parameters
    ----------
    df : DataFrame with 'close' column (1-hour data)
    vol_window : days for rolling std window
    vol_lookback : days for reference vol (rolling mean of current_vol)
    low_vol_cutoff : vol_ratio below this = LOW_VOL

    Returns
    -------
    vol_ratio : pd.Series (same index as df)
    is_low_vol : pd.Series of bool (same index as df)
    """
    # Hourly log returns
    close_h = df["close"]
    log_ret = np.log(close_h / close_h.shift(1)).dropna()

    # Rolling std (window in hours: vol_window days × ~7 market hours/day)
    hours_per_day = 7  # 9:30-16:00 = 6.5h, round up
    window_h = vol_window * hours_per_day
    lookback_h = vol_lookback * hours_per_day

    current_vol = log_ret.rolling(window=window_h, min_periods=window_h // 2).std()
    # Annualize: sqrt(trading hours per year) ≈ sqrt(252 * 6.5) ≈ sqrt(1638) ≈ 40.5
    current_vol = current_vol * np.sqrt(252 * 6.5)

    reference_vol = current_vol.rolling(window=lookback_h, min_periods=lookback_h // 2).mean()

    vol_ratio = (current_vol / reference_vol).reindex(df.index, method="ffill")
    vol_ratio = vol_ratio.fillna(1.0)

    is_low_vol = vol_ratio < low_vol_cutoff

    return vol_ratio, is_low_vol


# ── Pretty printing ─────────────────────────────────────────────────────────

def fmt(val, decimals=2, prefix=""):
    """Format a number with optional prefix."""
    if val is None or (isinstance(val, float) and (np.isnan(val) or np.isinf(val))):
        return "N/A"
    return f"{prefix}{val:,.{decimals}f}"


def print_header(title: str, width: int = 100):
    """Print a section header."""
    print(f"\n{'=' * width}")
    print(f"  {title}")
    print(f"{'=' * width}")


def print_subheader(title: str, width: int = 80):
    """Print a sub-section header."""
    print(f"\n{'─' * width}")
    print(f"  {title}")
    print(f"{'─' * width}")
