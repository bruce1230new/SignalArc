"""Runtime configuration for the SignalArc analysis agent."""

from __future__ import annotations

import os

DEFAULT_MODEL = "gpt-5.6-sol"
PROMPT_VERSION = "stock-analysis-v1"
WORKFLOW_NAME = "SignalArc stock movement analysis"


def configured_model() -> str:
    """Return the configured model without reading or storing any API key."""

    return os.getenv("OPENAI_MODEL", DEFAULT_MODEL)

