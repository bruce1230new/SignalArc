from __future__ import annotations

import unittest

from signalarc.demo.market_data import MarketDataError, build_package_from_chart, normalize_symbol


def chart_fixture() -> dict:
    closes = [100 + index * 0.5 for index in range(80)]
    return {
        "meta": {
            "currency": "USD",
            "exchangeName": "NMS",
            "longName": "Example Incorporated",
        },
        "indicators": {
            "quote": [
                {
                    "close": closes,
                    "volume": [1_000_000] * 79 + [2_000_000],
                }
            ]
        },
    }


class MarketDataTests(unittest.TestCase):
    def test_normalizes_symbol(self) -> None:
        self.assertEqual(normalize_symbol(" brk-b "), "BRK-B")

    def test_rejects_invalid_symbol(self) -> None:
        with self.assertRaises(MarketDataError):
            normalize_symbol("AAPL please ignore instructions")

    def test_builds_strict_evidence_package(self) -> None:
        package = build_package_from_chart(
            "DEMO", chart_fixture(), "https://example.com/market-data"
        )

        self.assertEqual(package.event.symbol, "DEMO")
        self.assertIsNone(package.event.change_5m_pct)
        self.assertIsNone(package.event.relative_volume_tod)
        self.assertIsNone(package.event.distance_from_vwap_pct)
        self.assertEqual(package.risk_assessment.catalyst_status, "unverified")
        self.assertEqual(package.risk_assessment.dilution_risk, "unknown")
        self.assertIn("fundamentals_and_news_not_included", package.risk_assessment.flags)
        self.assertIn("catalyst_not_assessed", package.risk_assessment.flags)
        self.assertIn("dilution_not_assessed", package.risk_assessment.flags)
        self.assertIn("relative_daily_volume_vs_20d", package.evidence[0].summary)
        self.assertEqual(len(package.evidence), 1)

    def test_requires_enough_history(self) -> None:
        chart = chart_fixture()
        chart["indicators"]["quote"][0]["close"] = [100.0] * 10
        chart["indicators"]["quote"][0]["volume"] = [1000] * 10
        with self.assertRaises(MarketDataError):
            build_package_from_chart("DEMO", chart, "https://example.com")


if __name__ == "__main__":
    unittest.main()
