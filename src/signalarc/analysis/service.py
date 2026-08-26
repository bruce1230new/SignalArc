"""Application service that runs and validates the SignalArc agent."""

from __future__ import annotations

import hashlib
from datetime import datetime, timezone
from uuid import uuid4

from agents import Model, RunConfig, Runner

from signalarc.config import PROMPT_VERSION, WORKFLOW_NAME, configured_model
from signalarc.domain import AnalysisRunRecord, EvidencePackage, StockAnalysis, ValidationReport

from .agent import create_stock_analysis_agent
from .instructions import render_analysis_input
from .validation import validate_analysis


class AnalysisValidationError(ValueError):
    """Raised when structured model output violates deterministic invariants."""

    def __init__(self, report: ValidationReport) -> None:
        self.report = report
        details = "; ".join(f"{issue.code}: {issue.message}" for issue in report.issues)
        super().__init__(f"analysis validation failed: {details}")


def _input_hash(package: EvidencePackage) -> str:
    payload = package.model_dump_json(exclude_none=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


async def analyze_package(
    package: EvidencePackage,
    *,
    model: str | Model | None = None,
    model_label: str | None = None,
    tracing_disabled: bool = False,
) -> AnalysisRunRecord:
    """Run the single analysis agent and return an audited, validated record."""

    selected_model = model or configured_model()
    selected_model_label = model_label or (
        selected_model if isinstance(selected_model, str) else type(selected_model).__name__
    )
    agent = create_stock_analysis_agent(selected_model)
    result = await Runner.run(
        agent,
        render_analysis_input(package),
        max_turns=1,
        run_config=RunConfig(
            workflow_name=WORKFLOW_NAME,
            group_id=package.event.event_id,
            trace_include_sensitive_data=False,
            trace_metadata={
                "event_id": package.event.event_id,
                "symbol": package.event.symbol,
                "prompt_version": PROMPT_VERSION,
            },
            tracing_disabled=tracing_disabled,
        ),
    )

    analysis = result.final_output
    if not isinstance(analysis, StockAnalysis):
        raise TypeError("agent returned an unexpected output type")

    validation = validate_analysis(package, analysis)
    if not validation.valid:
        raise AnalysisValidationError(validation)

    return AnalysisRunRecord(
        run_id=str(uuid4()),
        input_hash=_input_hash(package),
        prompt_version=PROMPT_VERSION,
        model=selected_model_label,
        generated_at=datetime.now(timezone.utc),
        package_version=package.package_version,
        detector_version=package.event.detector_version,
        ruleset_version=package.risk_assessment.ruleset_version,
        analysis=analysis,
        validation=validation,
    )

