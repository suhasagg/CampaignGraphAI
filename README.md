# CampaignGraph AI

**Counterfactual marketing intelligence for Experience Cloud-style ecosystems.** Independent reference implementation; not affiliated with Adobe. Explore hypothetical interventions using a graph of audiences, channels, campaigns, creatives, journeys, experiments and policies. Compare paired synthetic outcomes, inspect the evidence trail, and approve a proposed analysis without activating campaigns.

## Product architecture at a glance

![CampaignGraph AI system architecture](docs/graphics/architecture.svg)

## What is implemented

- Persistent multi-tenant SQLite property graph with bounded transactional imports and provenance.
- TF-IDF ranking, optional OpenAI semantic embeddings, bounded two-hop graph traversal, relationship paths and evidence citations.
- Native LangGraph supervisor, four compiled specialist subgraphs, parallel fan-out and explicit fan-in, deterministic simulator, evaluator and synthesizer.
- Optional LLM evidence-grounded commentary with citation ID validation; deterministic default and fallback. The LLM never controls numerical results or approval.
- Counterfactual scenarios with shared Monte Carlo draws, saturating channel response, uncertain propensity, fatigue, audience overlap and creative/journey multipliers.
- FastAPI REST API, validated inputs, API-key roles, independent reviewer approvals, persistent history and audit events.
- Responsive browser dashboard with scenario form, baseline/proposed metrics, evidence graph, traces and review controls.
- Docker Compose, automated test suite and GitHub Actions configuration.

## Run

Python 3.11/3.12 recommended. Docker is the simplest route:

```bash
docker compose up --build
```

Open http://localhost:8000 (dashboard), or http://localhost:8000/docs (OpenAPI). Development-only API keys: `demo-analyst`, `demo-reviewer`, `demo-admin`. The default browser form uses the analyst key. Use a separate reviewer key to approve an analysis. No messaging, ad buying or Adobe activation endpoints exist.

Alternatively:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn app.main:app --host 127.0.0.1 --port 8000
python -m pytest -q
```

The database lives in `data/campaign.db` by default. To use `.env.example`, copy it to `.env`, set values and export them via your shell or deployment platform; the application reads environment variables, not the file automatically. The Compose configuration does not automatically pass arbitrary `.env` variables to the container.

## Example request

```bash
curl -s http://localhost:8000/api/simulations \
  -H 'X-API-Key: demo-analyst' \
  -H 'Content-Type: application/json' \
  --data @examples/scenario.json
```

This scenario shifts $6,000 from paid search into email, keeps total media spend at $30,000, and tests an offer creative with an email-first journey. Results depend on synthetic assumptions. The question is retrieval context only: numerical interventions come from the explicit scenario fields, not automatic natural-language interpretation.

## Simulation visualizations

![Synthetic counterfactual simulation and baseline versus proposed budget allocation](docs/graphics/simulation.svg)

Example output from 2,000 paired synthetic Monte Carlo draws. The displayed revenue and conversion changes are modelled, not observed causal lift or a validated forecast.

## Campaign knowledge graph

![Selected campaign knowledge graph relationships](docs/graphics/knowledge-graph.svg)

The diagram shows selected actual relationships from `app/seed.py`, including campaign targets, creative and journey usage, illustrative holdout evidence, and channel consent restrictions.

## Architecture

```mermaid
flowchart TD
    UI[Scenario dashboard] --> API[FastAPI / tenant and role checks]
    API --> S[Supervisor]
    S --> A[Audience subgraph]
    S --> C[Campaign subgraph]
    S --> CR[Creative and journey subgraph]
    S --> G[Governance subgraph]
    KG[(Persistent property graph)] --> A & C & CR & G
    A & C & CR & G --> J[Fan-in and paired simulation]
    J --> E[Policy and evidence evaluator]
    E --> F[Synthesizer / optional LLM]
    F --> H[(Run history and audit)]
    H --> R[Independent human review]
```

The list-form LangGraph edge waits for all four specialist branches before running simulation. Branches write distinct state keys and append trace entries with a reducer. Graph retrieval expands from query-ranked nodes and explicit scenario entity anchors, preserving edge paths and sources. The graph supplies context and governance evidence; the numerical response model is **not** learned from the graph.

## API

| Method | Route | Role |
|---|---|---|
| GET | `/health` | Public |
| GET | `/api/graph` | Authenticated |
| POST | `/api/graph/import` | Admin |
| POST | `/api/simulations` | Analyst / admin |
| GET | `/api/simulations` | Authenticated |
| GET | `/api/simulations/{id}` | Authenticated |
| POST | `/api/simulations/{id}/decision` | Independent reviewer / admin |
| GET | `/api/simulations/{id}/audit` | Authenticated |

Every protected route derives tenant scope from the API key, never from a request parameter. Imported edge endpoints must exist in the same tenant. Approvals are atomic and only permitted on pending runs. Approval is of the analysis only, not campaign execution. See [integration guide](docs/adobe-integration.md), [simulation methodology](docs/model.md), and [deployment notes](docs/deployment.md).

## Repository layout

```text
app/
  main.py          API, roles, lifecycle
  models.py        Strict input schemas
  store.py         Graph and audit persistence
  seed.py          Synthetic demo graph
  retrieval.py     GraphRAG ranking and traversal
  simulation.py    Paired counterfactual simulator
  workflow.py      Supervisor, subgraphs, evaluator
  narrative.py     Optional LLM commentary
  static/          HTML, CSS, JavaScript dashboard
tests/             Core and API tests
examples/          Sample scenario and import
docs/              Architecture and operating guidance
```

## Limitations and verification

This is a production-oriented reference implementation, not a certified enterprise deployment. No actual Adobe credentials or real campaign data are included. Simulation parameters are hypothetical, not calibrated; causal effects are not identified. Graph retrieval uses an in-process graph snapshot and TF-IDF, with optional remote embedding retrieval for small graphs (up to 256 nodes); the full graph is bounded but not intended for large-scale CDP workloads. The agents are specialized deterministic workflows by default, not unrestricted autonomous LLM agents. Optional remote LLM text is not guaranteed factually entailed by cited evidence. Review policy is illustrative and fixed in code. Production authentication, rate limiting, data retention, monitoring, secrets management, load testing, calibrated causal inference and integration validation remain required. Local verification: core tests executed; native LangGraph/API tests skipped in the authoring environment because the dependency was unavailable. CI is configured to run these once dependencies are installed.

## Google Ads engineering — repository-specific visual design gallery

Existing paired Monte Carlo and evidence-grounded campaign scenarios; proposed Google Ads adaptation. The following ten diagrams are independent design proposals, not claims of implemented Google connectors or measured performance. Conceptual data inputs: Google Ads campaign reports, GA4 conversion aggregates, BigQuery scenario inputs.

### Adaptation strategy for the current repository

Reuse app/models.py, retrieval.py, simulation.py, workflow.py and store.py. Add a read-only Ads/GA4 ingestion layer and calibrated scenario parameter contract. The existing paired simulator models hypothetical outcomes, not Google's auction or causal lift.

Google integration references: [Google Ads reporting](https://developers.google.com/google-ads/api/docs/reporting/uireports) · [GA4 Data API](https://developers.google.com/analytics/devguides/reporting/data/v1). These are proposed adapter contracts; live data access and field compatibility must be validated separately.

### 01. Scenario compiler

![CampaignGraphAI: Scenario compiler](docs/graphics/google-ads/01-system-architecture.svg)

**What this graphic shows:** Pin the baseline revision and validate budget, channel and intervention assumptions. Use identical random draws to compare counterfactual outcomes.

**Reading the diagram:** Baseline campaign → intervention budget → channel constraints → seeded draws → scenario report. The flow represents proposed processing or decision dependencies, not external API execution.

**Step-by-step workflow:** Validate baseline budget, intervention amounts, channel response parameters and entity anchors. Pin a graph revision and seed; compile explicit numeric inputs into paired simulation jobs.

**How to adapt the current repository:** Extend models.py with an Ads scenario input schema and normalized campaign IDs. Keep simulation.py numeric inputs explicit rather than letting the LLM infer spend.

**Outputs, failure handling and validation:** Reject negative budgets, currency mismatch and missing parameters; verify identical inputs and seed yield identical results.

### 02. Campaign causal-assumption graph

![CampaignGraphAI: Campaign causal-assumption graph](docs/graphics/google-ads/02-knowledge-graph.svg)

**What this graphic shows:** Connect campaign to channel, audience overlap and creative multipliers. These are modeling relationships and assumptions, not causal relationships learned from Google data.

**Reading the diagram:** Campaign · Channel · Audience overlap · Creative · Journey · Outcome. Links are conceptual associations; use the accompanying text for direction and semantics.

**Step-by-step workflow:** Connect campaigns to channels, audiences, creatives and journeys; attach evidence and consent constraints. Identify which edges inform assumptions versus metadata relationships.

**How to adapt the current repository:** Reuse the SQLite property graph and retrieval.py bounded traversal. Add source-qualified Ads resource IDs and edge types for reporting context; do not treat links as causal DAG identification.

**Outputs, failure handling and validation:** Test endpoint integrity and provenance; label each response multiplier as assumed, estimated or experimentally measured.

### 03. Specialist scenario orchestration

![CampaignGraphAI: Specialist scenario orchestration](docs/graphics/google-ads/03-agent-workflow.svg)

**What this graphic shows:** Parallel evidence checks and bounded retrieval prepare inputs for deterministic simulation. The language model may explain but must not determine numeric outputs.

**Reading the diagram:** Scenario request → graph specialist / parallel alternative: assumptions specialist / parallel alternative: policy specialist → simulator → evaluator. The flow represents proposed processing or decision dependencies, not external API execution.

**Step-by-step workflow:** Supervisor fans out to audience, campaign, creative/journey and governance specialists. Their distinct state keys join before the simulator; evaluator checks policy and evidence before narrative.

**How to adapt the current repository:** Reuse native LangGraph workflow.py, including list-edge barrier; extend specialists to understand Google channel labels and conversion definitions.

**Outputs, failure handling and validation:** Test missing specialist results, concurrent writes and evaluator rejection; ensure the narrative cannot override numeric output.

### 04. Paired Monte Carlo model

![CampaignGraphAI: Paired Monte Carlo model](docs/graphics/google-ads/04-data-pipeline.svg)

**What this graphic shows:** Shared random draws reduce variance in comparisons. Report distributions and uncertainty instead of a single guaranteed ROAS estimate.

**Reading the diagram:** Common seed → baseline draws / parallel alternative: intervention draws → paired delta → quantiles. The flow represents proposed processing or decision dependencies, not external API execution.

**Step-by-step workflow:** Generate a common set of random draws, evaluate baseline and proposed spend under the same draw, subtract paired outcomes and summarize quantiles of the delta.

**How to adapt the current repository:** Retain simulation.py shared-random-number logic; introduce versioned, calibrated parameters from approved history or experiments only when available.

**Outputs, failure handling and validation:** Check zero-change delta, fixed-seed replay and distribution sensitivity; report intervals as conditional model uncertainty.

### 05. Spend-response sensitivity

![CampaignGraphAI: Spend-response sensitivity](docs/graphics/google-ads/05-governance.svg)

**What this graphic shows:** The simulator uses saturating response and overlap/fatigue assumptions. Stress-test parameters rather than interpreting a synthetic curve as calibrated auction behavior.

**Reading the diagram:** Spend cap → saturation curve → overlap adjustment → fatigue multiplier → modeled conversions. The flow represents proposed processing or decision dependencies, not external API execution.

**Step-by-step workflow:** Translate spend through a saturating response curve, adjust for overlap and fatigue, multiply by assumed conversion/revenue factors and compute modeled ROAS.

**How to adapt the current repository:** Reuse current simulator response functions; add campaign-type-specific parameter sets and disclose assumptions. Do not approximate proprietary Smart Bidding rules as fact.

**Outputs, failure handling and validation:** Sweep response slopes, fatigue and overlap; inspect budget conservation and diminishing marginal return under the chosen model.

### 06. Scenario verification

![CampaignGraphAI: Scenario verification](docs/graphics/google-ads/06-evaluation.svg)

**What this graphic shows:** Independent reviewers inspect reproducible metrics and evidence. Approval records an analysis decision only, never a live campaign activation.

**Reading the diagram:** Snapshot hash → replay draws → recompute revenue → check citations → approve analysis. The flow represents proposed processing or decision dependencies, not external API execution.

**Step-by-step workflow:** Re-run scenario from stored inputs and revision, reconcile revenue, spend and evidence, then present the result for an independent reviewer.

**How to adapt the current repository:** Reuse store.py history/audit and decision endpoints. Include source-report revisions and assumption IDs in the audit digest; approval remains analysis-only.

**Outputs, failure handling and validation:** Reject stale snapshots and changed inputs; verify reviewer role and no activation call is reachable.

### 07. Channel budget shift walkthrough

![CampaignGraphAI: Channel budget shift walkthrough](docs/graphics/google-ads/07-use-case.svg)

**What this graphic shows:** Illustrative budget redistribution is conditional on explicit response assumptions. Do not equate the modeled result with actual Smart Bidding behavior.

**Reading the diagram:** Search baseline → proposed shift → Performance Max scenario → compare contribution → human review. The flow represents proposed processing or decision dependencies, not external API execution.

**Step-by-step workflow:** Create a hypothetical fixed-total-budget shift from Search to Performance Max; retrieve channel/creative evidence, simulate both allocations and compare modeled contribution and downside.

**How to adapt the current repository:** Map Google campaign IDs and campaign types into existing scenario schema; estimate inputs independently and do not infer auction behavior from campaign labels.

**Outputs, failure handling and validation:** Report spend conservation, paired delta quantiles and assumptions; human decides whether to run a real controlled experiment.

### 08. Campaign reporting integration

![CampaignGraphAI: Campaign reporting integration](docs/graphics/google-ads/08-cloud-deployment.svg)

**What this graphic shows:** A read-only adapter would reconcile account timezone, cost micros, currency and conversion definitions before populating scenario inputs.

**Reading the diagram:** GAQL campaign aggregate → date/currency normalization → BigQuery scenarios → conversion aggregates → scenario store. The flow represents proposed processing or decision dependencies, not external API execution.

**Step-by-step workflow:** Query compatible campaign/day reporting fields, normalize cost_micros to account currency, reconcile conversion windows and align GA4 aggregate metrics. Stage partitioned features before importing.

**How to adapt the current repository:** Add app/google_ads.py and a GA4 reporting adapter as proposed modules; use store.py validated graph imports and maintain separate source metric definitions.

**Outputs, failure handling and validation:** Mock pagination/quota errors; reject mixed currencies, incompatible attribution windows and silently missing conversions.

### 09. Counterfactual validity boundaries

![CampaignGraphAI: Counterfactual validity boundaries](docs/graphics/google-ads/09-domain-controls.svg)

**What this graphic shows:** Graph dependencies and simulations cannot establish causal uplift. Randomized experiments or suitable quasi-experimental methods are needed for causal validation.

**Reading the diagram:** Unobserved confounders · Attribution lag · Auction changes · Seasonality · Synthetic assumptions. Links are conceptual associations; use the accompanying text for direction and semantics.

**Step-by-step workflow:** Identify competing explanations for observed change: seasonality, demand, conversion lag and unobserved auction conditions. Separate scenario estimates from causal evidence.

**How to adapt the current repository:** Keep simulation outputs as model-based decision support. Add an experiment-evidence node type and require randomized or justified quasi-experimental estimates before making causal claims.

**Outputs, failure handling and validation:** Test that reports never label hypothetical uplift as observed; record assumptions, confidence limitations and alternative explanations.

### 10. Simulation regression suite

![CampaignGraphAI: Simulation regression suite](docs/graphics/google-ads/10-domain-validation.svg)

**What this graphic shows:** Test reproducibility, budget conservation and numerical sensitivity. Define acceptance criteria before a real integration.

**Reading the diagram:** Fixed seed → zero-change baseline → conservation checks → parameter sweeps → confidence intervals. The flow represents proposed processing or decision dependencies, not external API execution.

**Step-by-step workflow:** Run no-op interventions, fixed seeds, extreme budget caps, sensitivity sweeps and review authorization tests. Compare exact numeric output or tolerance-defined values.

**How to adapt the current repository:** Extend tests/ with mocked Ads data and versioned golden scenarios; separate retrieval evaluation from simulation numerical accuracy.

**Outputs, failure handling and validation:** Use budget conservation, determinism, citation completeness and policy rejection as release gates; no measured Ads benchmark claimed.

