# LegalMind AI

> Multi-agent AI system for CA (Chartered Accountant) and Advocate SaaS platforms.

**Stack:** Python 3.13 · FastAPI · LiteLLM · Google Gemini · Redis · MySQL

## Features

- **7 Specialized Agents** — Planner, Data, Research, Automation, Validator, CA, Advocate
- **Multi-Tenant** — Tenant isolation for multiple law firms on one system
- **Multi-LLM** — Gemini, Anthropic, OpenRouter with tier-based routing & fallback chains
- **TOON Compression** — Token Oriented Object Notation for 30–60% token savings
- **AQL Fast-Track** — Simple queries execute without LLM calls
- **A2A Communication** — Inter-agent messaging bus
- **Hot Memory** — Redis-based conversation history for multi-turn chat
- **Document Processing** — Auto form fill from Aadhaar/PAN documents
- **Budget Guard** — Daily/monthly API spend limits

## Quick Start

```bash
# 1. Clone the repo
git clone https://github.com/your-org/legalMind-ai.git
cd legalMind-ai

# 2. Install dependencies (requires Python 3.13+ and uv)
uv sync

# 3. Setup environment
cp .env.example .env
# Edit .env — add your API keys (at minimum GOOGLE_API_KEY and API_SECRET_KEY)

# 4. Start Redis (required for Hot Memory)
redis-server

# 5. Run the server
uv run uvicorn api.main:app --reload --host 0.0.0.0 --port 8000
```

Visit `http://localhost:8000` for the dashboard, or `http://localhost:8000/docs` for API docs.

## Environment Variables

See [.env.example](.env.example) for all required variables. At minimum you need:

| Variable | Required | Description |
|----------|----------|-------------|
| `GOOGLE_API_KEY` | Yes (or another LLM key) | Google Gemini API key |
| `API_SECRET_KEY` | Yes | Auth key for X-API-Key header |
| `REDIS_URL` | No | Redis connection URL (default: `redis://localhost:6379`) |
| `OPENROUTER_API_KEY` | No | OpenRouter API key for multi-provider access |
| `ANTHROPIC_API_KEY` | No | Anthropic API key for Claude models |

## Project Structure

```
agents/          # 7 specialized AI agents + orchestrator
api/             # FastAPI endpoints — chat, dashboard, LLM config
config/          # Settings (Pydantic BaseSettings from .env)
core/            # LLM Router, Memory, Registry, TOON, A2A, AQL
docs/            # Project documentation, API docs, PHP integration guide
document_processor/  # Document classification + auto form fill
prompts/         # System prompts for each agent
static/          # Dashboard frontend (HTML/CSS/JS)
tools/           # Agent tools — case, billing, compliance, research
```

## Documentation

- [Project Documentation](docs/PROJECT-DOCUMENTATION.md) — Full architecture & API reference
- [Postman API Docs](docs/Postman-API-Documentation.md) — API testing guide
- [PHP Integration Guide](docs/PHP-Integration-Guide.md) — Connect your PHP SaaS backend

## API Endpoints

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| `GET` | `/health` | No | Health check |
| `POST` | `/chat` | Yes | Main chat — runs agent pipeline |
| `POST` | `/process-documents` | Yes | Document auto form fill |
| `GET` | `/dashboard/*` | No | Dashboard data endpoints |
| `GET/POST` | `/dashboard/llm-config/*` | No | LLM configuration |

## Contributing

1. Create a feature branch from `main`
2. Copy `.env.example` to `.env` and add your keys
3. Never commit `.env` or any API keys
4. Run `uv run ruff check .` before pushing
5. Test with `uv run pytest`

## License

Proprietary — All rights reserved.
