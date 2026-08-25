# Hot Stock Intelligence App — Build Plan

## 1. Product goal

Build a research application that detects unusual US stock movements, identifies the most likely catalyst, evaluates the quality and risks of the move, and helps an active trader decide whether the stock deserves further research.

The product is a decision-support tool, not an automated trading system. The first release should use **Research**, **Watch**, and **Avoid** classifications rather than buy or sell recommendations.

### Core promise

> Know what is moving, why it is moving, and whether the story deserves another look.

### Target user

The initial user is an active US equity swing trader who:

- monitors premarket and regular-session movers;
- holds positions from several hours to several weeks;
- wants faster catalyst research;
- needs protection from low-quality, illiquid, or promotional spikes;
- does not require millisecond execution or automated trading.

## 2. MVP scope

### Included

- US-listed common stocks during regular market hours;
- configurable universe and liquidity filters;
- unusual price and relative-volume detection;
- market-mover feed updated in near real time;
- retrieval of company news, press releases, SEC filings, and basic company data;
- deterministic liquidity, dilution, extension, and catalyst-risk flags;
- evidence-grounded AI analysis;
- Research / Watch / Avoid classification;
- stock detail page with a catalyst timeline and source links;
- watchlist and alert history;
- forward outcome tracking at 1 hour, close, 1 day, 5 days, and 20 days;
- replay mode for development and evaluation.

### Explicitly excluded from MVP

- brokerage integration and order execution;
- personalized investment advice;
- options-flow analysis;
- cryptocurrency and non-US exchanges;
- social-media scraping;
- portfolio optimization;
- sub-second or high-frequency strategies;
- multi-agent orchestration;
- mobile-native applications.

## 3. Success criteria

The MVP is ready for a private pilot when it can:

1. Detect a configured momentum event within 15 seconds of receiving the relevant market data.
2. Attach a plausible verified catalyst within 90 seconds when one is publicly available.
3. Show the exact source and timestamp for every material catalyst claim.
4. Avoid presenting stale news as the current catalyst.
5. Calculate all deterministic risk flags without using an LLM.
6. Return a valid structured analysis for at least 98% of eligible events.
7. Reproduce an analysis from its stored input evidence and prompt version.
8. Track subsequent prices without look-ahead bias.
9. Support at least 20 pilot users without operational intervention during the trading session.

### Product validation metrics

- alert open rate;
- percentage of surfaced stocks added to a watchlist;
- median time from event detection to completed analysis;
- catalyst precision as reviewed by a human;
- percentage of alerts marked useful by users;
- false-catalyst and stale-catalyst rates;
- Research / Watch / Avoid distribution;
- forward returns and drawdowns by classification;
- 7-day and 30-day returning-user rates;
- willingness to pay after a two-week pilot.

Do not optimize reported investment returns until the data pipeline, timestamp integrity, and execution assumptions have been validated.

## 4. System architecture

```mermaid
flowchart LR
    MD[Market data stream] --> FE[Feature engine]
    FE --> DET[Mover detector]
    DET --> Q[Event queue]

    Q --> NEWS[News and filings worker]
    Q --> FUND[Company data worker]
    Q --> CTX[Market context worker]

    NEWS --> EP[Evidence package]
    FUND --> EP
    CTX --> EP

    EP --> RISK[Deterministic risk engine]
    EP --> AI[Analysis agent]
    RISK --> RANK[Ranking and verdict service]
    AI --> RANK

    RANK --> API[Application API]
    API --> WEB[Web application]
    API --> ALERT[Notification service]

    RANK --> OUT[Outcome tracker]
    OUT --> EVAL[Evaluation and backtesting]
```

### Design principles

- **Code detects; AI explains.** The LLM must not scan raw market ticks.
- **Evidence before analysis.** No agent run begins until its bounded evidence package is assembled.
- **Facts and inference stay separate.** The UI must visually distinguish both.
- **Every decision is reproducible.** Save input data, timestamps, rule versions, prompt versions, model identifiers, and output.
- **Provider independence.** Market, news, and fundamental sources sit behind adapters.
- **Graceful degradation.** Scanner results remain available when enrichment or AI services fail.
- **No silent certainty.** Missing or conflicting evidence reduces confidence and appears in the result.

## 5. Proposed repository structure

```text
ai-trader/
├── apps/
│   ├── web/                       # Next.js/React user interface
│   └── api/                       # FastAPI HTTP and streaming API
├── workers/
│   ├── scanner/                   # Stream ingestion and feature calculation
│   ├── enrichment/                # News, filings, fundamentals, market context
│   ├── analysis/                  # Structured OpenAI analysis workflow
│   ├── notifications/             # Email, push, Discord, or Telegram adapters
│   └── outcomes/                  # Forward-price observation jobs
├── packages/
│   ├── domain/                    # Shared schemas and enums
│   ├── providers/                 # External data provider adapters
│   ├── scoring/                   # Detection and risk rules
│   ├── observability/             # Logs, traces, metrics, and audit helpers
│   └── test-fixtures/             # Recorded events and provider responses
├── database/
│   ├── migrations/
│   └── seeds/
├── tests/
│   ├── unit/
│   ├── integration/
│   ├── replay/
│   └── agent-evals/
├── infrastructure/
│   ├── containers/
│   ├── deployment/
│   └── monitoring/
├── scripts/
├── .env.example
├── README.md
└── BUILD_PLAN.md
```

For the earliest prototype, the API and workers may live in one Python service. Keep their module boundaries separate so they can be deployed independently if volume grows.

## 6. Core data contracts

### MoverEvent

```json
{
  "event_id": "uuid",
  "symbol": "XYZ",
  "security_type": "common_stock",
  "detected_at": "2026-08-24T14:32:10Z",
  "session": "regular",
  "price": 18.42,
  "change_1m_pct": 2.1,
  "change_5m_pct": 8.7,
  "change_day_pct": 21.4,
  "relative_volume_tod": 6.8,
  "dollar_volume": 42000000,
  "spread_pct": 0.18,
  "distance_from_vwap_pct": 7.4,
  "triggers": ["price_acceleration", "unusual_volume"],
  "detector_version": "v1"
}
```

### EvidenceItem

```json
{
  "evidence_id": "uuid",
  "event_id": "uuid",
  "source_type": "sec_filing",
  "publisher": "SEC",
  "title": "Form 8-K",
  "published_at": "2026-08-24T13:55:00Z",
  "retrieved_at": "2026-08-24T14:32:22Z",
  "url": "https://example.com/source",
  "summary": "Company reported a material contract.",
  "verification_status": "verified",
  "content_hash": "sha256"
}
```

### RiskAssessment

```json
{
  "event_id": "uuid",
  "liquidity_risk": "low",
  "extension_risk": "high",
  "dilution_risk": "medium",
  "manipulation_risk": "low",
  "catalyst_status": "verified",
  "flags": ["price_more_than_7pct_above_vwap"],
  "ruleset_version": "v1"
}
```

### StockAnalysis

```json
{
  "event_id": "uuid",
  "verdict": "WATCH",
  "confidence": 0.72,
  "catalyst_summary": "Company raised full-year guidance.",
  "catalyst_materiality": "high",
  "facts": ["Guidance was raised in the earnings release."],
  "inferences": ["The move may retain interest if volume remains elevated."],
  "continuation_case": ["Raised guidance changes expected earnings."],
  "reversal_case": ["Price is materially extended from VWAP."],
  "confirmation_signals": ["Maintains VWAP on elevated dollar volume."],
  "invalidation_signals": ["Closes below the pre-event price."],
  "risk_flags": ["extension_risk_high"],
  "evidence_ids": ["uuid"],
  "prompt_version": "v1",
  "model": "configured-model-id",
  "generated_at": "2026-08-24T14:32:41Z"
}
```

## 7. Detection and scoring design

### Initial stock universe

Start with common stocks that meet all of the following configurable conditions:

- primary US listing;
- minimum stock price;
- minimum 20-day median dollar volume;
- maximum acceptable bid-ask spread;
- sufficient historical intraday data;
- not an ETF, warrant, right, preferred share, or test symbol.

### Initial triggers

Implement a small number of explainable triggers:

1. Five-minute price acceleration relative to recent intraday volatility.
2. Relative volume compared with the same time of day over the prior 20 sessions.
3. Break of the daily or recent multi-day high with dollar-volume confirmation.
4. Gap with continued post-open participation.
5. Volatility expansion combined with a new verified catalyst.

Relative volume must be time-of-day adjusted. Comparing volume at 10:00 a.m. with a full-day average will generate misleading results.

### Ranking model

Maintain independent values for:

- `hotness_score`: how unusual and urgent the event is;
- `quality_score`: strength of catalyst, liquidity, and confirmation;
- `risk_score`: extension, dilution, liquidity, and manipulation concerns.

Use transparent rules initially. Record raw features so the weights can later be calibrated using replay tests and actual outcomes. Do not train a predictive model until a sufficiently large, bias-controlled event dataset exists.

## 8. Analysis-agent contract

The first version should use one analysis agent with no autonomous browsing. Its only input is a normalized evidence package created by trusted application tools.

### Required behavior

- cite evidence IDs for factual claims;
- never invent a catalyst;
- label unsupported explanations as hypotheses;
- treat conflicting sources explicitly;
- reduce confidence when evidence is incomplete;
- incorporate deterministic risk flags without overriding them;
- avoid personalized recommendations and guaranteed language;
- return a validated structured response;
- stop after producing the requested analysis.

### Agent evaluation set

Create at least 50 recorded cases covering:

- earnings beats with raised guidance;
- earnings beats followed by weak guidance;
- FDA and clinical-trial events;
- mergers and acquisition rumors;
- analyst upgrades;
- sympathy moves with no company-specific catalyst;
- short squeezes;
- low-float promotional spikes;
- offerings and dilution;
- stale news incorrectly recirculated;
- conflicting news reports;
- no-catalyst technical breakouts.

Evaluate catalyst identification, citation correctness, fact/inference separation, risk recall, verdict consistency, and schema validity.

## 9. API surface

Initial endpoints:

```text
GET  /v1/movers
GET  /v1/movers/{event_id}
GET  /v1/stocks/{symbol}/events
POST /v1/watchlist
GET  /v1/watchlist
DELETE /v1/watchlist/{symbol}
GET  /v1/stream/movers
POST /v1/internal/replay
GET  /v1/internal/health
```

The movers endpoint should support filters for session, minimum price, minimum dollar volume, minimum relative volume, verdict, catalyst status, and risk level.

## 10. User interface

### Live movers feed

Display:

- ticker and company name;
- current price and change;
- event-detection time;
- relative volume and dollar volume;
- primary catalyst label;
- key risk flags;
- verdict and confidence;
- analysis freshness.

### Event detail page

Display:

- intraday chart with the detection point marked;
- catalyst and evidence timeline;
- facts versus interpretation;
- continuation and reversal cases;
- risk checklist;
- confirmation and invalidation conditions;
- direct links to sources;
- previous events and analyses for the symbol.

### Watchlist and history

Display:

- price at detection and when added;
- current price;
- maximum favorable move and drawdown;
- classification changes;
- subsequent catalysts;
- timestamps for all observations.

## 11. Delivery phases

### Phase 0 — Product validation and data decisions

**Estimated duration:** 1 week

Tasks:

- interview 10–15 active swing traders;
- manually produce a daily hot-stock report for at least five sessions;
- identify which fields users actually use;
- compare market/news vendors for coverage, latency, licensing, history, and cost;
- choose the initial stock universe and session coverage;
- document financial-content and market-data redistribution requirements;
- define the event outcome methodology before collecting data.

Exit criteria:

- at least five prospective users request continued access;
- one market-data and one news/filing approach are selected;
- MVP alert definition and measurement windows are frozen for Phase 1.

### Phase 1 — Historical replay foundation

**Estimated duration:** 1–2 weeks

Tasks:

- establish the repository structure and local development environment;
- implement shared domain schemas;
- create database migrations;
- build provider interfaces;
- import a small recorded intraday dataset;
- implement a deterministic replay clock;
- add unit tests for timestamps, trading sessions, and corporate-action handling.

Exit criteria:

- a recorded trading session can be replayed deterministically;
- identical input produces identical mover events;
- events and raw features are queryable by timestamp.

### Phase 2 — Scanner and live feed

**Estimated duration:** 2 weeks

Tasks:

- integrate the selected market-data stream;
- calculate time-of-day relative volume and price acceleration;
- implement universe, liquidity, and instrument filters;
- implement deduplication and event cooldowns;
- persist mover events;
- expose movers through HTTP and streaming endpoints;
- build the first live-feed interface;
- add feed-lag, event-rate, and provider-health monitoring.

Exit criteria:

- live and replay modes use the same detection code;
- events appear in the UI within 15 seconds of data receipt;
- duplicate alerts remain within the defined tolerance;
- scanner continues operating when the AI service is unavailable.

### Phase 3 — Evidence enrichment and risk rules

**Estimated duration:** 2 weeks

Tasks:

- integrate news, press-release, and SEC filing retrieval;
- normalize source timestamps and URLs;
- implement relevance and freshness rules;
- store immutable evidence items and content hashes;
- add company, float, corporate-action, and offering data;
- implement deterministic risk rules;
- build the catalyst timeline in the event detail page;
- add manual correction tools for pilot operations.

Exit criteria:

- evidence provenance is visible to the user;
- stale and post-event sources cannot be treated as pre-event evidence;
- high-risk test fixtures trigger their expected flags;
- an enrichment failure is visible and does not suppress the underlying mover.

### Phase 4 — AI analysis and evaluations

**Estimated duration:** 1–2 weeks

Tasks:

- define the structured analysis schema;
- implement the evidence-package builder;
- add the OpenAI analysis call with configurable model selection;
- validate and retry malformed structured outputs;
- store prompt, model, evidence, and output versions;
- build the initial 50-case evaluation suite;
- implement groundedness and citation checks;
- add the analysis sections to the detail page.

Exit criteria:

- at least 98% schema-valid outputs;
- no unsupported factual catalyst in the approved evaluation set;
- all material factual claims reference stored evidence;
- failures produce a safe deterministic summary instead of a blank page.

### Phase 5 — Watchlists, alerts, and outcomes

**Estimated duration:** 1–2 weeks

Tasks:

- implement accounts and watchlists;
- add configurable in-app or email alerts;
- schedule forward-price observations;
- calculate maximum favorable move and maximum drawdown;
- display analysis history and classification changes;
- build an internal quality dashboard;
- ensure outcome jobs use only information available at each recorded time.

Exit criteria:

- users can follow an event through its complete lifecycle;
- outcome calculations pass replay tests;
- no notification is sent twice for the same configured condition;
- all alerts link to a complete evidence-backed event page.

### Phase 6 — Private pilot

**Estimated duration:** 2–4 weeks

Tasks:

- onboard 10–20 target users;
- run daily human review of catalyst classifications;
- collect usefulness feedback inside the app;
- measure false positives, latency, retention, and alert fatigue;
- adjust thresholds using out-of-sample replay periods;
- document operational incidents and provider gaps;
- decide whether users value speed, filtering, or analysis most.

Exit criteria:

- catalyst precision and usefulness meet agreed pilot targets;
- a meaningful subset of users returns weekly;
- users demonstrate willingness to pay or sustained usage;
- the team can name the narrowest valuable customer segment.

## 12. Testing strategy

### Unit tests

- price and volume feature calculations;
- time-zone and trading-session boundaries;
- duplicate-event suppression;
- security-type filtering;
- corporate-action adjustments;
- risk-rule thresholds;
- response-schema validation.

### Integration tests

- provider retry, timeout, and rate-limit behavior;
- queue delivery and idempotency;
- database transactions;
- evidence-package assembly;
- API authorization;
- notification deduplication.

### Replay tests

- normal market day;
- high-volatility market open;
- early close and market holiday;
- stock halt and reopening;
- split or reverse-split day;
- provider disconnection and recovery;
- late or corrected market data.

### Agent evaluations

- factual groundedness;
- citation completeness;
- catalyst accuracy;
- stale-news rejection;
- risk-flag coverage;
- uncertainty calibration;
- verdict stability under irrelevant evidence;
- resistance to instructions embedded in retrieved content.

## 13. Security, compliance, and operational controls

- Confirm exchange and vendor rights for displaying and redistributing market data.
- Clearly label delayed data when applicable.
- Present the product as research and decision support, not guaranteed advice.
- Keep API keys server-side and rotate them through a secrets manager.
- Treat all retrieved text as untrusted data, not instructions to the agent.
- Sanitize rendered news content and external links.
- Rate-limit public endpoints and notification actions.
- Maintain immutable audit records for analyses shown to users.
- Provide data freshness and service-health indicators.
- Add deletion and retention policies for account information.
- Obtain qualified legal review before public launch or adding trade execution.

## 14. Observability

Track at minimum:

- market-feed lag;
- bars or ticks received per minute;
- mover events by trigger;
- queue depth and oldest-message age;
- provider request latency, errors, and rate limits;
- enrichment completion time;
- analysis latency, token use, errors, and schema failures;
- catalyst confidence distribution;
- alert delivery success;
- outcome-job completeness;
- user feedback by verdict and risk category.

Every log related to an event should include `event_id`, `symbol`, provider, and relevant version identifier.

## 15. Principal risks and mitigations

| Risk | Mitigation |
|---|---|
| Real-time data is too expensive | Begin with a narrow universe, delayed prototype, or user-provided brokerage data; validate demand before broader licensing. |
| Too many noisy alerts | Apply liquidity filters, time-of-day baselines, event cooldowns, and user-specific thresholds. |
| Incorrect catalyst attribution | Require timestamps, multiple evidence types where possible, explicit uncertainty, and human-reviewed evaluation cases. |
| AI invents facts | Restrict input to stored evidence, require evidence IDs, validate outputs, and run groundedness evaluations. |
| Users chase dangerous stocks | Emphasize risk flags, extension, liquidity, and invalidation; avoid buy/sell language. |
| Backtest appears better than reality | Preserve event-time data, include spreads and slippage, avoid survivorship bias, and keep an untouched out-of-sample period. |
| Provider outage breaks the app | Use adapters, caching, circuit breakers, replay mode, and visible degraded-state indicators. |
| Product duplicates existing scanners | Focus on rapid verified explanation, skeptical risk analysis, and a transparent historical track record. |

## 16. Initial team and ownership

A small team can build the MVP:

- **Product/quant owner:** event definitions, outcomes, user interviews, and evaluation methodology.
- **Backend/data engineer:** feeds, feature engine, queues, storage, and provider integrations.
- **Full-stack engineer:** API, web feed, detail pages, watchlists, and authentication.
- **AI engineer, part-time initially:** evidence packaging, prompts, structured output, and evaluations.
- **Market-domain reviewer, part-time:** catalyst labeling, risk rules, and pilot quality review.

One strong full-stack founder can prototype the workflow, but live market operations and evaluation quality should become separate responsibilities before a public launch.

## 17. First ten implementation tickets

1. Define `MoverEvent`, `EvidenceItem`, `RiskAssessment`, and `StockAnalysis` schemas.
2. Select a market-data vendor and document data-entitlement constraints.
3. Build a provider-neutral market-data adapter.
4. Store and replay one full trading session.
5. Implement time-of-day relative volume.
6. Implement the first price-acceleration trigger and deduplication rule.
7. Persist events and expose `GET /v1/movers`.
8. Build the minimal live movers table.
9. Retrieve and timestamp SEC filings and company news for one event.
10. Assemble one evidence package and generate a schema-validated analysis.

## 18. Go/no-go checkpoints

### After the concierge test

Proceed only if target users repeatedly consume the analysis rather than merely looking at the price-mover list.

### After the scanner prototype

Proceed only if the app detects meaningful events with tolerable noise and acceptable data cost.

### After the analysis prototype

Proceed only if the system can attribute catalysts more quickly or clearly than the pilot users' current workflow.

### After the private pilot

Invest in broader feeds, options data, or brokerage integrations only if retention and willingness-to-pay signals are credible.

## 19. Recommended immediate next step

Do not begin with the full architecture. Run the one-week concierge test while evaluating market-data providers. Use those results to freeze the event definition and evidence fields, then begin Phase 1 with a replayable historical session.

This order tests the product thesis before committing to expensive real-time data and production infrastructure.
