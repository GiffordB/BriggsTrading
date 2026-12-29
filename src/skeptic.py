"""Skeptic: tries to kill every idea before it reaches the morning shortlist.
Implements the 7 gates from playbook.md. An idea needs all 7 to pass; most
die here, and that is the system working as intended, not failing.
"""

import random
import statistics
from dataclasses import dataclass, field

from . import vbt_robustness
from .backtest import Trade, run_backtest, run_random_entry_baseline
from .ideas import StrategyDef

MIN_REASON_LEN = 60
MIN_DISTINCT_SYMBOLS = 10
MONTE_CARLO_ITERATIONS = 1000
MONTE_CARLO_PERCENTILE = 5  # worst 5% of resamples
MIN_COMBO_TRADES = 20  # a combo with fewer trades than this doesn't count either way
ROBUSTNESS_PASS_RATE = 0.8  # fraction of valid combos that must show positive mean R


@dataclass(frozen=True)
class GateResult:
    name: str
    passed: bool
    detail: str


@dataclass(frozen=True)
class SkepticReport:
    strategy_name: str
    gates: list[GateResult] = field(default_factory=list)
    trades: list[Trade] = field(default_factory=list)

    @property
    def passed_all(self) -> bool:
        return bool(self.gates) and all(g.passed for g in self.gates)

    @property
    def first_failed(self) -> GateResult | None:
        for g in self.gates:
            if not g.passed:
                return g
        return None


def _mean_r(trades: list[Trade]) -> float:
    return statistics.mean(t.r_multiple for t in trades) if trades else 0.0


def _gate_reason(strategy: StrategyDef) -> GateResult:
    ok = len(strategy.reason) >= MIN_REASON_LEN and len(strategy.losing_side) >= MIN_REASON_LEN
    return GateResult(
        "reason", ok,
        f"reason={len(strategy.reason)} chars, losing_side={len(strategy.losing_side)} chars "
        f"(need >= {MIN_REASON_LEN} each)",
    )


def _gate_costs(
    strategy: StrategyDef, symbol_bars: dict[str, list[dict]], base_trades: list[Trade]
) -> GateResult:
    if not base_trades:
        return GateResult("costs", False, "no trades at base cost")
    stressed = run_backtest(symbol_bars, strategy, cost_multiplier=2.0)
    mean_r_stressed = _mean_r(stressed)
    ok = mean_r_stressed > 0
    return GateResult(
        "costs", ok,
        f"mean R at 2x each symbol's own tier cost = {mean_r_stressed:.3f} ({len(stressed)} trades)",
    )


def _gate_out_of_sample(base_trades: list[Trade]) -> GateResult:
    if len(base_trades) < 10:
        return GateResult("out_of_sample", False, "too few trades to split")
    ordered = sorted(base_trades, key=lambda t: t.entry_date)
    split = int(len(ordered) * 0.7)
    train, test = ordered[:split], ordered[split:]
    mean_train, mean_test = _mean_r(train), _mean_r(test)
    ok = mean_train > 0 and mean_test > 0
    return GateResult(
        "out_of_sample", ok,
        f"train mean R={mean_train:.3f} ({len(train)} trades), "
        f"test mean R={mean_test:.3f} ({len(test)} trades)",
    )


def _gate_robustness(
    strategy: StrategyDef, symbol_bars: dict[str, list[dict]], base_trades: list[Trade]
) -> GateResult:
    """Distinct-symbols check (not carried by 1-2 names), plus a vectorized
    grid sweep over nearby stop/target combinations (src/vbt_robustness.py)
    -- the edge must hold up across a real neighborhood of parameters, not
    just the exact ones chosen, and not just 2 arbitrarily perturbed points.
    """
    distinct_symbols = len({t.symbol for t in base_trades})
    if distinct_symbols < MIN_DISTINCT_SYMBOLS:
        return GateResult(
            "robustness", False,
            f"only {distinct_symbols} distinct symbols traded (need >= {MIN_DISTINCT_SYMBOLS})",
        )

    grid = vbt_robustness.run_grid(strategy, symbol_bars)
    valid = [
        (combo, mean_r)
        for combo, mean_r, n in zip(grid["combos"], grid["mean_r"], grid["trade_counts"])
        if mean_r is not None and n >= MIN_COMBO_TRADES
    ]
    if not valid:
        return GateResult(
            "robustness", False,
            f"{distinct_symbols} symbols; no parameter combo had >= {MIN_COMBO_TRADES} trades",
        )

    positive = sum(1 for _, mean_r in valid if mean_r > 0)
    pass_rate = positive / len(valid)
    ok = pass_rate >= ROBUSTNESS_PASS_RATE
    worst_combo, worst_mean_r = min(valid, key=lambda cv: cv[1])
    worst_target_str = f"{worst_combo[1]:.3f}" if worst_combo[1] is not None else "none"
    return GateResult(
        "robustness", ok,
        f"{distinct_symbols} symbols; {positive}/{len(valid)} parameter combos "
        f"({pass_rate:.0%}) positive (need >= {ROBUSTNESS_PASS_RATE:.0%}); "
        f"worst combo stop={worst_combo[0]:.3f} target={worst_target_str}: "
        f"mean R={worst_mean_r:.3f}",
    )


def _gate_luck_check(base_trades: list[Trade], multiple_testing_n: int = 1) -> GateResult:
    """Bootstrap luck check, Bonferroni-adjusted for how many distinct
    strategies the desk has ever tested (multiple_testing_n). A fixed worst-5%
    bar gets easier to clear by pure chance the more strategies you try --
    McLean & Pontiff (2016) found published signals keep about 42% of their
    in-sample return after publication, largely because "found by testing
    enough things" and "a real edge" look identical in a single trial. The
    adjusted percentile (5% / n, same idea as alpha / n) raises the bar as
    the desk's own lifetime trial count grows, so a strategy that only
    clears gate because it's the Nth thing tried needs correspondingly
    stronger evidence, not the same fixed 1-in-20 bar every strategy gets
    regardless of how many have been tried before it.
    """
    if len(base_trades) < 20:
        return GateResult("luck_check", False, "too few trades for a meaningful Monte Carlo")
    n = max(1, multiple_testing_n)
    adjusted_percentile = MONTE_CARLO_PERCENTILE / n
    # More iterations as the bar tightens, so the cutoff always lands on a
    # real sample instead of rounding down to nothing -- aim for at least
    # ~10 resamples below the cutoff, capped so a large n can't make a
    # single nightly run pay for an unbounded bootstrap.
    iterations = min(50_000, max(MONTE_CARLO_ITERATIONS, int(10 / (adjusted_percentile / 100))))
    cutoff_idx = max(1, int(iterations * adjusted_percentile / 100))

    r_values = [t.r_multiple for t in base_trades]
    rng = random.Random(1337)
    resampled_means = [
        statistics.mean(rng.choices(r_values, k=len(r_values))) for _ in range(iterations)
    ]
    resampled_means.sort()
    worst_pct = resampled_means[cutoff_idx]
    ok = worst_pct > 0
    return GateResult(
        "luck_check", ok,
        f"worst {adjusted_percentile:.3f}% of {iterations} bootstrap resamples "
        f"(5% / {n} strategies ever tested): mean R={worst_pct:.3f}",
    )


def _gate_baseline(
    strategy: StrategyDef, symbol_bars: dict[str, list[dict]], base_trades: list[Trade]
) -> GateResult:
    if not base_trades:
        return GateResult("baseline", False, "no trades to compare")
    strategy_mean_r = _mean_r(base_trades)

    random_baseline = run_random_entry_baseline(symbol_bars, strategy, n_signals=len(base_trades))
    random_mean_r = _mean_r(random_baseline)

    buy_hold_returns = []
    for symbol, bars in symbol_bars.items():
        if len(bars) < 2:
            continue
        first, last = bars[0]["close"], bars[-1]["close"]
        if first:
            buy_hold_returns.append((last - first) / first)
    buy_hold_mean = statistics.mean(buy_hold_returns) if buy_hold_returns else 0.0
    # Buy-and-hold's return isn't in R-multiples -- treat beating a flat 0%
    # (i.e. the strategy must be net-positive on its own terms) as the bar,
    # plus explicitly beating random entries on the same exit mechanics.
    ok = strategy_mean_r > random_mean_r and strategy_mean_r > 0
    return GateResult(
        "baseline", ok,
        f"strategy mean R={strategy_mean_r:.3f} vs random-entry mean R={random_mean_r:.3f} "
        f"({len(random_baseline)} trades); universe buy-hold mean return={buy_hold_mean:.1%} "
        "over the same window (informational, not R-comparable)",
    )


def _gate_sample_size(base_trades: list[Trade], min_trades: int) -> GateResult:
    ok = len(base_trades) >= min_trades
    return GateResult(
        "sample_size", ok, f"{len(base_trades)} out-of-sample trades (need >= {min_trades})"
    )


def run_gates(
    strategy: StrategyDef,
    symbol_bars: dict[str, list[dict]],
    min_trades: int = 50,
    multiple_testing_n: int = 1,
) -> SkepticReport:
    """multiple_testing_n is the count of distinct strategies the desk has
    ever tested (see research_pipeline.py's tested-strategies log) -- passed
    through to the luck-check gate's Bonferroni adjustment. Defaults to 1
    (no adjustment) so every other caller/test keeps today's fixed 5% bar."""
    base_trades = run_backtest(symbol_bars, strategy)

    gates = [
        _gate_reason(strategy),
        _gate_costs(strategy, symbol_bars, base_trades),
        _gate_out_of_sample(base_trades),
        _gate_robustness(strategy, symbol_bars, base_trades),
        _gate_luck_check(base_trades, multiple_testing_n),
        _gate_baseline(strategy, symbol_bars, base_trades),
        _gate_sample_size(base_trades, min_trades),
    ]
    return SkepticReport(strategy_name=strategy.name, gates=gates, trades=base_trades)
