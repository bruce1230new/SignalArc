from __future__ import annotations

import unittest
from pathlib import Path

from signalarc.analysis.validation import validate_analysis
from signalarc.domain import EvidencePackage, StockAnalysis

FIXTURE = Path(__file__).parent / "fixtures" / "cases" / "raised_guidance.json"


def valid_analysis() -> StockAnalysis:
    return StockAnalysis.model_validate(
        {
            "event_id": "evt-demo-001",
            "symbol": "APEX",
            "verdict": "WATCH",
            "confidence": 0.84,
            "catalyst": {
                "status": "verified",
                "summary": "Apex raised full-year revenue guidance.",
                "materiality": "high",
                "evidence_ids": ["ev-release-001", "ev-filing-001"],
            },
            "claims": [
                {
                    "text": "The company raised its full-year revenue guidance range.",
                    "claim_type": "fact",
                    "evidence_ids": ["ev-release-001", "ev-filing-001"],
                },
                {
                    "text": "The guidance change may support continued investor attention.",
                    "claim_type": "inference",
                    "evidence_ids": ["ev-release-001"],
                },
            ],
            "decision_process": [
                {
                    "text": "The verified guidance increase improves the continuation case.",
                    "claim_type": "inference",
                    "evidence_ids": ["ev-release-001", "ev-filing-001"],
                },
                {
                    "text": "The stock is extended from VWAP, increasing entry risk.",
                    "claim_type": "inference",
                    "evidence_ids": ["ev-release-001"],
                },
                {
                    "text": "Balancing the catalyst against extension supports a WATCH verdict.",
                    "claim_type": "inference",
                    "evidence_ids": ["ev-release-001", "ev-filing-001"],
                },
            ],
            "continuation_case": ["Raised guidance changes expected revenue."],
            "reversal_case": ["The stock is extended from VWAP."],
            "confirmation_signals": ["Price holds VWAP on elevated dollar volume."],
            "invalidation_signals": ["Price closes below the pre-event level."],
            "risk_flags": ["price_more_than_7pct_above_vwap"],
        }
    )


class AnalysisValidationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.package = EvidencePackage.model_validate_json(FIXTURE.read_text(encoding="utf-8"))

    def test_accepts_grounded_analysis(self) -> None:
        report = validate_analysis(self.package, valid_analysis())

        self.assertTrue(report.valid)
        self.assertEqual(report.issues, [])

    def test_rejects_unknown_evidence(self) -> None:
        analysis = valid_analysis()
        analysis.claims[0].evidence_ids = ["ev-does-not-exist"]

        report = validate_analysis(self.package, analysis)

        self.assertFalse(report.valid)
        self.assertIn("unknown_evidence_id", {issue.code for issue in report.issues})

    def test_rejects_changed_risk_flags(self) -> None:
        analysis = valid_analysis()
        analysis.risk_flags = []

        report = validate_analysis(self.package, analysis)

        self.assertFalse(report.valid)
        self.assertIn("risk_flags_changed", {issue.code for issue in report.issues})

    def test_rejects_unknown_evidence_in_decision_process(self) -> None:
        analysis = valid_analysis()
        analysis.decision_process[0].evidence_ids = ["ev-does-not-exist"]

        report = validate_analysis(self.package, analysis)

        self.assertFalse(report.valid)
        self.assertIn("unknown_evidence_id", {issue.code for issue in report.issues})


if __name__ == "__main__":
    unittest.main()
