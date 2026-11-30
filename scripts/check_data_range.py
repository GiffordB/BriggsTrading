"""One-off (and reusable) diagnostic: how far back does real daily-bar data
actually go for our universe on Alpaca's free IEX feed? BACKTEST_YEARS is
currently a flat default with no evidence behind the number -- this answers
that with real data instead of a guess, so Out-of-sample/Robustness can be
extended to cover real crisis regimes (2008, 2020) if the data supports it.

Run via the "Check data range" workflow (workflow_dispatch), or locally with
real credentials: `python -m scripts.check_data_range`.
"""

import logging

from src.alpaca_client import AlpacaClient
from src.config import Config

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

# A handful of long-lived, liquid names from the universe -- enough to see
# the feed's real floor without pulling the whole ~150-symbol universe.
SAMPLE_SYMBOLS = ["AAPL", "MSFT", "JPM", "XOM", "KO", "JNJ", "WMT", "IBM"]


def main() -> None:
    config = Config()
    broker = AlpacaClient(config.alpaca_api_key, config.alpaca_secret_key, config.alpaca_paper)

    # Ask for far more history than we actually expect to get back -- the
    # feed just returns whatever it actually has, starting from its own floor.
    bars = broker.get_daily_bars(SAMPLE_SYMBOLS, years=40)

    logger.info("Requested 40 years of history for %d sample symbols", len(SAMPLE_SYMBOLS))
    if not bars:
        logger.error("Got nothing back for any symbol -- check credentials/feed access")
        return

    for symbol in SAMPLE_SYMBOLS:
        series = bars.get(symbol)
        if not series:
            logger.warning("%s: no data returned", symbol)
            continue
        earliest = series[0]["date"]
        latest = series[-1]["date"]
        logger.info("%s: %d bars, %s -> %s", symbol, len(series), earliest, latest)

    earliest_overall = min(
        (series[0]["date"] for series in bars.values() if series), default=None
    )
    logger.info("EARLIEST DATE ACROSS SAMPLE: %s", earliest_overall)
    logger.info(
        "If this reaches back to 2008 or earlier, BACKTEST_YEARS can be "
        "extended to cover the 2008 and 2020 crisis regimes; if not, this "
        "is the feed's real floor, not a config choice."
    )


if __name__ == "__main__":
    main()
