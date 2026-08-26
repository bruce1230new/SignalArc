# SignalArc

SignalArc is an evidence-grounded research assistant for unusual US stock
movements. The first implementation is intentionally small: one prepared
evidence package goes to one analysis agent, which returns a validated,
structured result.

The agent does not browse, retrieve market data, or place trades. Deterministic
application code owns evidence assembly, timestamps, risk flags, and output
validation; the model explains the evidence and weighs competing cases.

## Run locally

Use the existing virtual environment and expose the `src` package:

```bash
export PYTHONPATH=src
export OPENAI_API_KEY="your-api-key"
export OPENAI_MODEL="gpt-5.6-sol"  # optional; this is the default

.venv/bin/python -m signalarc.analysis.cli \
  tests/fixtures/cases/raised_guidance.json
```

Validate and display a fixture without calling the API:

```bash
PYTHONPATH=src .venv/bin/python -m signalarc.analysis.cli \
  --validate-only tests/fixtures/cases/raised_guidance.json
```

Run the offline test suite:

```bash
PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -v
```

See [AGENT_DEVELOPMENT.md](AGENT_DEVELOPMENT.md) for the decisions, learning
goals, and next milestones behind this scaffold.

