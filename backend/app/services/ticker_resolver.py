from __future__ import annotations

from typing import Any, Dict, List

# Yahoo tickers are not always the same as official exchange symbols.
# Keep this file small and explicit. For a production product, store aliases
# in a database table that can be updated without deploying code.
YAHOO_ALIASES: dict[str, list[str]] = {
    # Tata Motors old Yahoo symbols stopped returning data after the 2025/2026 split.
    # Yahoo currently exposes Tata Motors Limited as TMCV and passenger vehicles as TMPV.
    "TATAMOTORS.NS": ["TMCV.NS", "TMPV.NS"],
    "TATAMOTORS.BO": ["TMCV.BO", "TMPV.BO"],
    "500570.BO": ["TMCV.BO", "TMPV.BO"],
}


def _clean(value: Any) -> str:
    return str(value or "").strip().upper()


def _add_unique(items: list[str], value: str | None) -> None:
    value = _clean(value)
    if value and value not in items:
        items.append(value)


def yahoo_ticker_candidates(company: Dict[str, Any]) -> List[str]:
    """Return Yahoo Finance candidate tickers ordered from most to least preferred.

    Why this exists:
    - NSE generally works as SYMBOL.NS.
    - Many BSE large caps work better as SYMBOL.BO than numeric BSECODE.BO.
      Example: TCS.BO, HDFCBANK.BO, INFY.BO.
    - Some old symbols change, so explicit aliases are needed.
    """
    exchange = _clean(company.get("exchange"))
    yahoo_ticker = _clean(company.get("yahoo_ticker"))
    nse_symbol = _clean(company.get("nse_symbol"))
    bse_code = _clean(company.get("bse_code"))

    candidates: list[str] = []

    # Prefer known aliases before the stored ticker when the stored ticker is stale.
    for alias in YAHOO_ALIASES.get(yahoo_ticker, []):
        _add_unique(candidates, alias)

    if exchange == "NSE":
        if nse_symbol:
            _add_unique(candidates, f"{nse_symbol}.NS")
        _add_unique(candidates, yahoo_ticker)
    elif exchange == "BSE":
        if nse_symbol:
            # More reliable for many Yahoo BSE pages than numeric code.BO.
            _add_unique(candidates, f"{nse_symbol}.BO")
        _add_unique(candidates, yahoo_ticker)
        if bse_code:
            _add_unique(candidates, f"{bse_code}.BO")
    else:
        _add_unique(candidates, yahoo_ticker)

    expanded: list[str] = []
    for candidate in candidates:
        _add_unique(expanded, candidate)
        for alias in YAHOO_ALIASES.get(candidate, []):
            _add_unique(expanded, alias)
    return expanded
