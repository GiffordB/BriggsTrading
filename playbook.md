# BriggsTrading Playbook

## Mandate (one line)
Scan liquid US stocks nightly for statistically real, cost-surviving edges, paper-trade
only the ones that survive adversarial testing, and say "no trade" when nothing clears
the bar.

## What we trade
- **Markets:** US equities only, via Alpaca (paper account). No crypto, no options.
- **Universe:** a fixed list of ~216 US stocks (`src/universe.py`): a ~154-name
  large-cap tier plus a ~62-name mid/small-cap tier, added 2026-12-28 once three
  independent anomaly types all landed at the same thin edge (~0.04-0.07 mean R)
  on the large-cap tier alone -- consistent with large, heavily-covered names
  being the most efficiently priced part of the market. Not the literal "whole
  market" -- names outside this list are never scanned, which keeps data volume
  and backtest time bounded. Revisit the list only deliberately, not as a
  reaction to one bad week.
- **Timeframe:** swing trades. Entries and exits on daily bars, typical holding period
  days to a couple of weeks. No intraday/scalping.
- **Setups per morning:** 1-2 new entries max, whatever the shortlist says -- never more,
  even if more look tempting.

## Paper capital and risk (independent of the strategy's own signal)
- **Paper capital:** whatever the Alpaca paper account currently holds (no fixed
  number hardcoded -- `risk_guard.py` reads live equity each run).
- **Risk per trade:** 1% of equity, sized from the stop distance (not a flat
  dollar amount) -- see EV math below.
- **Daily loss limit:** -3% realized on the day halts all new entries until the
  next UTC day. Existing positions and their stops are untouched.
- **Drawdown kill switch:** -15% below the account's 3-month equity peak halts
  everything -- new entries AND it stops touching existing positions too, until
  a human looks at it.
- **Max leverage:** 2x. **Shorting:** allowed, same risk rules as longs.
- **Correlation cap:** total open risk across positions that tend to move
  together counts as one bet; total open risk across the whole book stays
  under 3% of equity.

## Time zone
US Eastern, matching market hours and the official CPI/FOMC release calendar.
The "morning brief" means before the 9:30am ET open; the nightly research run
means after the 4pm ET close.

## The pipeline (see src/research_pipeline.py and src/execution.py)
1. **Scout** (after close): scan the universe for anomalies -- volume spikes,
   gaps, volatility expansion, momentum extremes vs. each name's own history.
2. **Ideas**: turn each anomaly type into an exact, mechanical strategy (entry
   trigger, stop, target/exit rule, holding period, and who the losing side of
   the trade is and why).
3. **Quant**: backtest each idea over real historical daily bars with modeled
   commission, spread and slippage -- no frictionless backtests.
4. **Skeptic**: every idea must pass all 7 gates (see src/skeptic.py) --
   Reason, Costs (2x stress), Out-of-sample, Robustness, Luck check (Monte
   Carlo), Baseline comparison, Sample size. Most ideas die here. That's the
   system working, not failing. The Luck check's bar tightens on its own as
   the desk tries more strategies over its lifetime (Bonferroni-style: 5% /
   N strategies ever tested, tracked in `research/tested_strategies.json`)
   -- a fixed bar gets easier to clear by chance the more things you try,
   so it isn't fixed here either.
5. **Rank**: survivors are scored 0-10 (Evidence/Fit/Trade quality). Only
   scores of 8+ make the morning shortlist.
6. **Execute** (before open): read the shortlist, size each entry by risk
   (1% of equity / stop distance, capped by a fraction of Kelly), check the
   independent risk guard (daily loss, drawdown, exposure, concentration),
   and submit paper orders via Alpaca. No shortlist survivors some mornings
   is a valid, expected outcome -- "no trade" is the answer when nothing
   clears the bar.

## Where everything lives
- `playbook.md` -- this file.
- `research/scan.md` -- last night's raw anomalies.
- `research/ideas.md` -- hypotheses waiting on/that went through backtest.
- `research/killed.md` -- every idea that failed a gate, and which one, so it
  isn't re-tried blind.
- `research/shortlist.md` -- today's survivors, scored, with the evidence.
- `research/strategies/` -- one file per strategy definition (mechanical rules).
- `research/backtests/` -- one JSON result per backtest run, with gate results.
- `research/calibration.json` -- predicted vs. realized R per strategy, once
  enough trades have closed to say anything (`src/calibration.py`). Flag-only:
  surfaces an "underperforming" strategy for a human to act on; never demotes
  one automatically.
- `research/scan_history.json` -- a rolling log of the last 30 nightly runs'
  funnel counts (symbols scanned, anomalies, survivors, shortlisted), used by
  the dashboard's "Recent runs" strip so the desk's activity reads as ongoing,
  not just a single latest snapshot.
- `research/tested_strategies.json` -- permanent, append-only: every distinct
  strategy name ever tested and when it was first seen. Unlike killed.md and
  shortlist.md, which get overwritten each run with only that night's
  results, this never shrinks -- it's the desk's lifetime trial count, used
  by the Luck check gate's Bonferroni adjustment.
- `data/trades.csv` -- every paper trade: entry/exit, size, stop, strategy,
  predicted EV/R, realized R, so predicted vs. realized can be compared later.
- `data/decisions_log.jsonl` -- audit log of every decision (trade or skip),
  shown on the dashboard.

## Autonomy levels
What runs on its own vs. what needs a human, named explicitly. The limits
below are enforced in code/config, not just written down here -- nothing
in the pipeline can grant itself a higher level than what's listed.

- **Level 0 -- Read.** Fetching market data, computing gates/scores, reading
  account state. Always automatic. Inherently safe (nothing is written).
- **Level 1 -- Prepare.** Scout/Ideas/Quant/Skeptic/Rank writing to
  `research/`, and the weekly idea-generation job proposing new candidate
  strategies and pushing them into `src/ideas.py`. Automatic, no approval
  step -- deliberately more autonomous than a strict "draft only" tier,
  because a new idea still has to survive all 7 Skeptic gates and score 8+
  before it can ever trade. The gates are the approval step, not a human
  reading every proposed idea first.
- **Level 2 -- Reversible config.** Changing a repo Variable (risk
  thresholds, `DRY_RUN`, `MAX_SETUPS_PER_MORNING`, etc.). Always manual, via
  GitHub Settings -- no code path in this repo writes to repo
  Variables/secrets. Nothing automated attempts this.
- **Level 3 -- Trade.** The bot opening a position within its own sized
  risk, once `DRY_RUN=false`. **Automatic, not per-trade-approved** -- this
  is the one place this system is more autonomous than a cautious default
  would suggest. The justification is that the approval already happened
  upstream and is arguably a higher bar than a human rubber-stamp: 5 years
  of real backtest, 7 adversarial gates, a minimum score. If that bar feels
  wrong, the lever is `DRY_RUN=true` (log intent, never submit) or
  `TRADING_HALTED=true` (stop everything), not a per-trade human check that
  doesn't exist in the code today.
- **Level 4 -- Money / irreversible.** Going from paper to live
  (`ALPACA_PAPER=false`), raising the live-trading confirmation, a new API
  key, a withdrawal. Always human, enforced by `config.py`'s `validate()`
  refusing to start against a live account without the exact string
  `CONFIRM_LIVE_TRADING=I-UNDERSTAND-THIS-IS-REAL-MONEY` set on purpose.
  Alpaca paper accounts also have no real withdrawal capability at all.

## Golden rules
- No reason, no test.
- No passing all 7 gates, no setup.
- No score of 8+, no entry.
- No stop in the system, no trade.
- No positive EV after costs, no entry.
- Real money is never part of this playbook -- this is paper trading only;
  going live is a separate, deliberate, future decision.
