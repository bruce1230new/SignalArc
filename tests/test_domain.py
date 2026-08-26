from __future__ import annotations

import json
import unittest
from pathlib import Path

from pydantic import ValidationError

from signalarc.domain import EvidencePackage

FIXTURE = Path(__file__).parent / "fixtures" / "cases" / "raised_guidance.json"


class EvidencePackageTests(unittest.TestCase):
    def test_fixture_is_valid(self) -> None:
        package = EvidencePackage.model_validate_json(FIXTURE.read_text(encoding="utf-8"))

        self.assertEqual(package.event.symbol, "APEX")
        self.assertEqual(len(package.evidence), 2)

    def test_rejects_evidence_retrieved_after_as_of(self) -> None:
        payload = json.loads(FIXTURE.read_text(encoding="utf-8"))
        payload["evidence"][0]["retrieved_at"] = "2026-08-24T14:40:00Z"

        with self.assertRaisesRegex(ValidationError, "retrieved after as_of"):
            EvidencePackage.model_validate(payload)

    def test_rejects_duplicate_evidence_ids(self) -> None:
        payload = json.loads(FIXTURE.read_text(encoding="utf-8"))
        payload["evidence"][1]["evidence_id"] = payload["evidence"][0]["evidence_id"]

        with self.assertRaisesRegex(ValidationError, "duplicate evidence_id"):
            EvidencePackage.model_validate(payload)


if __name__ == "__main__":
    unittest.main()

