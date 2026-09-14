"""Deterministic validation for model-produced stock analyses."""

from __future__ import annotations

import re

from signalarc.domain import (
    CatalystStatus,
    ClaimType,
    EvidencePackage,
    EvidenceVerification,
    StockAnalysis,
    ValidationIssue,
    ValidationReport,
)

_PROHIBITED_LANGUAGE = re.compile(
    r"\b(buy now|sell now|guaranteed (?:profit|return)|cannot lose)\b",
    flags=re.IGNORECASE,
)


def validate_analysis(
    package: EvidencePackage,
    analysis: StockAnalysis,
) -> ValidationReport:
    """Check citations and deterministic invariants outside the model."""

    issues: list[ValidationIssue] = []
    evidence_by_id = {item.evidence_id: item for item in package.evidence}

    if analysis.event_id != package.event.event_id:
        issues.append(
            ValidationIssue(code="event_mismatch", message="analysis event_id does not match input")
        )
    if analysis.symbol != package.event.symbol:
        issues.append(
            ValidationIssue(code="symbol_mismatch", message="analysis symbol does not match input")
        )
    if analysis.catalyst.status != package.risk_assessment.catalyst_status:
        issues.append(
            ValidationIssue(
                code="catalyst_status_changed",
                message="analysis must preserve the deterministic catalyst status",
            )
        )

    expected_flags = set(package.risk_assessment.flags)
    actual_flags = set(analysis.risk_flags)
    if actual_flags != expected_flags:
        issues.append(
            ValidationIssue(
                code="risk_flags_changed",
                message="analysis must preserve all and only the deterministic risk flags",
            )
        )

    cited_ids = set(analysis.catalyst.evidence_ids)
    all_claims = [*analysis.claims, *analysis.decision_process]
    for claim in all_claims:
        cited_ids.update(claim.evidence_ids)
        if claim.claim_type is ClaimType.FACT:
            for evidence_id in claim.evidence_ids:
                item = evidence_by_id.get(evidence_id)
                if item is not None and item.verification_status is not EvidenceVerification.VERIFIED:
                    issues.append(
                        ValidationIssue(
                            code="fact_uses_unverified_evidence",
                            message=f"fact cites non-verified evidence: {evidence_id}",
                        )
                    )

    for evidence_id in sorted(cited_ids):
        if evidence_id not in evidence_by_id:
            issues.append(
                ValidationIssue(
                    code="unknown_evidence_id",
                    message=f"analysis cites unknown evidence: {evidence_id}",
                )
            )

    if analysis.catalyst.status is CatalystStatus.VERIFIED and not analysis.catalyst.evidence_ids:
        issues.append(
            ValidationIssue(
                code="verified_catalyst_without_evidence",
                message="a verified catalyst requires at least one evidence citation",
            )
        )

    text_fields = [
        analysis.catalyst.summary,
        *(claim.text for claim in all_claims),
        *analysis.continuation_case,
        *analysis.reversal_case,
        *analysis.confirmation_signals,
        *analysis.invalidation_signals,
    ]
    if any(_PROHIBITED_LANGUAGE.search(text) for text in text_fields):
        issues.append(
            ValidationIssue(
                code="prohibited_advice_language",
                message="analysis contains guaranteed or imperative trading language",
            )
        )

    return ValidationReport(valid=not issues, issues=issues)
