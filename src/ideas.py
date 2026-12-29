"""Ideas: each anomaly type from scout.py gets turned into one exact,
mechanical strategy -- entry trigger, stop, target, max holding period, and
a plain statement of who the losing side of the trade is and why. This is
the "Reason" gate's raw material (src/skeptic.py) -- no idea reaches the
backtester without one.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class StrategyDef:
    name: str
    anomaly_column: str  # which scout.py signal triggers this
    direction: str  # "long" or "short"
    stop_pct: float  # stop distance from entry, as a fraction of entry price
    target_pct: float | None  # take-profit distance; None = time-exit only
    max_holding_days: int
    reason: str  # why this should have edge
    losing_side: str  # who is on the other side of this trade, and why they lose


CANDIDATE_STRATEGIES: list[StrategyDef] = [
    StrategyDef(
        name="volume_spike_breakout_continuation",
        anomaly_column="volume_spike",
        direction="long",
        stop_pct=0.05,
        target_pct=0.10,
        max_holding_days=10,
        reason=(
            "A volume surge well above a name's own 20-day average often marks "
            "the start of institutional accumulation or a real news-driven "
            "re-rating, not noise -- the move that created the spike tends to "
            "continue for days, not reverse immediately."
        ),
        losing_side=(
            "Short-term traders who fade the spike expecting an immediate "
            "blow-off top, and existing holders who sell into the volume out "
            "of habit rather than any new information, are on the other side "
            "of a continuation that actually follows through."
        ),
    ),
    StrategyDef(
        name="gap_down_mean_reversion",
        anomaly_column="gap_down",
        direction="long",
        stop_pct=0.04,
        target_pct=0.05,
        max_holding_days=5,
        reason=(
            "A single-day gap down of 3%+ with no accompanying volume-spike "
            "anomaly (i.e. not a volume-confirmed breakdown) is more often "
            "panic or forced selling (stop runs, index rebalancing, thin "
            "pre-market liquidity) than a genuine repricing, and tends to "
            "partially retrace within a few sessions."
        ),
        losing_side=(
            "Panic sellers who dump into the gap without re-checking whether "
            "the news justifies the full move are the losing side when the "
            "price mean-reverts back toward the prior close."
        ),
    ),
    StrategyDef(
        name="volatility_expansion_short_continuation",
        anomaly_column="volatility_expansion_down",
        direction="short",
        stop_pct=0.04,
        target_pct=0.06,
        max_holding_days=5,
        reason=(
            "A daily range more than 2.5x the recent 20-day average range, on "
            "a down day, often marks the start of a liquidation cascade or a "
            "genuine regime shift (bad earnings, guidance cut) rather than a "
            "one-day shock that's immediately over -- these tend to see "
            "follow-through selling over the next few sessions."
        ),
        losing_side=(
            "Dip-buyers who step in on day one assuming the worst is already "
            "priced in are the losing side when the selling continues; "
            "they're catching a falling knife too early."
        ),
    ),
    StrategyDef(
        name="new_52w_high_momentum",
        anomaly_column="new_52w_high",
        direction="long",
        stop_pct=0.05,
        target_pct=0.09,
        max_holding_days=10,
        reason=(
            "A stock closing above its own prior 252-session high has cleared "
            "every seller who was waiting to get out at the old high -- with "
            "that overhead supply gone, the well-documented 52-week-high "
            "momentum effect (George & Hwang 2004) shows these breakouts tend "
            "to keep running over the following weeks rather than reverse."
        ),
        losing_side=(
            "Traders anchored to the old 52-week high as a resistance level "
            "sell into the breakout expecting an immediate rejection, and "
            "profit-takers from the prior range exit too early -- both are on "
            "the wrong side when the breakout actually continues."
        ),
    ),
    StrategyDef(
        name="new_52w_low_breakdown",
        anomaly_column="new_52w_low",
        direction="short",
        stop_pct=0.05,
        target_pct=0.08,
        max_holding_days=10,
        reason=(
            "A stock closing below its own prior 252-session low has broken "
            "every support level long-term holders were anchored to -- forced "
            "and discretionary selling (stop-losses, index/fund rebalancing "
            "away from new lows) tends to continue for sessions after the "
            "break, the same momentum-continuation mechanism as a new high, "
            "mirrored to the downside."
        ),
        losing_side=(
            "Bargain hunters who buy the new low assuming it marks a bottom, "
            "and longer-term holders refusing to sell at a fresh low out of "
            "anchoring to their own cost basis, are the losing side when the "
            "breakdown continues rather than immediately reversing."
        ),
    ),
    StrategyDef(
        name="down_streak_reversal",
        anomaly_column="down_streak_3",
        direction="long",
        stop_pct=0.04,
        target_pct=0.06,
        max_holding_days=5,
        reason=(
            "Three or more consecutive down closes with no single anomalous "
            "event behind them (no volume spike, no outsized gap) typically "
            "reflects gradual, uninformed selling drift rather than a real "
            "repricing -- this grinding-decline pattern is the classic "
            "short-horizon contrarian effect (Lehmann 1990, Jegadeesh 1990) "
            "and has historically partially reverted within days."
        ),
        losing_side=(
            "Trend-followers who keep adding to short positions purely "
            "because the stock has been falling several days running, and "
            "momentum chasers shorting the streak itself rather than any new "
            "information, are on the other side when the streak snaps back."
        ),
    ),
    StrategyDef(
        name="mean_reversion_extreme",
        anomaly_column="mean_reversion_extreme",
        direction="long",
        stop_pct=0.04,
        target_pct=0.07,
        max_holding_days=5,
        reason=(
            "A close more than 2.5 standard deviations below its own trailing "
            "20-day average is a statistically rare dislocation from a name's "
            "recent range -- absent a separate triggering catalyst (no "
            "volume spike or large gap, which are their own distinct "
            "strategies), this kind of extreme has historically been "
            "followed by a partial reversion toward the mean over the next "
            "few sessions."
        ),
        losing_side=(
            "Systematic and forced sellers (stop-loss cascades, index "
            "rebalancing flows unrelated to any company-specific news) who "
            "push price to a statistical extreme without a genuine repricing "
            "catalyst are the losing side when price reverts back toward its "
            "recent average."
        ),
    ),
    StrategyDef(
        name="volume_confirmed_gap_down_continuation",
        anomaly_column="volume_confirmed_gap_down",
        direction="short",
        stop_pct=0.045,
        target_pct=0.07,
        max_holding_days=5,
        reason=(
            "A 3%+ gap down accompanied by a same-day volume spike (3x the "
            "20-day average) is a genuine, high-conviction information event, "
            "not noise or a thin-liquidity stop run -- unlike an unconfirmed "
            "gap (this desk's own gap_down_mean_reversion strategy), real "
            "participation behind the size of the move signals conviction "
            "that has historically continued rather than immediately reverted."
        ),
        losing_side=(
            "Bargain hunters who buy any gap down on the assumption that all "
            "gaps overreact, without checking whether real volume confirms "
            "genuine information behind the move, are on the losing side when "
            "a volume-confirmed breakdown continues on conviction instead."
        ),
    ),
    StrategyDef(
        name="streak_and_extreme_reversal",
        anomaly_column="streak_and_extreme",
        direction="long",
        stop_pct=0.04,
        target_pct=0.07,
        max_holding_days=5,
        reason=(
            "When a name is both on a 3+ day consecutive down streak AND "
            "more than 2.5 standard deviations below its own trailing "
            "20-day average on the same bar, two independently-measured "
            "oversold signals (a momentum-based count and a statistical "
            "deviation) agree at once -- a stronger, doubly-confirmed "
            "dislocation than either signal shows alone (both already tested "
            "on their own as down_streak_reversal and mean_reversion_extreme)."
        ),
        losing_side=(
            "Traders who avoid or short the name purely because it looks "
            "broken on both a momentum basis (the losing streak) and a "
            "statistical basis (the extreme deviation), without recognizing "
            "that this double confirmation has historically meant an even "
            "more exhausted seller base, are on the losing side of the bounce."
        ),
    ),
    StrategyDef(
        name="dip_in_uptrend_reversal",
        anomaly_column="dip_in_uptrend",
        direction="long",
        stop_pct=0.04,
        target_pct=0.08,
        max_holding_days=7,
        reason=(
            "A statistical-extreme dip (mean_reversion_extreme) that happens "
            "while the stock is still above its own prior 200-day average is "
            "a pullback inside an intact longer-term uptrend, not a name in "
            "a structural decline -- a regime filter on an existing trigger "
            "rather than another anomaly ANDed on top, betting that dips "
            "bought with the longer trend behind them revert more reliably "
            "than the same statistical dip bought indiscriminately."
        ),
        losing_side=(
            "Traders who treat every statistical extreme the same regardless "
            "of the longer-term trend context, buying dips in names already "
            "in a structural downtrend just as readily as ones still in an "
            "uptrend, are on the losing side when the no-filter version's "
            "downtrend dips keep falling while this filtered version's don't."
        ),
    ),
]
