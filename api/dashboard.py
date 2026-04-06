# api/dashboard.py
# Dashboard API — frontend ke liye system info aur testing endpoints
# Yeh endpoints sirf monitoring aur testing ke liye hain

import logging
import time
from fastapi import APIRouter, Depends
from core.registry import tool_registry, agent_registry
from core.llm_router.config import DEFAULT_CONFIG, AGENT_TIER_MAP
from config.settings import settings
from dummy_data import (
    TENANTS, USERS, CLIENTS, CASES, INVOICES,
    COMPLIANCE_RECORDS, COMPLIANCE_DEADLINES,
    SAMPLE_QUERIES, AUDIT_RISK_SAMPLES,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


# ── System Info ─────────────────────────────────────────
@router.get("/system-info")
async def get_system_info():
    """Complete system overview — agents, tools, config sab ek jagah"""
    tool_summary = tool_registry.summary()
    tools_by_agent = {}
    for agent_name in tool_summary.get("agent_names", []):
        tools_by_agent[agent_name] = [
            {
                "name": t.get("name", "unknown"),
                "description": t.get("description", ""),
                "type": t.get("type", "function"),
                "required_params": t.get("input_schema", {}).get("required", []),
                "params": list(t.get("input_schema", {}).get("properties", {}).keys()) if t.get("input_schema") else [],
            }
            for t in tool_registry.get_tools_for_agent(agent_name)
        ]

    agents_info = {
        "planner": {
            "name": "Planner Agent", "tier": "small",
            "description": "Analyzes query intent, identifies module, routes to specialist agent",
            "model": DEFAULT_CONFIG.tiers["small"].primary,
            "icon": "brain", "color": "#8B5CF6",
        },
        "data": {
            "name": "Data Agent", "tier": "medium",
            "description": "Fetches data from MySQL — cases, invoices, payments, compliance info",
            "model": DEFAULT_CONFIG.tiers["medium"].primary,
            "icon": "database", "color": "#3B82F6",
        },
        "research": {
            "name": "Research Agent", "tier": "large",
            "description": "Legal research — precedent search, statute lookup, document analysis via Files API",
            "model": DEFAULT_CONFIG.tiers["large"].primary,
            "icon": "search", "color": "#10B981",
        },
        "automation": {
            "name": "Automation Agent", "tier": "medium",
            "description": "Executes actions — create invoices, record expenses, check compliance, GST/ITR",
            "model": DEFAULT_CONFIG.tiers["medium"].primary,
            "icon": "zap", "color": "#F59E0B",
        },
        "validator": {
            "name": "Validator Agent", "tier": "small",
            "description": "Final checkpoint — validates response, assigns confidence score, formats JSON",
            "model": DEFAULT_CONFIG.tiers["small"].primary,
            "icon": "shield-check", "color": "#EF4444",
        },
        "ca": {
            "name": "CA Agent", "tier": "medium",
            "description": "Chartered Accountant specialist — tax planning, GST compliance, ITR filing, audit risk",
            "model": DEFAULT_CONFIG.tiers["medium"].primary,
            "icon": "calculator", "color": "#06B6D4",
        },
        "advocate": {
            "name": "Advocate Agent", "tier": "large",
            "description": "Legal strategy specialist — case analysis, court preparation, legal drafting, precedent research",
            "model": DEFAULT_CONFIG.tiers["large"].primary,
            "icon": "gavel", "color": "#D946EF",
        },
    }

    tiers_info = {}
    for tier_name, tier_config in DEFAULT_CONFIG.tiers.items():
        tiers_info[tier_name] = {
            "primary": tier_config.primary,
            "fallbacks": tier_config.fallbacks,
            "max_tokens": tier_config.max_tokens,
            "temperature": tier_config.temperature,
            "use_cases": tier_config.use_cases,
        }

    modules = [
        {"id": "dashboard", "name": "Dashboard", "icon": "layout-dashboard"},
        {"id": "case_management", "name": "Case Management", "icon": "briefcase"},
        {"id": "client_management", "name": "Client Management", "icon": "users"},
        {"id": "document_management", "name": "Document Management", "icon": "file-text"},
        {"id": "billing", "name": "Billing & Invoicing", "icon": "indian-rupee"},
        {"id": "compliance", "name": "Compliance", "icon": "shield"},
        {"id": "legal_research", "name": "Legal Research", "icon": "book-open"},
        {"id": "task_workflow", "name": "Task & Workflow", "icon": "list-checks"},
        {"id": "court_calendar", "name": "Court Calendar", "icon": "calendar"},
        {"id": "team_management", "name": "Team Management", "icon": "user-cog"},
    ]

    document_types = [
        {"type": "aadhar_card", "label": "Aadhar Card", "icon": "id-card",
         "extracts": ["name", "aadhar_number", "dob", "gender", "address", "phone_number"]},
        {"type": "pan_card", "label": "PAN Card", "icon": "credit-card",
         "extracts": ["name", "pan_number", "dob", "father_name"]},
        {"type": "passport", "label": "Passport", "icon": "plane",
         "extracts": ["name", "passport_number", "dob", "nationality", "expiry_date", "address"]},
        {"type": "gst_certificate", "label": "GST Certificate", "icon": "file-badge",
         "extracts": ["business_name", "gstin", "registration_date", "address", "business_type"]},
        {"type": "itr_acknowledgment", "label": "ITR Acknowledgment", "icon": "file-check",
         "extracts": ["name", "pan_number", "assessment_year", "acknowledgment_number", "filing_date"]},
        {"type": "court_order", "label": "Court Order", "icon": "gavel",
         "extracts": ["case_number", "court_name", "date", "petitioner", "respondent", "order_summary"]},
        {"type": "vakalatnama", "label": "Vakalatnama", "icon": "stamp",
         "extracts": ["client_name", "advocate_name", "case_number", "court_name", "date"]},
        {"type": "legal_notice", "label": "Legal Notice", "icon": "mail-warning",
         "extracts": ["sender_name", "recipient_name", "date", "subject", "demands"]},
    ]

    return {
        "app_name": settings.app_name,
        "version": "1.0.0",
        "environment": settings.app_env,
        "agents": agents_info,
        "tools": tools_by_agent,
        "tool_summary": tool_summary,
        "tiers": tiers_info,
        "agent_tier_map": AGENT_TIER_MAP,
        "modules": modules,
        "document_types": document_types,
        "config": {
            "max_tokens": settings.max_tokens,
            "max_tool_iterations": settings.max_tool_iterations,
            "prompt_caching": settings.enable_prompt_caching,
            "web_search": settings.enable_web_search,
            "budget": {
                "daily_usd": DEFAULT_CONFIG.budget.daily_usd,
                "monthly_usd": DEFAULT_CONFIG.budget.monthly_usd,
            },
        },
        "pipeline": ["planner", "specialist (data/research/automation/ca/advocate)", "validator"],
    }


# ── Dummy Data Endpoints ───────────────────────────────
@router.get("/data/tenants")
async def get_tenants():
    return {"tenants": TENANTS}

@router.get("/data/users")
async def get_users():
    return {"users": USERS}

@router.get("/data/clients")
async def get_clients():
    return {"clients": CLIENTS}

@router.get("/data/cases")
async def get_cases():
    return {"cases": CASES}

@router.get("/data/invoices")
async def get_invoices():
    return {"invoices": INVOICES}

@router.get("/data/compliance")
async def get_compliance():
    return {"records": COMPLIANCE_RECORDS, "deadlines": COMPLIANCE_DEADLINES}

@router.get("/data/audit-risk")
async def get_audit_risk():
    return {"samples": AUDIT_RISK_SAMPLES}

@router.get("/data/sample-queries")
async def get_sample_queries():
    return {"queries": SAMPLE_QUERIES}
