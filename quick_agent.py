"""Convenience entry point for the SignalArc analysis CLI.

Prefer `python -m signalarc.analysis.cli` once the package is installed. This
wrapper remains so the repository's original example filename still works.
"""

from signalarc.analysis.cli import main


if __name__ == "__main__":
    main()
