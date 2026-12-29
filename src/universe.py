# Fixed, liquid US universe -- see playbook.md. Deliberately not "the whole
# market": a fixed list keeps nightly data volume and backtest time bounded,
# and names move on/off only as a deliberate playbook decision, never as a
# reaction to one bad week for one name.
#
# Large-cap tier: ~150 names spread across sectors, hand-picked rather than
# fetched from a third party at runtime -- one less moving part, and this
# isn't the kind of list that goes stale fast.
_LARGE_CAP_TIER = {
        # Mega-cap tech / communication services
        "AAPL", "MSFT", "GOOGL", "AMZN", "META", "NVDA", "AVGO", "ORCL", "CRM",
        "ADBE", "CSCO", "AMD", "QCOM", "TXN", "INTC", "IBM", "NFLX", "DIS",
        "CMCSA", "TMUS", "VZ", "T", "UBER", "ABNB", "SHOP", "NOW", "INTU",
        "AMAT", "MU", "LRCX", "KLAC", "PANW", "SNPS", "CDNS", "ANET", "PYPL",
        # Financials
        "JPM", "BAC", "WFC", "GS", "MS", "C", "SCHW", "BLK", "AXP", "SPGI",
        "V", "MA", "USB", "PNC", "TFC", "COF", "ICE", "CME", "MMC", "PGR",
        "TRV", "ALL", "AIG", "MET", "AFL",
        # Healthcare
        "UNH", "JNJ", "LLY", "ABBV", "MRK", "PFE", "TMO", "ABT", "DHR", "BMY",
        "AMGN", "GILD", "VRTX", "ISRG", "CVS", "CI", "ELV", "HUM", "REGN",
        "MDT", "SYK", "BSX", "ZTS",
        # Consumer discretionary / staples
        "TSLA", "HD", "MCD", "NKE", "SBUX", "LOW", "TJX", "BKNG", "CMG",
        "TGT", "WMT", "COST", "PG", "KO", "PEP", "PM", "MO", "CL", "EL",
        "MDLZ", "KHC", "GIS", "STZ", "YUM",
        # Industrials
        "GE", "RTX", "HON", "UNP", "UPS", "CAT", "DE", "BA", "LMT", "NOC",
        "GD", "MMM", "ETN", "EMR", "ITW", "CSX", "NSC", "FDX", "WM",
        # Energy
        "XOM", "CVX", "COP", "SLB", "EOG", "PSX", "MPC", "OXY", "WMB",
        # Materials / real estate
        "LIN", "APD", "ECL", "NEM", "FCX", "PLD", "AMT", "EQIX", "SPG",
        "O", "PSA",
        # Utilities
        "NEE", "DUK", "SO", "D", "AEP", "EXC", "SRE",
}

# Mid/small-cap tier: smaller, less-liquid, less-covered names than the
# large-cap tier above. Added deliberately (not a reaction to one bad week)
# because three independently-discovered anomaly types all landed at the
# same ~0.04-0.07 mean R on the large-cap tier alone -- a pattern consistent
# with large, heavily-covered names being the most efficiently priced part
# of the market, exactly where a mechanical OHLCV edge should be weakest.
# Same gates, same 8.0 shortlist bar apply to signals from this tier; the
# Costs gate's 2x stress (10bps/side) already prices in worse spread/
# slippage than the large-cap tier sees. A few of these may have since
# been acquired, delisted, or renamed since this list was written --
# get_daily_bars() silently drops any symbol a data request fails for, and
# is_tradable() is checked again before every entry, so a stale ticker here
# costs nothing beyond one skipped name.
_MID_SMALL_CAP_TIER = {
        # Tech / software
        "PINS", "ETSY", "ROKU", "DOCU", "TWLO", "OKTA", "DDOG", "ZS", "TEAM", "BILL",
        # Semis / hardware
        "ON", "MCHP", "SWKS", "QRVO", "MPWR", "ENPH",
        # Financials
        "RJF", "EVR", "SF", "WAL", "ZION", "CFG", "FHN", "CMA",
        # Healthcare
        "EXEL", "SRPT", "ALNY", "INCY", "BMRN", "HALO", "NBIX", "PODD",
        # Consumer discretionary
        "DECK", "CROX", "YETI", "FIVE", "BURL", "CHWY", "RH", "WSM",
        # Industrials
        "AOS", "PNR", "XYL", "DOV", "AME", "FAST", "PWR", "WAB",
        # Energy
        "DVN", "FANG", "MRO", "APA", "CTRA", "EQT",
        # Materials
        "ALB", "CE", "MOS", "IFF",
        # Real estate
        "EXR", "AVB", "MAA", "UDR",
}

UNIVERSE: list[str] = sorted(_LARGE_CAP_TIER | _MID_SMALL_CAP_TIER)

# Per-side cost assumption (spread + slippage; Alpaca charges no commission
# on US equities) by tier -- src/backtest.py's single flat 5bps applied to
# every symbol alike until 2026-12-29, which is realistic for the large-cap
# tier but almost certainly understated the mid/small-cap tier's real
# spread. Not matched to any one paper's number (a Jan 2026 daily-return-
# anomaly study cites 36-42bps breakeven costs, skewed by true microcaps
# this universe doesn't hold), but deliberately well above the large-cap
# assumption rather than treating a $5B name's spread like AAPL's.
_LARGE_CAP_COST_PER_SIDE_PCT = 0.0005  # 5bps
_MID_SMALL_CAP_COST_PER_SIDE_PCT = 0.0015  # 15bps


def cost_per_side_pct_for(symbol: str) -> float:
    """The backtester's per-side cost assumption for this symbol, by tier."""
    if symbol in _MID_SMALL_CAP_TIER:
        return _MID_SMALL_CAP_COST_PER_SIDE_PCT
    return _LARGE_CAP_COST_PER_SIDE_PCT
