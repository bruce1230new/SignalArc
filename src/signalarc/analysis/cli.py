"""Command-line interface for the first SignalArc analysis agent."""

from __future__ import annotations

import argparse
import asyncio
from pathlib import Path

from signalarc.config import configured_model
from signalarc.domain import EvidencePackage

from .service import analyze_package


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Analyze one prepared stock-movement evidence package."
    )
    parser.add_argument("fixture", type=Path, help="Path to an EvidencePackage JSON file")
    parser.add_argument("--model", default=configured_model(), help="OpenAI model identifier")
    parser.add_argument(
        "--validate-only",
        action="store_true",
        help="Validate and print the input without calling a model",
    )
    parser.add_argument(
        "--no-tracing",
        action="store_true",
        help="Disable OpenAI Agents SDK tracing for this run",
    )
    return parser


async def _run(args: argparse.Namespace) -> None:
    package = EvidencePackage.model_validate_json(args.fixture.read_text(encoding="utf-8"))
    if args.validate_only:
        print(package.model_dump_json(indent=2))
        return

    record = await analyze_package(
        package,
        model=args.model,
        tracing_disabled=args.no_tracing,
    )
    print(record.model_dump_json(indent=2))


def main() -> None:
    parser = _parser()
    args = parser.parse_args()
    try:
        asyncio.run(_run(args))
    except Exception as exc:
        parser.exit(1, f"SignalArc analysis failed: {exc}\n")


if __name__ == "__main__":
    main()

