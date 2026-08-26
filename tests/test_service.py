from __future__ import annotations

import unittest
from pathlib import Path

from agents.testing import ScriptedModel, assistant_message

from signalarc.analysis.service import analyze_package
from signalarc.domain import EvidencePackage
from tests.test_validation import valid_analysis

FIXTURE = Path(__file__).parent / "fixtures" / "cases" / "raised_guidance.json"


class AnalysisServiceTests(unittest.IsolatedAsyncioTestCase):
    async def test_runs_real_sdk_loop_without_provider_call(self) -> None:
        package = EvidencePackage.model_validate_json(FIXTURE.read_text(encoding="utf-8"))
        expected = valid_analysis()
        model = ScriptedModel([[assistant_message(expected.model_dump_json())]])

        record = await analyze_package(
            package,
            model=model,
            model_label="scripted-model",
            tracing_disabled=True,
        )

        self.assertEqual(record.analysis, expected)
        self.assertTrue(record.validation.valid)
        self.assertEqual(record.model, "scripted-model")
        self.assertEqual(record.prompt_version, "stock-analysis-v1")
        model.assert_complete()


if __name__ == "__main__":
    unittest.main()

