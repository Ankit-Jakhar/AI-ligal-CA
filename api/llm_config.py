# api/llm_config.py

# LLM Configuration API — dashboard se model/provider manage karo
# GET  /dashboard/llm-config     → current config + available models
# POST /dashboard/llm-config     → update tier models or API keys

import logging
import os
from typing import Any
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from core.llm_router.provider_registry import provider_registry
from core.llm_router.config import DEFAULT_CONFIG, AGENT_TIER_MAP
from core.llm_router.router import token_tracker
from core.a2a import agent_bus

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/dashboard", tags=["LLM Config"])


class UpdateTierRequest(BaseModel):
    tier: str = Field(..., description="small | medium | large")
    primary: str = Field(..., description="Model ID e.g. gemini/gemini-2.5-flash")
    fallbacks: list[str] = Field(default=[], description="Fallback model IDs")


class SetApiKeyRequest(BaseModel):
    provider: str = Field(..., description="Provider name e.g. gemini, openrouter")
    api_key: str = Field(..., min_length=10, description="API key value")


@router.get("/llm-config")
async def get_llm_config() -> dict[str, Any]:
    """Full LLM config — providers, tiers, models, agent mapping"""

    # Provider status
    provider_status = provider_registry.get_status()

    # Current tier config
    tiers = {}
    for tier_name, tier_config in DEFAULT_CONFIG.tiers.items():
        tiers[tier_name] = {
            "primary": tier_config.primary,
            "fallbacks": tier_config.fallbacks,
            "max_tokens": tier_config.max_tokens,
            "temperature": tier_config.temperature,
            "use_cases": tier_config.use_cases,
        }

    # Models: enabled providers show their models, disabled show empty
    available_models = provider_registry.get_all_available_models()
    # Full catalog: ALL models from ALL providers (for dropdown selection)
    full_catalog = provider_registry.get_full_catalog()

    # Agent-to-tier mapping
    agent_tiers = dict(AGENT_TIER_MAP)

    return {
        "providers": provider_status["providers"],
        "enabled_providers": provider_status["enabled_count"],
        "total_providers": provider_status["total_providers"],
        "total_models": provider_status["total_models"],
        "tiers": tiers,
        "agent_tier_map": agent_tiers,
        "available_models": available_models,
        "full_catalog": full_catalog,
        "budget": {
            "daily_usd": DEFAULT_CONFIG.budget.daily_usd,
            "monthly_usd": DEFAULT_CONFIG.budget.monthly_usd,
        },
    }


@router.post("/llm-config/tier")
async def update_tier(req: UpdateTierRequest) -> dict[str, Any]:
    """Update model for a specific tier"""
    if req.tier not in DEFAULT_CONFIG.tiers:
        raise HTTPException(400, f"Invalid tier: {req.tier}. Use: small, medium, large")

    success = provider_registry.set_tier_model(req.tier, req.primary, req.fallbacks)
    if not success:
        raise HTTPException(500, "Failed to update tier config")

    logger.info(f"[LLM Config] Tier '{req.tier}' updated → {req.primary}")

    return {
        "success": True,
        "tier": req.tier,
        "primary": req.primary,
        "fallbacks": req.fallbacks,
    }


@router.post("/llm-config/api-key")
async def set_api_key(req: SetApiKeyRequest) -> dict[str, Any]:
    """Set API key for a provider at runtime"""
    success = provider_registry.set_api_key(req.provider, req.api_key)
    if not success:
        raise HTTPException(400, f"Unknown provider: {req.provider}")

    logger.info(f"[LLM Config] API key set for {req.provider}")

    return {
        "success": True,
        "provider": req.provider,
        "message": f"{req.provider} API key updated successfully",
    }


@router.get("/token-stats")
async def get_token_stats() -> dict[str, Any]:
    """Token usage stats for dashboard"""
    return token_tracker.get_stats()


@router.get("/a2a-log")
async def get_a2a_log() -> dict[str, Any]:
    """Agent-to-Agent communication log with stats"""
    stats = agent_bus.get_stats()
    return {
        "registered_agents": agent_bus.get_registered_agents(),
        "messages": agent_bus.get_message_log(limit=100),
        "total_messages": stats["total_messages"],
        "total_broadcasts": stats["total_broadcasts"],
        "by_agent": stats["by_agent"],
    }


@router.get("/provider-health")
async def provider_health() -> dict[str, Any]:
    """Check which providers are reachable"""
    status = provider_registry.get_status()
    results = {}
    for name, info in status["providers"].items():
        results[name] = {
            "display_name": info["display_name"],
            "has_key": info["has_key"],
            "enabled": info["enabled"],
            "category": info.get("category", "general"),
            "model_count": info.get("model_count", 0),
            "status": "ready" if info["enabled"] else "no_key",
        }
    return {
        "providers": results,
        "total": status["total_providers"],
        "active": status["enabled_count"],
    }


# Allowed env vars for key status check — prevents arbitrary env var enumeration
_ALLOWED_KEY_VARS = {
    "GOOGLE_API_KEY", "ANTHROPIC_API_KEY", "OPENAI_API_KEY",
    "OPENROUTER_API_KEY", "GROQ_API_KEY", "DEEPSEEK_API_KEY", "MISTRAL_API_KEY"
}


@router.get("/llm-config/key-status/{env_var}")
async def get_key_status(env_var: str) -> dict[str, Any]:
    """Check if an API key is set — returns status without exposing key"""
    if env_var not in _ALLOWED_KEY_VARS:
        raise HTTPException(status_code=400, detail="Invalid key name")

    value = os.getenv(env_var, "")
    return {
        "env_var": env_var,
        "is_set": bool(value),
        "masked": f"{value[:4]}...{value[-4:]}" if len(value) > 8 else ("****" if value else ""),
    }
