# QueryPilot — Text-to-SQL Analyst Agent

QueryPilot translates plain-English business questions into validated, read-only SQL over a reproducible synthetic Indian digital-payments dataset. It uses **LangGraph** for agent orchestration and **LangChain's ChatGoogleGenerativeAI** integration for Gemini model calls. It returns a table, an auto-selected Plotly chart, a grounded insight, and the SQL that ran.

## Measured Gemini evaluation

Latest full run: **62.5% execution accuracy** across 40 questions using Gemini and the local 200,000-transaction dataset. Result sets—not SQL strings—are compared with the gold queries.

| Difficulty | Accuracy |
|---|---:|
| Easy | 66.7% |
| Medium | 68.8% |
| Hard | 25.0% |
| Adversarial / unsafe | 100.0% (4 / 4 refused correctly) |

- Average end-to-end query latency: 1.30 s
- Average repair attempts: 0.00
- Full machine-readable and Markdown report: [full_20261211_233646.md](eval/reports/full_20261211_233646.md)

These are an honest baseline, not a claimed production benchmark. The hard-query gap identifies the next iteration: stronger few-shot SQL examples, date-resolution rules, and repair prompts.

## What is included

- LangGraph state machine: understand → schema context → SQL → validate → execute → repair (max 3) → chart → insight → audit log
- AST-level SQL safety with `sqlglot`: a single SELECT/CTE only, comment rejection, allow-listed tables, automatic `LIMIT 1000`
- Defense in depth: Docker/Postgres provisions a `SELECT`-only `querypilot_ro` role; SQLite is the no-setup local fallback
- Reproducible synthetic data (default 200,000 transactions, fixed seed) with seasonality, payment failures, refunds, and regional patterns
- Streamlit UI, Plotly visualizations, JSONL audit log, 40-item evaluation set, and pytest coverage

## Quick start

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python scripts/seed_data.py
pytest -q
streamlit run app/main.py
```

The default `LLM_PROVIDER=mock` is deterministic and needs no key. Gemini is supported through the official `google-genai` SDK:

```env
LLM_PROVIDER=gemini
LLM_API_KEY=your_gemini_api_key
LLM_MODEL=gemini-2.5-flash
```

OpenAI is also available. The provider boundary is isolated in `app/agent/llm.py`.

## Docker/Postgres

```bash
docker-compose up -d db
export ADMIN_DATABASE_URL=postgresql+psycopg://querypilot_admin:querypilot_admin@localhost:5432/querypilot
export DATABASE_URL=postgresql+psycopg://querypilot_ro:querypilot_ro@localhost:5432/querypilot
python scripts/seed_data.py
docker-compose up app
```

## Deploy to Render

The repository includes [render.yaml](render.yaml). Push the project to GitHub, create a Render Blueprint from the repository, then provide `LLM_API_KEY`, `DATABASE_URL`, and `ADMIN_DATABASE_URL` as private environment variables. Use a managed Postgres provider such as Neon or Supabase for the two database URLs and run `python scripts/seed_data.py` once against the admin URL.

`DATABASE_URL` must use the dedicated `querypilot_ro` account; never use the admin URL in the deployed app.

For local Docker, `docker compose up -d --build` now reads `LLM_PROVIDER`, `LLM_API_KEY`, and `LLM_MODEL` from your ignored `.env` file at container start; the key is never copied into the image.

## Architecture

![QueryPilot architecture](docs/architecture.svg)

## Safety model

The validator accepts only one `SELECT` or `WITH` statement, rejects comments and unsafe syntax, restricts tables, and caps results. It is not the only control: the Postgres application account has no write grants and execution has a statement timeout. User questions are always passed as untrusted data to the SQL generator.

## Evaluation

```bash
python eval/run_eval.py --config baseline
python eval/run_eval.py --config full
```

Reports are timestamped in `eval/reports/`. The scorer compares generated and gold **result sets** (not SQL text), with an explicit adversarial-refusal check. The mock provider intentionally supports only representative prompts; run the full benchmark with a configured LLM before publishing any portfolio metrics.

## Layout

```
app/agent/      LangGraph state, prompts, provider interface, nodes
app/db/         connection, contextual schema retrieval, AST validator
app/viz/        chart selection and Plotly rendering
scripts/        deterministic dataset seeding
schema/         plain-English schema context
eval/           question suite, result-set scorer, reports
tests/          guardrail and chart selection tests
```

## Design notes

See [docs/DECISIONS.md](docs/DECISIONS.md). The dataset has no real personal data. Relative-date resolution and provider support for Anthropic/Gemini are intentionally scoped next steps before production deployment.
