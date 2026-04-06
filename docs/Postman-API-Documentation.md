# LegalMind AI — API Reference

**Version:** 1.0.0  
**Base URL:** `http://127.0.0.1:8000`  
**Content-Type:** `application/json`  
**Authentication:** `X-API-Key` header (all endpoints except `/health`)

---

## Authentication

```
X-API-Key: <your-api-key>
```

| Scenario | Response |
|----------|----------|
| Missing header | `401` — `"API key missing — X-API-Key header required"` |
| Invalid key | `401` — `"Invalid API key"` |

---

## Endpoints

### `GET /health`

No authentication required.

**Response `200`:**
```json
{ "status": "ok", "app_name": "LegalMind-AI", "version": "1.0.0" }
```

---

### `POST /chat`

Main AI pipeline endpoint.

**Request:**
```json
{
  "query": "Show me all active cases",
  "tenant_id": "TENANT-001",
  "user_id": "USER-001",
  "level": "mid",
  "session_id": null
}
```

| Parameter | Type | Required | Default | Description |
|-----------|------|----------|---------|-------------|
| `query` | `string` | Yes | — | 1–2000 characters |
| `tenant_id` | `string` | Yes | — | Tenant identifier |
| `user_id` | `string` | Yes | — | User identifier |
| `level` | `string` | No | `"mid"` | `low` \| `mid` \| `high` |
| `session_id` | `string \| null` | No | `null` | For multi-turn conversations |

**Response `200`:**
```json
{
  "success": true,
  "intent": "User wants to see all active legal cases",
  "module": "case_management",
  "agent_used": "data",
  "actions": ["list_cases called with status=active"],
  "data_required": ["cases"],
  "execution_plan": ["1. Parse intent", "2. Route to data agent", "3. Execute tool", "4. Format response"],
  "final_output": "Here are your active cases:\n\n1. CASE-2024-001 — Sharma vs State...",
  "confidence_score": 0.92,
  "metadata": {},
  "error": null
}
```

| Field | Type | Description |
|-------|------|-------------|
| `success` | `boolean` | Pipeline completion status |
| `intent` | `string` | Interpreted user intent |
| `module` | `string` | SaaS module (`case_management`, `billing`, `compliance`, `legal_research`, `dashboard`, `client_management`, `document_management`, `task_workflow`, `court_calendar`, `team_management`) |
| `agent_used` | `string` | Agent that handled the request (`planner`, `data`, `research`, `automation`, `ca`, `advocate`, `validator`) |
| `actions` | `string[]` | Actions performed |
| `data_required` | `string[]` | Data entities accessed |
| `execution_plan` | `string[]` | Step-by-step trace |
| `final_output` | `string` | User-facing answer (Markdown) |
| `confidence_score` | `float` | 0.0–1.0 |
| `metadata` | `object` | Telemetry data |
| `error` | `string \| null` | Error description when `success: false` |

---

### `POST /process-documents`

Classifies documents, extracts data, fills form template.

**Request:** `multipart/form-data`

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `files` | `File[]` | Yes | One or more document files |
| `form_template` | `string` | No | Default: `"client_form"` |

**Response `200`:**
```json
{
  "success": true,
  "form_name": "Add New Client",
  "form_id": "client_form",
  "filled_form": { "client_name": "Rajesh Kumar", "pan_number": "ABCDE1234F" },
  "confidence": { "client_name": 0.95, "pan_number": 0.99 },
  "conflicts": [],
  "missing": [{ "field": "email", "source": "not_found_in_documents" }],
  "documents_processed": 2,
  "overall_confidence": 0.87,
  "summary": {},
  "doc_id": "DOC-20260406123045-a1b2c3"
}
```

| Field | Type | Description |
|-------|------|-------------|
| `filled_form` | `object` | Extracted field→value map |
| `confidence` | `object` | Per-field confidence (0.0–1.0) |
| `conflicts` | `array` | Cross-document data mismatches |
| `missing` | `array` | Required fields not found |
| `documents_processed` | `integer` | Documents processed |
| `overall_confidence` | `float` | Weighted average confidence |
| `doc_id` | `string` | Unique document set ID |

---

### `POST /capture-document`

Classify and extract data from a single document.

**Request:** `multipart/form-data`

| Field | Type | Required |
|-------|------|----------|
| `file` | `File` | Yes |

---

### `GET /dashboard/system-info`

Returns system overview: agents, tools, LLM tiers, modules, configuration.

---

### `GET /dashboard/data/{resource}`

| Resource | Description |
|----------|-------------|
| `tenants` | 3 tenant records |
| `users` | 4 user records |
| `clients` | 51 client records |
| `cases` | 30 case records |
| `invoices` | 44 invoice records |
| `compliance` | Compliance records + deadlines |
| `audit-risk` | Tax audit risk samples |
| `sample-queries` | 22 sample queries |

---

### `GET /dashboard/llm-config`

Returns current LLM provider status, tier assignments, models, and budget.

**Response `200`:**
```json
{
  "providers": {
    "gemini": { "enabled": true, "has_key": true, "model_count": 8 }
  },
  "tiers": {
    "small":  { "primary": "gemini/gemini-2.5-flash-lite", "fallbacks": ["gemini/gemini-2.5-flash"] },
    "medium": { "primary": "gemini/gemini-2.5-flash-lite", "fallbacks": ["gemini/gemini-2.5-flash"] },
    "large":  { "primary": "gemini/gemini-2.5-flash",      "fallbacks": ["gemini/gemini-2.5-flash-lite"] }
  },
  "agent_tier_map": {
    "planner": "small", "validator": "small",
    "data": "medium", "automation": "medium", "ca": "medium",
    "research": "large", "advocate": "large"
  },
  "budget": { "daily_usd": 5.0, "monthly_usd": 50.0 }
}
```

---

### `POST /dashboard/llm-config/tier`

Update model for a tier.

**Request:**
```json
{ "tier": "large", "primary": "gemini/gemini-2.5-flash", "fallbacks": ["gemini/gemini-2.5-flash-lite"] }
```

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `tier` | `string` | Yes | `"small"` \| `"medium"` \| `"large"` |
| `primary` | `string` | Yes | Model identifier |
| `fallbacks` | `string[]` | No | Fallback models |

**Response `200`:**
```json
{ "success": true, "tier": "large", "primary": "gemini/gemini-2.5-flash", "fallbacks": ["gemini/gemini-2.5-flash-lite"] }
```

---

### `POST /dashboard/llm-config/api-key`

Set or update a provider's API key.

**Request:**
```json
{ "provider": "gemini", "api_key": "AIzaSy..." }
```

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `provider` | `string` | Yes | `gemini` \| `anthropic` \| `openrouter` \| `groq` \| `deepseek` \| `mistral` |
| `api_key` | `string` | Yes | Minimum 10 characters |

**Response `200`:**
```json
{ "success": true, "provider": "gemini", "message": "gemini API key updated successfully" }
```

---

### `GET /dashboard/llm-config/key-status/{env_var}`

Check if an API key is configured. Returns masked value.

**Path Parameter:** `GOOGLE_API_KEY` | `ANTHROPIC_API_KEY` | `OPENAI_API_KEY` | `OPENROUTER_API_KEY` | `GROQ_API_KEY` | `DEEPSEEK_API_KEY` | `MISTRAL_API_KEY`

**Response `200`:**
```json
{ "env_var": "GOOGLE_API_KEY", "is_set": true, "masked": "AIza...xYZw" }
```

---

### `GET /dashboard/token-stats`

Returns token consumption, per-agent usage, cost breakdown, and budget utilization.

---

### `GET /dashboard/a2a-log`

Returns Agent-to-Agent communication log with per-agent send/receive/error counts.

---

### `GET /dashboard/provider-health`

Returns health status of all LLM providers.

**Response `200`:**
```json
{
  "providers": {
    "gemini":    { "display_name": "Google Gemini", "has_key": true,  "enabled": true,  "status": "ready",  "model_count": 8 },
    "anthropic": { "display_name": "Anthropic",     "has_key": false, "enabled": false, "status": "no_key", "model_count": 0 }
  },
  "total": 7,
  "active": 1
}
```

---

## Error Codes

| Code | Description |
|------|-------------|
| `200` | Success |
| `400` | Bad Request — invalid parameter |
| `401` | Unauthorized — missing or invalid API key |
| `422` | Validation Error — missing required fields, empty query |
| `500` | Internal Server Error |

**Note:** Always check `response.success` — the pipeline may return errors within a `200` response.

---

## Postman Collection

| File | Description |
|------|-------------|
| `postman/LegalMind-AI.postman_collection.json` | 7 folders, 40 requests |
| `postman/LegalMind-LocalDev.postman_environment.json` | Local dev variables |
| `postman/LegalMind-Production.postman_environment.json` | Production template |

### Environment Variables

| Variable | Local Dev Value |
|----------|----------------|
| `base_url` | `http://127.0.0.1:8000` |
| `api_key` | `your-secret-key-here` |
| `tenant_id` | `TENANT-001` |
| `user_id` | `USER-001` |
| `session_id` | `postman-session-001` |

---

*LegalMind AI v1.0.0 — Last updated: April 2026*
