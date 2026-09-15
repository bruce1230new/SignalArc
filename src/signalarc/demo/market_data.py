"""Fetch daily market data and turn it into a bounded analysis package."""

from __future__ import annotations

import hashlib
import json
import math
import re
from datetime import datetime, timezone
from statistics import fmean, pstdev
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen
from uuid import uuid4

from signalarc.domain import EvidencePackage

_SYMBOL = re.compile(r"^[A-Z][A-Z0-9.-]{0,9}$")


class MarketDataError(ValueError):
    """Raised when a symbol cannot be resolved into usable market data."""


def normalize_symbol(value: str) -> str:
    symbol = value.strip().upper()
    if not _SYMBOL.fullmatch(symbol):
        raise MarketDataError("Use a valid US ticker such as AAPL, NVDA, or BRK-B.")
    return symbol


def _download_chart(symbol: str) -> tuple[dict, str]:
    url = (
        "https://query1.finance.yahoo.com/v8/finance/chart/"
        f"{quote(symbol, safe='')}?range=1y&interval=1d&events=div%2Csplits"
    )
    request = Request(url, headers={"User-Agent": "SignalArc/0.1 research-demo"})
    try:
        with urlopen(request, timeout=12) as response:  # noqa: S310 - fixed HTTPS host
            payload = json.load(response)
    except (HTTPError, URLError, TimeoutError, json.JSONDecodeError) as exc:
        raise MarketDataError(f"Market data is temporarily unavailable: {exc}") from exc

    error = payload.get("chart", {}).get("error")
    results = payload.get("chart", {}).get("result")
    if error or not results:
        description = (error or {}).get("description", "ticker was not found")
        raise MarketDataError(f"Could not load {symbol}: {description}")
    return results[0], url


def _pct_change(values: list[float], periods: int) -> float | None:
    if len(values) <= periods or values[-periods - 1] == 0:
        return None
    return (values[-1] / values[-periods - 1] - 1) * 100


def _round(value: float | None, digits: int = 2) -> float | None:
    return None if value is None else round(value, digits)


def _risk_level(value: float, medium: float, high: float) -> str:
    if value >= high:
        return "high"
    if value >= medium:
        return "medium"
    return "low"


def build_package_from_chart(symbol: str, chart: dict, source_url: str) -> EvidencePackage:
    """Build the same strict package used by the production-oriented agent."""

    symbol = normalize_symbol(symbol)
    meta = chart.get("meta", {})
    quote_data = (chart.get("indicators", {}).get("quote") or [{}])[0]
    closes_raw = quote_data.get("close") or []
    volumes_raw = quote_data.get("volume") or []
    rows = [
        (float(close), int(volume or 0))
        for close, volume in zip(closes_raw, volumes_raw, strict=False)
        if close is not None
    ]
    if len(rows) < 30:
        raise MarketDataError(f"Not enough daily history is available for {symbol}.")

    closes = [row[0] for row in rows]
    volumes = [row[1] for row in rows]
    price = closes[-1]
    latest_volume = volumes[-1]
    avg_volume_20 = fmean(volumes[-21:-1]) if len(volumes) > 20 else fmean(volumes[:-1])
    relative_daily_volume = latest_volume / avg_volume_20 if avg_volume_20 else 0
    sma20 = fmean(closes[-20:])
    sma50 = fmean(closes[-50:]) if len(closes) >= 50 else None
    sma200 = fmean(closes[-200:]) if len(closes) >= 200 else None
    volume_sum = sum(volumes[-20:])
    volume_weighted_20 = (
        sum(close * volume for close, volume in rows[-20:]) / volume_sum
        if volume_sum
        else sma20
    )
    distance_from_volume_weighted_20d_price = (price / volume_weighted_20 - 1) * 100
    daily_returns = [closes[index] / closes[index - 1] - 1 for index in range(1, len(closes))]
    annualized_volatility = pstdev(daily_returns[-60:]) * math.sqrt(252) * 100
    high_52w = max(closes)
    low_52w = min(closes)
    range_position = (
        (price - low_52w) / (high_52w - low_52w) * 100
        if high_52w != low_52w
        else 50
    )

    returns = {
        "1_day_pct": _round(_pct_change(closes, 1)),
        "5_day_pct": _round(_pct_change(closes, 5)),
        "1_month_pct": _round(_pct_change(closes, 21)),
        "3_month_pct": _round(_pct_change(closes, 63)),
    }
    metrics = {
        "price": _round(price),
        "currency": meta.get("currency", "USD"),
        "exchange": meta.get("exchangeName") or meta.get("fullExchangeName") or "unknown",
        "returns": returns,
        "relative_daily_volume_vs_20d": _round(relative_daily_volume),
        "average_daily_dollar_volume_20d": round(avg_volume_20 * price),
        "sma_20": _round(sma20),
        "sma_50": _round(sma50),
        "sma_200": _round(sma200),
        "distance_from_20d_volume_weighted_price_pct": _round(
            distance_from_volume_weighted_20d_price
        ),
        "annualized_volatility_60d_pct": _round(annualized_volatility),
        "52_week_high": _round(high_52w),
        "52_week_low": _round(low_52w),
        "position_in_52_week_range_pct": _round(range_position),
    }

    dollar_volume = price * latest_volume
    liquidity_risk = "high" if dollar_volume < 5_000_000 else "medium" if dollar_volume < 25_000_000 else "low"
    extension_risk = _risk_level(abs(distance_from_volume_weighted_20d_price), 5, 10)
    manipulation_risk = "high" if price < 2 and dollar_volume < 5_000_000 else "medium" if price < 5 else "low"
    flags = [
        "fundamentals_and_news_not_included",
        "catalyst_not_assessed",
        "dilution_not_assessed",
    ]
    if liquidity_risk != "low":
        flags.append(f"liquidity_risk_{liquidity_risk}")
    if extension_risk != "low":
        flags.append(f"price_extension_from_20d_volume_weighted_price_{extension_risk}")
    if manipulation_risk != "low":
        flags.append(f"manipulation_risk_{manipulation_risk}")
    if annualized_volatility >= 60:
        flags.append("annualized_volatility_above_60pct")

    now = datetime.now(timezone.utc)
    market_timestamp = meta.get("regularMarketTime")
    market_as_of = (
        min(datetime.fromtimestamp(market_timestamp, timezone.utc), now)
        if isinstance(market_timestamp, (int, float))
        else now
    )
    event_id = f"demo-{uuid4()}"
    evidence_id = f"market-{symbol.lower()}"
    summary = (
        "Deterministically calculated daily-market snapshot: "
        + json.dumps(metrics, separators=(",", ":"), sort_keys=True)
        + ". This demo has no company fundamentals, valuation, filings, analyst estimates, "
        "or current news; it cannot assess dilution, determine whether a catalyst exists, "
        "or assess intrinsic value."
    )
    content_hash = hashlib.sha256(summary.encode("utf-8")).hexdigest()

    return EvidencePackage.model_validate(
        {
            "package_version": "on-demand-market-v1",
            "as_of": now,
            "event": {
                "event_id": event_id,
                "symbol": symbol,
                "company_name": meta.get("longName") or meta.get("shortName") or symbol,
                "detected_at": now,
                "session": "regular",
                "price": price,
                "change_5m_pct": None,
                "change_day_pct": returns["1_day_pct"] or 0,
                "relative_volume_tod": None,
                "dollar_volume": dollar_volume,
                "distance_from_vwap_pct": None,
                "triggers": ["on_demand_entry_analysis"],
                "detector_version": "on-demand-v1",
            },
            "evidence": [
                {
                    "evidence_id": evidence_id,
                    "event_id": event_id,
                    "source_type": "daily_market_data",
                    "publisher": "Yahoo Finance chart data",
                    "title": f"{symbol} one-year daily price and volume snapshot",
                    "published_at": market_as_of,
                    "retrieved_at": now,
                    "url": source_url,
                    "summary": summary,
                    "verification_status": "verified",
                    "content_hash": content_hash,
                }
            ],
            "risk_assessment": {
                "event_id": event_id,
                "liquidity_risk": liquidity_risk,
                "extension_risk": extension_risk,
                "dilution_risk": "unknown",
                "manipulation_risk": manipulation_risk,
                "catalyst_status": "unverified",
                "flags": flags,
                "ruleset_version": "entry-screen-v1",
            },
        }
    )


def build_evidence_package(symbol: str) -> EvidencePackage:
    symbol = normalize_symbol(symbol)
    chart, source_url = _download_chart(symbol)
    return build_package_from_chart(symbol, chart, source_url)
