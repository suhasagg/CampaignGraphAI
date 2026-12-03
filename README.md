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

## Google Ads applicability — proposed reference design

![Google Ads campaign scenario lab: proposed architecture and illustrative relationship path](docs/graphics/google-ads-reference.svg)

Compare spend shifts and hypothetical outcomes; assumptions are not causal proof. This graphic describes a **proposed adaptation**, not an implemented or certified Google Ads integration. Google services shown are conceptual integration points. This independent project is not affiliated with or endorsed by Google. Existing implementation and operational limits remain unchanged.

## Google Ads engineering — detailed visual reference gallery

Eight conceptual diagrams describe proposed Google Ads adaptations, not deployed functionality, benchmark results or affiliation.

### End-to-end reference architecture

![End-to-end reference architecture](docs/graphics/google-ads/01-system-architecture.svg)

### Typed advertising knowledge graph

![Typed advertising knowledge graph](docs/graphics/google-ads/02-knowledge-graph.svg)

### Bounded multi-agent reasoning

![Bounded multi-agent reasoning](docs/graphics/google-ads/03-agent-workflow.svg)

### Data ingestion and freshness

![Data ingestion and freshness](docs/graphics/google-ads/04-data-pipeline.svg)

### Security and human approval

![Security and human approval](docs/graphics/google-ads/05-governance.svg)

### GraphRAG evaluation and SLO plan

![GraphRAG evaluation and SLO plan](docs/graphics/google-ads/06-evaluation.svg)

### Advertising decision walkthrough

![Advertising decision walkthrough](docs/graphics/google-ads/07-use-case.svg)

### Google Cloud deployment blueprint

![Google Cloud deployment blueprint](docs/graphics/google-ads/08-cloud-deployment.svg)
