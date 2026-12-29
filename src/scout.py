"""Scout: turns raw daily OHLCV bars into anomaly signals.

Every column added here is computed using only data available as of its own
row's close (rolling stats are shifted by one day before comparing against
today) -- "signals use closed bars only," per playbook.md. These same signal
columns are used both for tonight's human-readable scan (what's anomalous
right now) and for backtesting (how often has this anomaly type occurred,
historically, and what happened after).
"""

import pandas as pd

ANOMALY_COLUMNS = [
    "volume_spike",
    "gap_down",
    "volatility_expansion_down",
    "new_52w_high",
    "new_52w_low",
    "down_streak_3",
    "mean_reversion_extreme",
    "volume_confirmed_gap_down",
    "streak_and_extreme",
    "dip_in_uptrend",
]


def bars_to_df(bars: list[dict]) -> pd.DataFrame:
    df = pd.DataFrame(bars)
    df["date"] = pd.to_datetime(df["date"])
    return df.sort_values("date").reset_index(drop=True)


def compute_signals(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()

    out["avg_volume_20"] = out["volume"].rolling(20).mean().shift(1)
    out["volume_spike"] = out["volume"] > 3.0 * out["avg_volume_20"]

    out["prev_close"] = out["close"].shift(1)
    out["gap_pct"] = (out["open"] - out["prev_close"]) / out["prev_close"]
    out["gap_down"] = out["gap_pct"] < -0.03

    out["daily_range_pct"] = (out["high"] - out["low"]) / out["prev_close"]
    out["range_avg_20"] = out["daily_range_pct"].rolling(20).mean().shift(1)
    out["down_day"] = out["close"] < out["prev_close"]
    out["volatility_expansion_down"] = (
        (out["daily_range_pct"] > 2.5 * out["range_avg_20"]) & out["down_day"]
    )

    # Prior-252-session high/low, shifted so today's own close never counts
    # toward its own baseline -- "new" means exceeding what was already on
    # the books before today, same pattern as avg_volume_20/range_avg_20.
    out["rolling_high_252"] = out["close"].shift(1).rolling(252).max()
    out["new_52w_high"] = out["close"] > out["rolling_high_252"]

    out["rolling_low_252"] = out["close"].shift(1).rolling(252).min()
    out["new_52w_low"] = out["close"] < out["rolling_low_252"]

    # Consecutive down-day count ending today (inclusive) -- resets to 0 on
    # any up day, counts up on each down day. Only ever looks at today's and
    # past down_day values, so it's no-lookahead by construction. (Grouping
    # by cumcount() of the whole group off by one here -- the up-day that
    # resets the streak occupies position 0 in its own group, so the first
    # real down day after it would read 2, not 1. Summing down_day within
    # each reset-bounded group avoids that: the reset row contributes 0.)
    down_int = out["down_day"].astype(int)
    out["down_streak"] = down_int.groupby((down_int == 0).cumsum()).cumsum()
    out["down_streak_3"] = out["down_streak"] >= 3

    # Z-score of today's close vs. the trailing 20-day mean/std, both
    # shifted so today's own close never counts toward its own baseline --
    # same pattern as avg_volume_20/range_avg_20 above.
    out["ma_20"] = out["close"].shift(1).rolling(20).mean()
    out["std_20"] = out["close"].shift(1).rolling(20).std()
    out["z_score"] = (out["close"] - out["ma_20"]) / out["std_20"]
    out["mean_reversion_extreme"] = out["z_score"] < -2.5

    # Compound/confirmation signals: two independent anomalies co-occurring
    # on the same bar, as a structurally different lever from every single-
    # trigger strategy above -- each component column is already no-
    # lookahead by construction, so ANDing them stays no-lookahead too.
    out["volume_confirmed_gap_down"] = out["gap_down"] & out["volume_spike"]
    out["streak_and_extreme"] = out["down_streak_3"] & out["mean_reversion_extreme"]

    # Trend/regime filter: a structurally different lever from a pure
    # confirmation AND -- gates an existing reversion trigger by the
    # longer-term trend context instead of combining two anomalies of the
    # same kind. 200-day MA shifted so today's close never counts toward
    # its own baseline, same pattern as every other baseline above.
    out["ma_200"] = out["close"].shift(1).rolling(200).mean()
    out["above_200ma"] = out["close"] > out["ma_200"]
    out["dip_in_uptrend"] = out["mean_reversion_extreme"] & out["above_200ma"]

    return out


def scan_tonight(symbol_bars: dict[str, list[dict]]) -> list[dict]:
    """What's anomalous as of the most recent bar, per symbol -- the raw
    material for research/scan.md. Not used for sizing or trading decisions
    on its own; see ideas.py / backtest.py for the actual, testable rules."""
    tonight = []
    for symbol, bars in sorted(symbol_bars.items()):
        if len(bars) < 260:
            continue
        df = compute_signals(bars_to_df(bars))
        last = df.iloc[-1]
        for col in ANOMALY_COLUMNS:
            val = last.get(col)
            if bool(val) and not pd.isna(val):
                tonight.append(
                    {"symbol": symbol, "date": str(last["date"].date()), "anomaly": col}
                )
    return tonight
