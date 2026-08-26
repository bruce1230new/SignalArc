# SignalArc Agent Development Record

## What we decided

We will build the agent before the live scanner and user interface so agent
development can be learned in isolation. The first agent has one job:

> Given a prepared stock event, verified evidence, and deterministic risk flags,
> produce a cited, structured research analysis.

We do not need LangChain for this version. The OpenAI Agents SDK already owns
the model run loop and structured output, while Pydantic defines the contracts.
Adding another orchestration framework now would make failures harder to locate.

The first version is deliberately a single agent. It has no browsing, tools,
handoffs, memory, or trading capability. Those are deferred until evidence
grounding and evaluation are reliable.

## Why the contract comes before the prompt

An agent is more than its instructions. Its reliability comes from the system
around the model:

1. `EvidencePackage` defines what the model is allowed to know.
2. `StockAnalysis` defines what the model must return.
3. The prompt defines how to reason between those two contracts.
4. Deterministic validators reject missing citations, unknown evidence IDs,
   mismatched events, and modified risk flags.
5. Tests exercise the real SDK run loop without making provider calls.

This separation makes prompt changes measurable and prevents the model from
quietly taking ownership of data collection or risk calculations.

## Data flow

```text
recorded JSON fixture
    -> Pydantic EvidencePackage
    -> single Stock Movement Analyst agent
    -> Pydantic StockAnalysis
    -> deterministic citation and risk validation
    -> immutable-style AnalysisRunRecord
```

## Current success criteria

- The fixture is rejected if IDs or timestamps are inconsistent.
- The model returns a `StockAnalysis` object, not Markdown that must be parsed.
- Every fact cites at least one evidence item.
- Every cited evidence ID exists in the input package.
- Facts cite verified evidence.
- The agent cannot omit or add deterministic risk flags.
- The result uses only `RESEARCH`, `WATCH`, or `AVOID`.
- The run stores input, prompt, model, and ruleset versions.
- Offline tests do not require an API key or incur model cost.

## Learning sequence

### Milestone 1: contracts and one fixture

Read the domain models and the raised-guidance fixture. Change one field to an
invalid value and observe which boundary rejects it.

### Milestone 2: one structured agent run

Run the fixture against the configured model. Inspect the typed output and the
OpenAI trace. Compare the model's analysis with the supplied evidence only.

### Milestone 3: adversarial cases

Add fixtures for stale news, an offering, conflicting sources, a sympathy move,
and a technical breakout with no catalyst. Each fixture should encode expected
facts and risks before the prompt is changed.

### Milestone 4: evaluation harness

Score schema validity, citation validity, stale-source violations, risk-flag
recall, verdict consistency, latency, and token use. Change one prompt variable
at a time and preserve each prompt version.

### Milestone 5: application integration

Wrap the same analysis service behind an internal API and connect it first to
recorded replay events. Live data, enrichment providers, UI, alerts, and any
multi-agent workflow come later.

## Explicitly deferred

- autonomous web browsing and source retrieval;
- LangChain or LangGraph;
- multiple agents and handoffs;
- conversation memory;
- personalized recommendations;
- order execution;
- model-generated liquidity or dilution rules;
- LLM-only evaluation.

The broader product roadmap remains in [BUILD_PLAN.md](BUILD_PLAN.md). This
scaffold is the agent-first learning slice that precedes its live-data phases.

