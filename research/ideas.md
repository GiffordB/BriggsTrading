# Ideas under test

## volume_spike_breakout_continuation (long)
- Trigger: volume_spike
- Stop: 5.0%, Target: 10.0%, max hold: 10d
- Reason: A volume surge well above a name's own 20-day average often marks the start of institutional accumulation or a real news-driven re-rating, not noise -- the move that created the spike tends to continue for days, not reverse immediately.
- Losing side: Short-term traders who fade the spike expecting an immediate blow-off top, and existing holders who sell into the volume out of habit rather than any new information, are on the other side of a continuation that actually follows through.

## gap_down_mean_reversion (long)
- Trigger: gap_down
- Stop: 4.0%, Target: 5.0%, max hold: 5d
- Reason: A single-day gap down of 3%+ with no accompanying volume-spike anomaly (i.e. not a volume-confirmed breakdown) is more often panic or forced selling (stop runs, index rebalancing, thin pre-market liquidity) than a genuine repricing, and tends to partially retrace within a few sessions.
- Losing side: Panic sellers who dump into the gap without re-checking whether the news justifies the full move are the losing side when the price mean-reverts back toward the prior close.

## volatility_expansion_short_continuation (short)
- Trigger: volatility_expansion_down
- Stop: 4.0%, Target: 6.0%, max hold: 5d
- Reason: A daily range more than 2.5x the recent 20-day average range, on a down day, often marks the start of a liquidation cascade or a genuine regime shift (bad earnings, guidance cut) rather than a one-day shock that's immediately over -- these tend to see follow-through selling over the next few sessions.
- Losing side: Dip-buyers who step in on day one assuming the worst is already priced in are the losing side when the selling continues; they're catching a falling knife too early.

## new_52w_high_momentum (long)
- Trigger: new_52w_high
- Stop: 5.0%, Target: 9.0%, max hold: 10d
- Reason: A stock closing above its own prior 252-session high has cleared every seller who was waiting to get out at the old high -- with that overhead supply gone, the well-documented 52-week-high momentum effect (George & Hwang 2004) shows these breakouts tend to keep running over the following weeks rather than reverse.
- Losing side: Traders anchored to the old 52-week high as a resistance level sell into the breakout expecting an immediate rejection, and profit-takers from the prior range exit too early -- both are on the wrong side when the breakout actually continues.

## new_52w_low_breakdown (short)
- Trigger: new_52w_low
- Stop: 5.0%, Target: 8.0%, max hold: 10d
- Reason: A stock closing below its own prior 252-session low has broken every support level long-term holders were anchored to -- forced and discretionary selling (stop-losses, index/fund rebalancing away from new lows) tends to continue for sessions after the break, the same momentum-continuation mechanism as a new high, mirrored to the downside.
- Losing side: Bargain hunters who buy the new low assuming it marks a bottom, and longer-term holders refusing to sell at a fresh low out of anchoring to their own cost basis, are the losing side when the breakdown continues rather than immediately reversing.

## down_streak_reversal (long)
- Trigger: down_streak_3
- Stop: 4.0%, Target: 6.0%, max hold: 5d
- Reason: Three or more consecutive down closes with no single anomalous event behind them (no volume spike, no outsized gap) typically reflects gradual, uninformed selling drift rather than a real repricing -- this grinding-decline pattern is the classic short-horizon contrarian effect (Lehmann 1990, Jegadeesh 1990) and has historically partially reverted within days.
- Losing side: Trend-followers who keep adding to short positions purely because the stock has been falling several days running, and momentum chasers shorting the streak itself rather than any new information, are on the other side when the streak snaps back.

## mean_reversion_extreme (long)
- Trigger: mean_reversion_extreme
- Stop: 4.0%, Target: 7.0%, max hold: 5d
- Reason: A close more than 2.5 standard deviations below its own trailing 20-day average is a statistically rare dislocation from a name's recent range -- absent a separate triggering catalyst (no volume spike or large gap, which are their own distinct strategies), this kind of extreme has historically been followed by a partial reversion toward the mean over the next few sessions.
- Losing side: Systematic and forced sellers (stop-loss cascades, index rebalancing flows unrelated to any company-specific news) who push price to a statistical extreme without a genuine repricing catalyst are the losing side when price reverts back toward its recent average.

## volume_confirmed_gap_down_continuation (short)
- Trigger: volume_confirmed_gap_down
- Stop: 4.5%, Target: 7.0%, max hold: 5d
- Reason: A 3%+ gap down accompanied by a same-day volume spike (3x the 20-day average) is a genuine, high-conviction information event, not noise or a thin-liquidity stop run -- unlike an unconfirmed gap (this desk's own gap_down_mean_reversion strategy), real participation behind the size of the move signals conviction that has historically continued rather than immediately reverted.
- Losing side: Bargain hunters who buy any gap down on the assumption that all gaps overreact, without checking whether real volume confirms genuine information behind the move, are on the losing side when a volume-confirmed breakdown continues on conviction instead.

## streak_and_extreme_reversal (long)
- Trigger: streak_and_extreme
- Stop: 4.0%, Target: 7.0%, max hold: 5d
- Reason: When a name is both on a 3+ day consecutive down streak AND more than 2.5 standard deviations below its own trailing 20-day average on the same bar, two independently-measured oversold signals (a momentum-based count and a statistical deviation) agree at once -- a stronger, doubly-confirmed dislocation than either signal shows alone (both already tested on their own as down_streak_reversal and mean_reversion_extreme).
- Losing side: Traders who avoid or short the name purely because it looks broken on both a momentum basis (the losing streak) and a statistical basis (the extreme deviation), without recognizing that this double confirmation has historically meant an even more exhausted seller base, are on the losing side of the bounce.

## dip_in_uptrend_reversal (long)
- Trigger: dip_in_uptrend
- Stop: 4.0%, Target: 8.0%, max hold: 7d
- Reason: A statistical-extreme dip (mean_reversion_extreme) that happens while the stock is still above its own prior 200-day average is a pullback inside an intact longer-term uptrend, not a name in a structural decline -- a regime filter on an existing trigger rather than another anomaly ANDed on top, betting that dips bought with the longer trend behind them revert more reliably than the same statistical dip bought indiscriminately.
- Losing side: Traders who treat every statistical extreme the same regardless of the longer-term trend context, buying dips in names already in a structural downtrend just as readily as ones still in an uptrend, are on the losing side when the no-filter version's downtrend dips keep falling while this filtered version's don't.
