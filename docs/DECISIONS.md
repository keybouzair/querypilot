# Design decisions

- SQLite is the local default so reviewers can run the project without Docker; the same SQLAlchemy layer supports Postgres in production.
- SQL is validated with sqlglot's AST, never regular expressions. Database privileges remain the second line of defense.
- The default `mock` provider is deterministic and intentionally limited to common benchmark patterns. Configure OpenAI, Anthropic, or Gemini for natural-language SQL generation.
- Insights are generated deterministically from result rows, avoiding fabricated LLM figures.
- Relative dates are resolved from the database maximum transaction date, not the machine clock, so benchmark answers stay reproducible.
- Docker Compose seeds through the admin URL before starting the app; only the read-only URL is passed to the application container.
