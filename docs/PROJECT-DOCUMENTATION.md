# LegalMind AI — Complete Project Documentation

> Multi-agent AI system for CA (Chartered Accountant) and Advocate SaaS platforms.  
> Stack: Python 3.13 · FastAPI · LiteLLM · Google Gemini · Redis · MySQL

---

## Table of Contents

1. [Project Overview](#1-project-overview)
2. [Architecture Diagram](#2-architecture-diagram)
3. [Directory Structure](#3-directory-structure)
4. [Setup & Installation](#4-setup--installation)
5. [Environment Variables](#5-environment-variables)
6. [Agent System](#6-agent-system)
7. [Core Modules](#7-core-modules)
8. [API Reference](#8-api-reference)
9. [Data Layer](#9-data-layer)
10. [Document Processor](#10-document-processor)
11. [Tools Reference](#11-tools-reference)
12. [LLM Router](#12-llm-router)
13. [Frontend (Static UI)](#13-frontend-static-ui)
14. [Testing](#14-testing)
15. [Deployment](#15-deployment)

---

## 1. Project Overview

LegalMind AI ek **multi-agent pipeline** hai jo CA aur Advocate firms ke liye banaya gaya hai. PHP-based SaaS backend se connect hota hai aur natural language queries ko structured responses mein convert karta hai.

### Key Features

| Feature | Description |
|---------|-------------|
| **Multi-Agent Pipeline** | 7 specialized agents — planner, data, research, automation, validator, CA, advocate |
| **Multi-Tenant** | Tenant isolation — ek hi system pe multiple law firms |
| **Multi-LLM** | Gemini, Anthropic, OpenRouter — tier-based routing |
| **TOON Compression** | Token Oriented Object Notation — 30–60% token savings |
| **AQL Fast-Track** | Agent Query Language — simple queries bina LLM ke execute |
| **A2A Communication** | Agents ek dusre se baat kar sakte hain |
| **Hot Memory** | Redis-based conversation history — multi-turn chat |
| **Document Processing** | Aadhar/PAN se auto form fill |
| **Budget Guard** | Daily/monthly API spend limits |

### Use Cases

- Case status check, hearing schedule, legal notice draft
- Invoice create, payment track, expense record
- GST compliance, ITR status, tax audit risk
- Legal precedent search, statute lookup
- Document classification + form auto-fill

---

## 2. Architecture Diagram

```
PHP Frontend / SaaS Backend
         │
         │  POST /chat  (X-API-Key header)
         ▼
┌─────────────────────────────────────────────────────┐
│                    FastAPI Server                    │
│                   api/main.py                        │
│                                                      │
│   /chat ─────────────────────────────────────────   │
│   /process-documents                                 │
│   /dashboard/* (monitoring + data)                   │
│   /dashboard/llm-config (model management)           │
└──────────────────┬──────────────────────────────────┘
                   │
                   ▼
┌─────────────────────────────────────────────────────┐
│                  Orchestrator                        │
│              agents/orchestrator.py                  │
│                                                      │
│  1. Simple query check  → instant response           │
│  2. General query check → redirect                   │
│  3. TOON context compress                            │
│  4. Planner Agent       → intent + routing           │
│  5. AQL fast-track?     → execute directly           │
│  6. Specialist Agent    → tools + LLM                │
│  7. Validator Agent     → confidence + format        │
└──────────────────┬──────────────────────────────────┘
                   │
         ┌─────────┴──────────┐
         │                    │
         ▼                    ▼
┌────────────────┐   ┌──────────────────┐
│  Specialist    │   │   Core Systems   │
│  Agents        │   │                  │
│                │   │  LLM Router      │
│  data          │   │  A2A Bus         │
│  research      │   │  Hot Memory      │
│  automation    │   │  TOON Engine     │
│  ca            │   │  AQL Parser      │
│  advocate      │   │  Tool Registry   │
└────────────────┘   └──────────────────┘
         │
         ▼
┌─────────────────┐
│  External APIs  │
│                 │
│  Google Gemini  │
│  Anthropic      │
│  OpenRouter     │
│  Redis          │
│  MySQL (future) │
└─────────────────┘
```

---

## 3. Directory Structure

```
legalMind-ai/
│
├── api/                        # FastAPI endpoints
│   ├── main.py                 # App entry point, 3 core endpoints
│   ├── auth.py                 # API key authentication
│   ├── dashboard.py            # Monitoring + data endpoints
│   ├── llm_config.py           # LLM model management API
│   └── schemas.py              # API request/response models
│
├── agents/                     # 7-agent pipeline
│   ├── base_agent.py           # Parent class — LLM Router se connect
│   ├── orchestrator.py         # Pipeline director
│   ├── planner_agent.py        # Intent detection + routing
│   ├── data_agent.py           # Database fetch agent
│   ├── research_agent.py       # Legal research agent
│   ├── automation_agent.py     # Write operations agent
│   ├── validator_agent.py      # Response quality check
│   ├── ca_agent.py             # Chartered Accountant specialist
│   ├── advocate_agent.py       # Legal strategy specialist
│   └── schemas.py              # Pydantic models (request/response)
│
├── core/
│   ├── a2a/                    # Agent-to-Agent communication
│   │   └── bus.py              # Message bus (singleton)
│   ├── aql/                    # Agent Query Language
│   │   ├── Parser.py           # Deterministic command parser
│   │   └── formatter.py        # AQL output formatter
│   ├── llm_router/             # Multi-provider LLM routing
│   │   ├── router.py           # Main router (budget, cache, TOON)
│   │   ├── config.py           # Tier + budget config
│   │   ├── providers.py        # LiteLLM call wrapper
│   │   └── provider_registry.py # Runtime provider management
│   ├── memory/
│   │   ├── hot.py              # Redis conversation history
│   │   └── manager.py          # Memory unified interface
│   ├── registry/
│   │   ├── agent_registry.py   # Agent registration + discovery
│   │   ├── tool_registry.py    # Tool registration + discovery
│   │   └── setup.py            # Startup registration
│   └── toon/
│       └── engine.py           # TOON compression engine
│
├── document_processor/
│   ├── doc_classifier.py       # Document type detection + extraction
│   ├── form_filler.py          # Multi-doc form auto-fill
│   └── templates/
│       └── client_form.json    # Client form field definitions
│
├── prompts/                    # System prompt files
│   ├── planner_system.txt
│   ├── research_system.txt
│   ├── automation_system.txt
│   ├── data_system.txt
│   ├── validator_system.txt
│   └── (advocate + ca — inline in agent files)
│
├── tools/                      # Tool definitions (JSON schema)
│   ├── case_tools.py
│   ├── billing_tools.py
│   ├── research_tools.py
│   ├── compliance_tools.py
│   └── advocate_tools.py
│
├── static/                     # Frontend dashboard
│   ├── index.html
│   ├── app.js
│   └── style.css
│
├── config/
│   └── settings.py             # Pydantic settings (env vars)
│
├── dummy_data.py               # Test data (51 clients, 30 cases...)
├── dummy_data.sql              # Same data as SQL INSERTs (for MySQL)
├── main.py                     # Dev entry point
├── test.py                     # Quick tests
├── pyproject.toml              # Dependencies (uv)
│
├── docs/                       # Documentation
│   ├── PROJECT-DOCUMENTATION.md  (this file)
│   └── PHP-Integration-Guide.md
│
└── thunder-tests/
    └── LegalMind-AI-APIs.json  # Thunder Client collection (26 requests)
```

---

## 4. Setup & Installation

### Prerequisites

- Python 3.13+
- [uv](https://docs.astral.sh/uv/) package manager
- Redis (optional — falls back to in-memory if unavailable)
- Google Gemini API key (minimum required)

### Install

```bash
# Clone / open the project
cd /Users/qubitrondev/legalMind-ai

# Install dependencies with uv
uv sync

# Activate virtual environment
source .venv/bin/activate
```

### Configure Environment

```bash
cp .env.example .env   # agar example file ho
# ya seedha .env banao
```

`.env` file mein yeh daalo (minimum):

```env
GOOGLE_API_KEY=your_gemini_api_key
API_SECRET_KEY=your-secret-key-here
REDIS_URL=redis://localhost:6379
```

### Start Server

```bash
uv run uvicorn api.main:app --reload --port 8000
```

Server start hone pe logs mein dikhega:
```
[Server] Starting LegalMind AI...
[Server] 7 agents ready.
[Server] A2A bus: 5 agents registered
[Server] Ready to serve requests!
```

### Verify

```bash
curl http://127.0.0.1:8000/health
# → {"status": "ok", "app_name": "LegalMind-AI"}
```

---

## 5. Environment Variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `API_SECRET_KEY` | ✅ Yes | — | `X-API-Key` header value for auth |
| `GOOGLE_API_KEY` | ✅ Yes | — | Google Gemini API key |
| `ANTHROPIC_API_KEY` | No | `""` | Claude models ke liye |
| `OPENROUTER_API_KEY` | No | `""` | OpenRouter models ke liye |
| `REDIS_URL` | No | `redis://localhost:6379` | Hot memory + budget tracking |
| `REDIS_TTL` | No | `86400` | Session history TTL (seconds) |
| `APP_ENV` | No | `development` | `development` / `production` |
| `LOG_LEVEL` | No | `DEBUG` | Python logging level |

---

## 6. Agent System

### Pipeline Flow

```
User Query
    │
    ├─► [Simple check] "hi", "thanks" → instant response (0 LLM calls)
    ├─► [General check] cricket, weather → polite redirect (0 LLM calls)
    │
    ▼
[Planner Agent] — small model (fast)
    │  intent, module, next_agent, aql?
    │
    ├─► [AQL fast-track] → execute tool directly (0 LLM for routing)
    │
    └─► [Specialist Agent] — medium/large model
            │  tools + LLM reasoning
            │
            ▼
        [Validator Agent] — small model
            │  confidence score + JSON formatting
            │
            ▼
        Final Response → PHP
```

### Agent Summary

| Agent | Tier | Purpose | Tools |
|-------|------|---------|-------|
| **Planner** | small | Intent detection, routing, AQL generation | None |
| **Data** | medium | Fetch cases, invoices, compliance data | `list_cases`, `get_case_details`, `get_payment_status`, `list_pending_invoices`, `get_compliance_calendar` |
| **Research** | large | Legal research, statute lookup, precedent search | `search_legal_precedent`, `get_statute_section`, `analyze_document_with_file_id` |
| **Automation** | medium | Create/update records | `create_invoice`, `update_case_status`, `record_expense`, `check_gst_compliance`, `get_itr_status` |
| **Validator** | small | Quality check, confidence score, JSON format | None |
| **CA** | medium | Tax planning, GST, ITR, audit risk | `calculate_tax_audit_risk`, `calculate_advance_tax`, `get_tds_summary`, `check_gst_compliance`, `get_itr_status` |
| **Advocate** | large | Legal strategy, court prep, legal draft | `get_case_timeline`, `schedule_hearing`, `list_hearings`, `draft_legal_notice` |

### Agent Tiers (Model Assignment)

```
small  → gemini/gemini-2.5-flash-lite   (fast, cheap)
           fallback: gemini/gemini-2.5-flash

medium → gemini/gemini-2.5-flash-lite   (balanced)
           fallback: gemini/gemini-2.5-flash

large  → gemini/gemini-2.5-flash        (powerful)
           fallback: gemini/gemini-2.5-flash-lite
```

### BaseAgent

Har agent `BaseAgent` se inherit karta hai. BaseAgent karta hai:

1. `run()` — LLM Router ko call karo, tool calls execute karo (parallel), iterate karo
2. `_execute_tool_calls()` — Multiple tools ek saath run karo (ThreadPoolExecutor)
3. TOON parsing instruction add karo system prompt mein (for tools agents)

**Iteration limit: 10** — infinite loop se bachao.

### PlannerAgent

Planner query ko parse karke routing decision deta hai:

```json
{
  "intent": "User is asking for list of active cases",
  "module": "case_management",
  "next_agent": "data",
  "complexity": "low",
  "reasoning": "Simple data fetch — use data agent",
  "aql": "FETCH list_cases status=active tenant_id=TENANT-001"
}
```

Fallback chain:
1. JSON parse (markdown fences strip karke)
2. Regex `{...}` extract
3. Keyword-based routing (no JSON needed)

### Orchestrator

`agents/orchestrator.py` — entire pipeline ka director:

```python
orchestrator.run(ChatRequest) → AgentResponse
```

Key methods:
- `_is_simple_query()` — greeting/filler detect karo
- `_is_general_query()` — off-topic detect karo (IPL, weather, etc.)
- `_compress_context()` — TOON pe history compress karo
- `_route_to_agent()` — specialist agent call karo
- `_fast_track_aql()` — AQL execute karo bina full agent ke

### Schemas (agents/schemas.py)

**ChatRequest** (incoming from PHP):
```python
query: str              # max 2000 chars
tenant_id: str          # e.g. "TENANT-001"
user_id: str            # e.g. "USER-001"
level: AgentLevel       # low | mid | high
session_id: str | None  # for conversation history
```

**AgentResponse** (outgoing to PHP):
```python
intent: str
module: ModuleName        # dashboard | case_management | billing | ...
agent_used: AgentName     # planner | data | research | ...
actions: list[str]
data_required: list[str]
execution_plan: list[str]
final_output: str         # User-facing answer
confidence_score: float   # 0.0–1.0
metadata: dict
```

---

## 7. Core Modules

### 7.1 LLM Router (`core/llm_router/`)

Central traffic controller for all LLM calls.

**router.py** main flow:
1. Budget check (Redis-based daily/monthly limit)
2. Cache check (hash of system_prompt + messages)
3. Select model from tier config
4. TOON compress messages
5. Call LLM via provider
6. On rate-limit → fast fallback (next in chain)
7. Track tokens + cost

```python
result = llm_router.route(
    agent_name="data",
    messages=[...],
    system_prompt="...",
    tools=[...],
    force_tier="medium"  # optional override
)
# result = {
#   "success": True,
#   "content": "...",
#   "model_used": "gemini/gemini-2.5-flash-lite",
#   "tokens_used": 450,
#   "cost_usd": 0.0002
# }
```

**Provider detection** (dynamic — no hardcoding):
```
gemini/*     → Google Gemini (GOOGLE_API_KEY)
anthropic/*  → Anthropic    (ANTHROPIC_API_KEY)
groq/*       → Groq          (GROQ_API_KEY)
openrouter/* → OpenRouter   (OPENROUTER_API_KEY)
gpt-*        → OpenAI       (OPENAI_API_KEY)
```

**Budget Config (defaults)**:
```python
daily_usd   = $5.00
monthly_usd = $50.00
```

### 7.2 TOON Engine (`core/toon/`)

Token Oriented Object Notation — tabular JSON ko compress karta hai LLM ko bhejne se pehle.

**Example:**
```
JSON (117 chars):
[{"id":"C001","name":"Alice","status":"active"},
 {"id":"C002","name":"Bob","status":"pending"}]

TOON (52 chars):
[2]{id,name,status}:
C001,Alice,active
C002,Bob,pending
```

**Rules:**
- Sirf flat list of dicts → TOON
- Nested objects → JSON as-is
- Single object → JSON as-is
- Empty → empty string

**Functions:**
```python
from core.toon import compress, decompress, is_tabular

is_tabular(data)   # bool — kya compress karna chahiye
compress(data)     # str — TOON format
decompress(text)   # Any — wapas JSON
```

### 7.3 AQL Parser (`core/aql/`)

Agent Query Language — deterministic command execution (0 LLM calls for simple queries).

**Syntax:**
```
FETCH   list_cases status=active limit=10
FETCH   get_case_details case_id=CASE-2024-001
CREATE  create_invoice client_id=C001 amount=50000 description="ITR Filing"
UPDATE  update_case_status case_id=CASE-2024-001 new_status=closed
SEARCH  search_legal_precedent query="Section 148" jurisdiction=supreme_court
CALCULATE calculate_tax_audit_risk client_id=C001
ANALYZE analyze_document_with_file_id file_id=abc123
```

**Valid commands:** `FETCH` | `CREATE` | `UPDATE` | `SEARCH` | `CALCULATE` | `ANALYZE`

**Usage:**
```python
from core.aql import aql_parser

result = aql_parser.parse("FETCH list_cases status=active")
if result.success:
    tool_result = aql_parser.execute(result, tenant_id="TENANT-001")
```

### 7.4 A2A Bus (`core/a2a/`)

Agent-to-Agent communication bus — singleton pattern.

```python
from core.a2a import agent_bus

# Register karo
agent_bus.register("data", handler_function)

# Message bhejo
from core.a2a.bus import A2AMessage
msg = A2AMessage(
    from_agent="research",
    to_agent="data",
    content={"query": "Get case details", "case_id": "CASE-2024-001"}
)
response = agent_bus.send(msg)

# Broadcast (sabko bhejo)
agent_bus.broadcast(msg)
```

**Registered agents:** `data`, `research`, `automation`, `ca`, `advocate`

### 7.5 Hot Memory (`core/memory/`)

Redis-based conversation history — multi-turn chat ke liye.

```python
from core.memory import hot_memory

# Save message
hot_memory.save_message(session_id, role="user", content=query)

# Get history
history = hot_memory.get_history(session_id)
# → [{"role": "user", "content": "...", "timestamp": "..."}, ...]

# Clear session
hot_memory.clear(session_id)
```

**Config:**
- Max 10 messages per session (purani delete ho jaati hain)
- TTL: 24 hours (REDIS_TTL env var)
- Redis unavailable hoga toh message save nahi hoga, error nahi aayega

### 7.6 Registry (`core/registry/`)

Agent aur tool registration system.

```python
from core.registry import tool_registry, agent_registry

# Tool registration (setup.py pe automatic)
tool_registry.register(agent_name="data", tools=CASE_TOOLS)

# Get tools for agent
tools = tool_registry.get_tools_for_agent("data")

# Agent registration (decorator)
@register_agent(name="planner", division="system", ...)
class PlannerAgent(BaseAgent):
    ...
```

---

## 8. API Reference

### Authentication

Sabhi endpoints (except `/health` and `/`) ke liye header chahiye:

```
X-API-Key: your-secret-key-here
```

`api/auth.py` mein `verify_api_key()` function yeh check karta hai.

---

### GET /health

Public endpoint — server alive check.

**Response:**
```json
{
  "status": "ok",
  "app_name": "LegalMind-AI"
}
```

---

### POST /chat

Main AI pipeline endpoint.

**Request:**
```json
{
  "query": "Show me all active cases",
  "tenant_id": "TENANT-001",
  "user_id": "USER-001",
  "level": "mid",
  "session_id": "sess-abc123"
}
```

**Response:**
```json
{
  "success": true,
  "intent": "User wants to see all active legal cases",
  "module": "case_management",
  "agent_used": "data",
  "actions": ["list_cases tool called"],
  "data_required": ["cases"],
  "execution_plan": ["1. Fetch active cases from database"],
  "final_output": "Here are your 5 active cases: ...",
  "confidence_score": 0.92,
  "metadata": {}
}
```

**level values:** `low` | `mid` | `high`

---

### POST /process-documents

Multiple documents upload karo — auto form fill.

**Request:** `multipart/form-data`
```
files[]  → uploaded files (Aadhar, PAN, etc.)
form_type → "client_form" (default)
```

**Response:**
```json
{
  "success": true,
  "form_name": "Add New Client",
  "filled_form": {
    "client_name": "Rajesh Kumar",
    "pan_number": "ABCDE1234F",
    "aadhar_number": "1234-5678-9012"
  },
  "confidence": {
    "client_name": 0.95,
    "pan_number": 0.99
  },
  "missing": ["email", "phone"],
  "conflicts": [],
  "documents_processed": 2,
  "overall_confidence": 0.87
}
```

---

### POST /capture-document

Ek document upload karo — classify + extract.

**Request:** `multipart/form-data`
```
file → single document file
```

---

### Dashboard Endpoints

All require auth header.

| Method | Path | Description |
|--------|------|-------------|
| GET | `/dashboard/system-info` | Agents, tools, tiers overview |
| GET | `/dashboard/data/tenants` | All tenants |
| GET | `/dashboard/data/clients` | All clients |
| GET | `/dashboard/data/cases` | All cases |
| GET | `/dashboard/data/invoices` | All invoices |
| GET | `/dashboard/data/compliance` | Compliance records |
| GET | `/dashboard/data/sample-queries` | Sample queries list |
| GET | `/dashboard/llm-config` | Current LLM config + models |
| POST | `/dashboard/llm-config/tier` | Update tier model |
| POST | `/dashboard/llm-config/api-key` | Set provider API key |
| GET | `/dashboard/monitoring/token-stats` | Token usage stats |
| GET | `/dashboard/monitoring/a2a-log` | A2A message log |
| GET | `/dashboard/monitoring/provider-health` | Provider status |
| GET | `/dashboard/monitoring/key-status` | API key status |

---

### Interactive API Docs

Server start hone ke baad:
- Swagger UI: http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc

---

## 9. Data Layer

### dummy_data.py

Test data module — MySQL setup hone se pehle use karo.

**Exported variables:**

| Variable | Count | Description |
|----------|-------|-------------|
| `TENANTS` | 3 | Law firms / organizations |
| `USERS` | 4 | Staff members within tenants |
| `CLIENTS` | 51 | Client records (5 original + 46 extended) |
| `CASES` | 30 | Legal cases (5 original + 25 extended) |
| `INVOICES` | 44 | Invoice records (4 original + 40 extended) |
| `COMPLIANCE_RECORDS` | 2 | GST/compliance records |
| `COMPLIANCE_DEADLINES` | 8 | Upcoming deadline entries |
| `COMPLIANCE_FILINGS` | 20 | Detailed compliance filings |
| `EXPENSES` | 15 | Expense records |
| `SAMPLE_QUERIES` | 22 | Example chat queries for testing |
| `AUDIT_RISK_SAMPLES` | 2 | Tax audit risk examples |

**Multi-tenant setup:**
```
TENANT-001 → Sharma & Associates (Advocate firm)
TENANT-002 → Verma Tax Consultants (CA firm)
TENANT-003 → Legal Solutions LLP
```

**Imports in codebase:**
```python
# api/dashboard.py
from dummy_data import (
    TENANTS, USERS, CLIENTS, CASES, INVOICES,
    COMPLIANCE_RECORDS, COMPLIANCE_DEADLINES,
    SAMPLE_QUERIES, AUDIT_RISK_SAMPLES,
)

# agents/data_agent.py
from dummy_data import CASES, INVOICES
```

### dummy_data.sql

SQL INSERT statements — MySQL setup hone pe import karo:

```bash
mysql -u root -p legalmind_db < dummy_data.sql
```

Tables: `clients`, `cases`, `invoices`, `compliance_records`, `expenses`

### Future Database (MySQL)

`mysql-connector-python` already installed hai. Actual DB connect karne ke liye tools ke andar connection string update karo.

---

## 10. Document Processor

### DocumentClassifier (`doc_classifier.py`)

Document type detect karta hai aur data extract karta hai.

**Supported document types:**
- `aadhar_card` — Name, DOB, address, Aadhar number
- `pan_card` — Name, DOB, PAN number, father's name
- `passport` — Name, passport number, expiry, nationality
- `driving_license` — Name, DL number, validity
- `utility_bill` — Name, address, account number
- `bank_statement` — Account holder, IFSC, account number

### FormFiller (`form_filler.py`)

Multiple documents se data merge karke form fill karta hai.

```python
from document_processor.form_filler import FormFiller

filler = FormFiller()
result = filler.process_documents(
    file_paths=["uploads/aadhar.jpg", "uploads/pan.jpg"],
    form_template="client_form"
)
```

**Conflict detection:** Agar Aadhar aur PAN mein name alag hai toh `conflicts` list mein aayega.

### Form Template (`templates/client_form.json`)

Client form ke field definitions — kaunse fields fill karne hain, kahan se data aata hai.

---

## 11. Tools Reference

### Case Tools (`tools/case_tools.py`)

| Tool | Agent | Description |
|------|-------|-------------|
| `get_case_details` | data | Specific case ki poori details |
| `list_cases` | data | Cases list (filter by status) |
| `update_case_status` | automation | Case status change karo |
| `get_case_timeline` | advocate | Case events timeline |
| `schedule_hearing` | advocate | Hearing date set karo |
| `list_hearings` | advocate | Upcoming hearings |
| `draft_legal_notice` | advocate | Legal notice draft karo |

### Billing Tools (`tools/billing_tools.py`)

| Tool | Agent | Description |
|------|-------|-------------|
| `create_invoice` | automation | Naya invoice banao |
| `get_payment_status` | data | Payment status check |
| `list_pending_invoices` | data | Unpaid invoices list |
| `record_expense` | automation | Expense record karo |

### Compliance Tools (`tools/compliance_tools.py`)

| Tool | Agent | Description |
|------|-------|-------------|
| `check_gst_compliance` | ca/automation | GST compliance status |
| `get_itr_status` | ca/automation | ITR filing status |
| `calculate_tax_audit_risk` | ca | Audit risk score (0–100) |
| `get_compliance_calendar` | data | Upcoming deadlines |
| `calculate_advance_tax` | ca | Advance tax calculation |
| `get_tds_summary` | ca | TDS deductions summary |

### Research Tools (`tools/research_tools.py`)

| Tool | Agent | Description |
|------|-------|-------------|
| `search_legal_precedent` | research | Court judgments search |
| `get_statute_section` | research | Specific section text |
| `analyze_document_with_file_id` | research | Document analysis via Files API |

### Advocate Tools (`tools/advocate_tools.py`)

Advocate agent ke specialized tools — case strategy, court preparation.

---

## 12. LLM Router

### Tier Configuration

```python
# config.py mein

"small": {
    primary: "gemini/gemini-2.5-flash-lite",
    fallbacks: ["gemini/gemini-2.5-flash"],
    max_tokens: 2048,
    temperature: 0.3,
    use_cases: ["routing", "classification", "validation", "simple_chat"]
}

"medium": {
    primary: "gemini/gemini-2.5-flash-lite",
    fallbacks: ["gemini/gemini-2.5-flash"],
    max_tokens: 4096,
    temperature: 0.5,
    use_cases: ["data_fetch", "automation", "moderate_reasoning"]
}

"large": {
    primary: "gemini/gemini-2.5-flash",
    fallbacks: ["gemini/gemini-2.5-flash-lite"],
    max_tokens: 8192,
    temperature: 0.7,
    use_cases: ["legal_research", "complex_reasoning", "document_analysis"]
}
```

### Agent → Tier Mapping

```
planner   → small
validator → small
data      → medium
automation → medium
ca        → medium
research  → large
advocate  → large
```

### Adding a New Provider

```bash
# .env mein add karo
GROQ_API_KEY=your_groq_api_key

# Models automatically available ho jaayenge
# provider_registry detect kar leta hai
```

### Switching Models via API

```bash
# Tier ka model change karo
curl -X POST http://127.0.0.1:8000/dashboard/llm-config/tier \
  -H "X-API-Key: your-secret-key-here" \
  -H "Content-Type: application/json" \
  -d '{
    "tier": "large",
    "primary": "anthropic/claude-sonnet-4-6",
    "fallbacks": ["gemini/gemini-2.5-flash"]
  }'
```

---

## 13. Frontend (Static UI)

`static/` folder mein basic dashboard hai.

**Access:** http://127.0.0.1:8000

**Files:**
- `index.html` — Main dashboard HTML
- `app.js` — JavaScript — chat interface + API calls
- `style.css` — Styling

Dashboard pe:
- Chat interface — `/chat` endpoint se connect
- System info — agents, tools, models
- Sample queries — quick test buttons
- Token stats monitoring

---

## 14. Testing

### Quick Import Test

```bash
cd /Users/qubitrondev/legalMind-ai
source .venv/bin/activate

python3 -c "import dummy_data; print('OK')"
python3 -c "from api.main import app; print('API OK')"
```

### test.py

```bash
python3 test.py
```

### Thunder Client (VS Code)

1. VS Code mein Thunder Client extension install karo
2. Collections → `...` → Import → `thunder-tests/LegalMind-AI-APIs.json`
3. Environment → **Local Dev** select karo
4. 26 ready-made requests available hain

### Manual API Test

```bash
# Health check
curl http://127.0.0.1:8000/health

# Chat (auth required)
curl -X POST http://127.0.0.1:8000/chat \
  -H "X-API-Key: your-secret-key-here" \
  -H "Content-Type: application/json" \
  -d '{"query":"show me active cases","tenant_id":"TENANT-001","user_id":"USER-001","level":"mid"}'
```

---

## 15. Deployment

### Server Start (Development)

```bash
uv run uvicorn api.main:app --reload --port 8000
```

### Server Start (Production)

```bash
uv run uvicorn api.main:app --host 0.0.0.0 --port 8000 --workers 4
```

### Production Checklist

```
[ ] .env mein API_SECRET_KEY strong value daalo
[ ] .env mein APP_ENV=production set karo
[ ] CORS allow_origins mein sirf tumhara PHP domain daalo
    # api/main.py → allow_origins=["https://your-saas-domain.com"]
[ ] Redis production server connect karo
[ ] MySQL connect karo + tools update karo
[ ] GOOGLE_API_KEY set karo (minimum)
[ ] Log level INFO ya WARNING set karo (DEBUG bahut verbose hai)
```

### CORS Configuration

```python
# api/main.py
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://your-php-domain.com"],  # Production mein change karo
    allow_methods=["POST", "GET"],
    allow_headers=["X-API-Key", "Content-Type"],
)
```

### Process Manager (PM2 / systemd)

```bash
# PM2 se
pm2 start "uv run uvicorn api.main:app --host 0.0.0.0 --port 8000" --name legalmind-ai

# systemd se (example)
# /etc/systemd/system/legalmind.service create karo
```

---

## Appendix: Query Routing Examples

| Query | Route | Agent Used | LLM Calls |
|-------|-------|------------|-----------|
| "hi" | Simple | — | 0 |
| "ipl mein kaun jita" | General redirect | — | 0 |
| "list all cases" | AQL fast-track | data | 1 (validator only) |
| "CASE-2024-001 ka status kya hai" | data agent | data | 2 |
| "vakalatnama kya hota hai" | QUICK_KNOWLEDGE | advocate | 0 |
| "GST audit risk calculate karo CLIENT-001 ke liye" | ca agent | ca | 2–3 |
| "Section 138 NI Act ke precedents dhundo" | research agent | research | 2–3 |
| "naya invoice banao 50000 ka" | automation agent | automation | 2 |

---

## Appendix: Error Handling

### Router Errors

```python
{
  "success": False,
  "error": {
    "type": "budget_exceeded",
    "message": "Daily budget of $5.00 exceeded",
    "action": "Contact admin to increase budget"
  }
}
```

Error types: `budget_exceeded` | `all_models_failed` | `invalid_request` | `rate_limited`

### Chat API Errors

```json
{
  "success": false,
  "final_output": "Request process nahi ho saka. Please try again.",
  "confidence_score": 0.0,
  "error": "Detailed error message"
}
```

---

*Last updated: April 2026 | LegalMind AI v1.0.0*
