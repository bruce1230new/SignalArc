"""Agent factory for the first SignalArc workflow."""

from __future__ import annotations

from agents import Agent, Model

from signalarc.config import configured_model
from signalarc.domain import StockAnalysis

from .instructions import STOCK_ANALYST_INSTRUCTIONS


def create_stock_analysis_agent(
    model: str | Model | None = None,
) -> Agent[None]:
    """Create a tool-free, single-purpose structured-output agent."""

    return Agent(
        name="Stock Movement Analyst",
        instructions=STOCK_ANALYST_INSTRUCTIONS,
        model=model or configured_model(),
        output_type=StockAnalysis,
    )

