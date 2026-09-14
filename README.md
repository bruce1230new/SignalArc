# SignalArc

SignalArc is an evidence-grounded research assistant for unusual US stock
movements. The first implementation is intentionally small: one prepared
evidence package goes to one analysis agent, which returns a validated,
structured result.

The agent does not browse or place trades. In the original workflow it receives
a prepared evidence package; the quick demo adds a narrow daily-market-data
adapter. Deterministic application code owns evidence assembly, calculations,
timestamps, risk flags, and output validation; the model explains the evidence
and weighs competing cases.

## Quick ticker demo

The demo accepts a US stock ticker, downloads one year of daily price and volume
data, calculates a bounded set of market signals, and has the analysis agent
classify the setup as **Research further**, **Wait / Watch**, or **Avoid for now**.
It intentionally calls out that news, filings, valuation, and company fundamentals
are not yet included, so the output is a first-pass entry screen rather than a
complete investment recommendation. The result includes a cited, user-visible
decision process that summarizes how the evidence and limitations led to the
verdict; it does not expose private model chain-of-thought.

```bash
export OPENAI_API_KEY="your-api-key"
PYTHONPATH=src .venv/bin/python -m signalarc.demo.web
```

Then open [http://127.0.0.1:8000](http://127.0.0.1:8000). Set `OPENAI_MODEL` to
override the default model, or pass `--port 8080` to use another port.

## Run locally

Use the existing virtual environment and expose the `src` package:

```bash
export OPENAI_API_KEY="your-api-key"
export OPENAI_MODEL="gpt-5-nano"  # optional; this is the lowest-cost test default
PYTHONPATH=src .venv/bin/python -m signalarc.analysis.cli \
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
