# core/llm_router/__init__.py

from core.llm_router.router import LLMRouter, llm_router
from core.llm_router.config import (
    DEFAULT_CONFIG,
    get_tier_for_agent,
    get_model_for_agent,
    get_fallbacks_for_agent,
)
from core.llm_router.providers import setup_providers, call_llm
from core.llm_router.provider_registry import provider_registry, ProviderRegistry

__all__ = [
    "LLMRouter",
    "llm_router",
    "DEFAULT_CONFIG",
    "get_tier_for_agent",
    "get_model_for_agent",
    "get_fallbacks_for_agent",
    "setup_providers",
    "call_llm",
    "provider_registry",
    "ProviderRegistry",
]