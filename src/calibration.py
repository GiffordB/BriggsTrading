"""Calibration review: compares each strategy's predicted R (recorded at
entry, from its own backtest) against its realized R (the actual outcome,
from data/trades.csv -- see execution.py's _finalize_closed_position) once
enough real trades have closed to say anything meaningful.

Flag-only, on purpose: this module never changes what the nightly pipeline
trades. A strategy flagged here as underperforming its own backtest is a
decision for a human to act on (see playbook.md's "Edge decay" note), not
something this module demotes automatically -- that's a bigger behavioral
change than "surface the comparison," and deserves a real decision once
there's an actual flagged case to look at, not a guess made in advance of
any real data.
"""

import csv
import statistics
from pathlib import Path

TRADES_CSV = Path(__file__).resolve().parent.parent / "data" / "trades.csv"

# Below this many closed trades, a strategy's predicted-vs-realized gap is
# noise, not signal -- said plainly as "insufficient_data" rather than
# quietly outputting a verdict nobody should trust yet.
MIN_TRADES_FOR_VERDICT = 20

# Realized mean R trailing predicted mean R by at least this much (in R
# units) past the sample-size floor counts as "underperforming" -- flagged
# for a human, not acted on.
UNDERPERFORM_MARGIN_R = 0.2


def _load_closed_trades() -> list[dict]:
    if not TRADES_CSV.exists():
        return []
    with open(TRADES_CSV, newline="") as f:
        rows = list(csv.DictReader(f))
    closed = []
    for row in rows:
        if not row.get("realized_r"):
            continue
        try:
            row["predicted_r"] = float(row["predicted_r"])
            row["realized_r"] = float(row["realized_r"])
        except (TypeError, ValueError):
            continue
        closed.append(row)
    return closed


def compute_calibration() -> list[dict]:
    """One entry per strategy with at least one closed (realized_r-populated)
    trade: predicted vs. realized mean R, the gap between them, what
    fraction of trades agreed on win/loss direction even before there's
    enough data to trust the exact magnitude, and a verdict."""
    trades = _load_closed_trades()
    by_strategy: dict[str, list[dict]] = {}
    for t in trades:
        by_strategy.setdefault(t["strategy_name"], []).append(t)

    results = []
    for name, rows in sorted(by_strategy.items()):
        predicted = [r["predicted_r"] for r in rows]
        realized = [r["realized_r"] for r in rows]
        predicted_mean = statistics.mean(predicted)
        realized_mean = statistics.mean(realized)
        gap = predicted_mean - realized_mean
        sign_agreement_pct = (
            sum(1 for p, r in zip(predicted, realized) if (p > 0) == (r > 0)) / len(rows) * 100
        )

        if len(rows) < MIN_TRADES_FOR_VERDICT:
            verdict = "insufficient_data"
        elif gap >= UNDERPERFORM_MARGIN_R:
            verdict = "underperforming"
        else:
            verdict = "on_track"

        results.append(
            {
                "strategy_name": name,
                "closed_trades": len(rows),
                "predicted_mean_r": predicted_mean,
                "realized_mean_r": realized_mean,
                "gap_r": gap,
                "sign_agreement_pct": sign_agreement_pct,
                "verdict": verdict,
                "min_trades_for_verdict": MIN_TRADES_FOR_VERDICT,
            }
        )
    return results
