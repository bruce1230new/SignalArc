"""Strict input, output, and audit contracts for the first SignalArc agent."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Self

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, field_validator, model_validator


class StrictModel(BaseModel):
    """Base model that rejects unknown fields and normalizes string whitespace."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


def _require_timezone(value: datetime) -> datetime:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("timestamp must include a timezone")
    return value


class RiskLevel(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    UNKNOWN = "unknown"


class CatalystStatus(StrEnum):
    VERIFIED = "verified"
    PLAUSIBLE = "plausible"
    UNVERIFIED = "unverified"
    CONFLICTING = "conflicting"
    NONE = "none"


class EvidenceVerification(StrEnum):
    VERIFIED = "verified"
    UNVERIFIED = "unverified"
    CONFLICTING = "conflicting"


class Verdict(StrEnum):
    RESEARCH = "RESEARCH"
    WATCH = "WATCH"
    AVOID = "AVOID"


class ClaimType(StrEnum):
    FACT = "fact"
    INFERENCE = "inference"
    HYPOTHESIS = "hypothesis"


class Materiality(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    UNKNOWN = "unknown"


class MoverEvent(StrictModel):
    event_id: str = Field(min_length=1)
    symbol: str = Field(pattern=r"^[A-Z][A-Z0-9.-]{0,9}$")
    company_name: str = Field(min_length=1)
    detected_at: datetime
    session: str = Field(default="regular", pattern=r"^(premarket|regular|after_hours)$")
    price: float = Field(gt=0)
    change_5m_pct: float | None
    change_day_pct: float
    relative_volume_tod: float | None = Field(ge=0)
    dollar_volume: float = Field(ge=0)
    distance_from_vwap_pct: float | None
    triggers: list[str] = Field(min_length=1)
    detector_version: str = Field(min_length=1)

    _timezone_required = field_validator("detected_at")(_require_timezone)


class EvidenceItem(StrictModel):
    evidence_id: str = Field(min_length=1)
    event_id: str = Field(min_length=1)
    source_type: str = Field(min_length=1)
    publisher: str = Field(min_length=1)
    title: str = Field(min_length=1)
    published_at: datetime
    retrieved_at: datetime
    url: HttpUrl
    summary: str = Field(min_length=1)
    verification_status: EvidenceVerification
    content_hash: str = Field(pattern=r"^[a-f0-9]{64}$")

    _published_timezone_required = field_validator("published_at")(_require_timezone)
    _retrieved_timezone_required = field_validator("retrieved_at")(_require_timezone)

    @model_validator(mode="after")
    def validate_timestamp_order(self) -> Self:
        if self.retrieved_at < self.published_at:
            raise ValueError("retrieved_at cannot be earlier than published_at")
        return self


class RiskAssessment(StrictModel):
    event_id: str = Field(min_length=1)
    liquidity_risk: RiskLevel
    extension_risk: RiskLevel
    dilution_risk: RiskLevel
    manipulation_risk: RiskLevel
    catalyst_status: CatalystStatus
    flags: list[str]
    ruleset_version: str = Field(min_length=1)


class EvidencePackage(StrictModel):
    package_version: str = Field(min_length=1)
    as_of: datetime
    event: MoverEvent
    evidence: list[EvidenceItem]
    risk_assessment: RiskAssessment

    _as_of_timezone_required = field_validator("as_of")(_require_timezone)

    @model_validator(mode="after")
    def validate_package_consistency(self) -> Self:
        if self.as_of < self.event.detected_at:
            raise ValueError("as_of cannot be earlier than the mover detection time")
        if self.risk_assessment.event_id != self.event.event_id:
            raise ValueError("risk assessment event_id must match the mover event")

        evidence_ids: set[str] = set()
        for item in self.evidence:
            if item.event_id != self.event.event_id:
                raise ValueError(f"evidence {item.evidence_id} belongs to another event")
            if item.evidence_id in evidence_ids:
                raise ValueError(f"duplicate evidence_id: {item.evidence_id}")
            if item.retrieved_at > self.as_of:
                raise ValueError(f"evidence {item.evidence_id} was retrieved after as_of")
            if item.published_at > self.as_of:
                raise ValueError(f"evidence {item.evidence_id} was published after as_of")
            evidence_ids.add(item.evidence_id)
        return self


class AnalysisClaim(StrictModel):
    text: str = Field(min_length=1)
    claim_type: ClaimType
    evidence_ids: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def facts_require_evidence(self) -> Self:
        if self.claim_type is ClaimType.FACT and not self.evidence_ids:
            raise ValueError("fact claims require at least one evidence_id")
        return self


class CatalystAnalysis(StrictModel):
    status: CatalystStatus
    summary: str = Field(min_length=1)
    materiality: Materiality
    evidence_ids: list[str] = Field(default_factory=list)


class StockAnalysis(StrictModel):
    event_id: str = Field(min_length=1)
    symbol: str = Field(pattern=r"^[A-Z][A-Z0-9.-]{0,9}$")
    verdict: Verdict
    confidence: float = Field(ge=0, le=1)
    catalyst: CatalystAnalysis
    claims: list[AnalysisClaim]
    decision_process: list[AnalysisClaim] = Field(min_length=3, max_length=5)
    continuation_case: list[str]
    reversal_case: list[str]
    confirmation_signals: list[str]
    invalidation_signals: list[str]
    risk_flags: list[str]


class ValidationIssue(StrictModel):
    code: str
    message: str


class ValidationReport(StrictModel):
    valid: bool
    issues: list[ValidationIssue]


class AnalysisRunRecord(StrictModel):
    run_id: str
    input_hash: str = Field(pattern=r"^[a-f0-9]{64}$")
    prompt_version: str
    model: str
    generated_at: datetime
    package_version: str
    detector_version: str
    ruleset_version: str
    analysis: StockAnalysis
    validation: ValidationReport

    _generated_timezone_required = field_validator("generated_at")(_require_timezone)
