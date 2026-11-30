"""Nightly research run: Scout -> Ideas -> Quant -> Skeptic -> Rank.
Produces research/scan.md, research/ideas.md, research/killed.md,
research/shortlist.md + shortlist.json (machine-readable, read by
execution.py the next morning), and research/backtests/*.json.
"""

import json
import logging
import statistics
from datetime import datetime, timezone
from pathlib import Path

from .alpaca_client import AlpacaClient
from .calibration import compute_calibration
from .config import Config
from .ideas import CANDIDATE_STRATEGIES
from .rank import score_report, write_research_outputs
from .scout import scan_tonight
from .skeptic import run_gates
from .universe import UNIVERSE

logger = logging.getLogger(__name__)

RESEARCH_DIR = Path(__file__).resolve().parent.parent / "research"


def _kelly_pct(trades) -> float:
    wins = [t.r_multiple for t in trades if t.r_multiple > 0]
    losses = [abs(t.r_multiple) for t in trades if t.r_multiple <= 0]
    if not trades or not losses or not wins:
        return 0.0
    win_rate = len(wins) / len(trades)
    b = statistics.mean(wins) / statistics.mean(losses)
    if b <= 0:
        return 0.0
    return max(0.0, win_rate - (1 - win_rate) / b)


SCAN_HISTORY_MAX_RUNS = 30


def _append_scan_history(funnel: dict) -> None:
    """Appends tonight's funnel counts to a rolling history file so the
    dashboard can show a strip of recent runs, not just the latest one."""
    path = RESEARCH_DIR / "scan_history.json"
    try:
        history = json.loads(path.read_text()) if path.exists() else []
    except (json.JSONDecodeError, OSError):
        history = []
    history.append(funnel)
    history = history[-SCAN_HISTORY_MAX_RUNS:]
    path.write_text(json.dumps(history, indent=2))


def _update_tested_strategies_log(strategy_names: list[str]) -> int:
    """Permanent, append-only record of every distinct strategy name the desk
    has ever tested -- unlike killed.md/shortlist.md, which get overwritten
    each run with only tonight's results, this is what the luck-check gate's
    multiple-comparisons adjustment needs: the desk's whole lifetime trial
    count, not how many strategies happen to be in ideas.py tonight. Returns
    that count so this run's gates can use it."""
    path = RESEARCH_DIR / "tested_strategies.json"
    try:
        log: dict[str, str] = json.loads(path.read_text()) if path.exists() else {}
    except (json.JSONDecodeError, OSError):
        log = {}
    today = datetime.now(timezone.utc).date().isoformat()
    for name in strategy_names:
        log.setdefault(name, today)
    path.write_text(json.dumps(log, indent=2, sort_keys=True))
    return len(log)


def run() -> None:
    config = Config()
    config.validate()

    broker = AlpacaClient(config.alpaca_api_key, config.alpaca_secret_key, config.alpaca_paper)

    logger.info("Fetching %d years of daily bars for %d symbols", config.backtest_years, len(UNIVERSE))
    symbol_bars = broker.get_daily_bars(UNIVERSE, years=config.backtest_years)
    logger.info("Got bars for %d/%d symbols", len(symbol_bars), len(UNIVERSE))

    RESEARCH_DIR.mkdir(parents=True, exist_ok=True)

    tonight = scan_tonight(symbol_bars)
    (RESEARCH_DIR / "tonight_signals.json").write_text(json.dumps(tonight, indent=2))
    scan_lines = [f"# Scan -- {len(tonight)} anomalies found tonight\n"]
    for item in tonight:
        scan_lines.append(f"- {item['symbol']}: {item['anomaly']} on {item['date']}\n")
    (RESEARCH_DIR / "scan.md").write_text("".join(scan_lines))
    logger.info("Scout found %d anomalies across the universe tonight", len(tonight))

    ideas_lines = ["# Ideas under test\n"]
    for strategy in CANDIDATE_STRATEGIES:
        ideas_lines.append(
            f"\n## {strategy.name} ({strategy.direction})\n"
            f"- Trigger: {strategy.anomaly_column}\n"
            f"- Stop: {strategy.stop_pct:.1%}, Target: "
            f"{f'{strategy.target_pct:.1%}' if strategy.target_pct else 'none (time exit only)'}, "
            f"max hold: {strategy.max_holding_days}d\n"
            f"- Reason: {strategy.reason}\n"
            f"- Losing side: {strategy.losing_side}\n"
        )
    (RESEARCH_DIR / "ideas.md").write_text("".join(ideas_lines))

    cumulative_strategies_tested = _update_tested_strategies_log(
        [s.name for s in CANDIDATE_STRATEGIES]
    )
    logger.info(
        "%d distinct strategies tested in this desk's lifetime -- luck-check "
        "gate adjusts its bar accordingly", cumulative_strategies_tested,
    )

    reports = []
    for strategy in CANDIDATE_STRATEGIES:
        logger.info("Running Skeptic gates on %s", strategy.name)
        report = run_gates(
            strategy, symbol_bars,
            min_trades=config.min_backtest_trades,
            multiple_testing_n=cumulative_strategies_tested,
        )
        for gate in report.gates:
            logger.info(
                "  [%s] %s: %s", "PASS" if gate.passed else "FAIL", gate.name, gate.detail
            )
        reports.append(report)

    scores = {
        r.strategy_name: score_report(r, config.min_backtest_trades)
        for r in reports if r.passed_all
    }

    shortlisted_names = write_research_outputs(
        reports, scores, config.min_shortlist_score, RESEARCH_DIR
    )
    logger.info(
        "%d/%d ideas survived all 7 gates; %d made the shortlist (score >= %.1f)",
        sum(1 for r in reports if r.passed_all), len(reports),
        len(shortlisted_names), config.min_shortlist_score,
    )

    strategy_by_name = {s.name: s for s in CANDIDATE_STRATEGIES}
    shortlist_json = []
    for report in reports:
        if report.strategy_name not in shortlisted_names:
            continue
        strategy = strategy_by_name[report.strategy_name]
        mean_r = (
            statistics.mean(t.r_multiple for t in report.trades) if report.trades else 0.0
        )
        shortlist_json.append(
            {
                "name": report.strategy_name,
                "anomaly_column": strategy.anomaly_column,
                "direction": strategy.direction,
                "stop_pct": strategy.stop_pct,
                "target_pct": strategy.target_pct,
                "max_holding_days": strategy.max_holding_days,
                "score": scores[report.strategy_name].total,
                "mean_r": mean_r,
                "kelly_pct": _kelly_pct(report.trades),
            }
        )
    (RESEARCH_DIR / "shortlist.json").write_text(json.dumps(shortlist_json, indent=2))

    gates_summary = [
        {
            "name": report.strategy_name,
            "passed_all": report.passed_all,
            "score": scores[report.strategy_name].total if report.strategy_name in scores else None,
            "gates": [{"name": g.name, "passed": g.passed, "detail": g.detail} for g in report.gates],
        }
        for report in reports
    ]
    (RESEARCH_DIR / "gates_summary.json").write_text(json.dumps(gates_summary, indent=2))

    generated_at = datetime.now(timezone.utc).isoformat()
    funnel = {
        "generated_at": generated_at,
        "symbols_scanned": len(symbol_bars),
        "anomalies_tonight": len(tonight),
        "ideas_tested": len(reports),
        "survived_gates": sum(1 for r in reports if r.passed_all),
        "shortlisted": len(shortlisted_names),
    }
    (RESEARCH_DIR / "funnel.json").write_text(json.dumps(funnel, indent=2))

    _append_scan_history(funnel)

    calibration = compute_calibration()
    (RESEARCH_DIR / "calibration.json").write_text(json.dumps(calibration, indent=2))
    for c in calibration:
        if c["verdict"] == "underperforming":
            logger.warning(
                "CALIBRATION: %s realized mean R %.3f trails predicted %.3f by %.3f "
                "over %d closed trades -- flagged, not auto-demoted",
                c["strategy_name"], c["realized_mean_r"], c["predicted_mean_r"],
                c["gap_r"], c["closed_trades"],
            )


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    run()
