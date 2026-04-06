# core/llm_router/providers.py

# Provider routing — kaunsa model kahan se aayega
# Uses ProviderRegistry for dynamic provider management
# Supports: Gemini, OpenRouter, Anthropic, OpenAI, Groq

import os
import logging
import litellm
from typing import Any

from core.llm_router.provider_registry import provider_registry

logger = logging.getLogger(__name__)
litellm.set_verbose = False
logging.getLogger("LiteLLM").setLevel(logging.WARNING)
logging.getLogger("litellm").setLevel(logging.WARNING)

# ── Provider Constants ──────────────────────────────────
OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"


def setup_providers() -> None:
    """
    Configure all LLM providers from environment.
    Called once at server startup.
    """
    # Initialize provider registry — detects keys from env
    provider_registry.initialize()

    # Silence LiteLLM noise
    litellm.set_verbose = False
    logging.getLogger("LiteLLM").setLevel(logging.WARNING)
    logging.getLogger("litellm").setLevel(logging.WARNING)
    logging.getLogger("httpx").setLevel(logging.WARNING)

    enabled = provider_registry.get_enabled_providers()
    logger.info(
        f"[Providers] Setup complete — "
        f"{len(enabled)} provider(s) active: "
        f"{[p.display_name for p in enabled]}"
    )


def call_llm(
    model: str,
    messages: list[dict],
    max_tokens: int = 4096,
    temperature: float = 0.5,
    tools: list[dict] | None = None,
    extra_headers: dict | None = None,
    stream: bool = False,
) -> Any:
    """
    Make a single LLM API call using LiteLLM.

    Routing logic (by model prefix):
    - gemini/*     → Direct Google API (GOOGLE_API_KEY)
    - anthropic/*  → Direct Anthropic API (ANTHROPIC_API_KEY)
    - openrouter/* → OpenRouter (OPENROUTER_API_KEY)
    - groq/*       → Groq (GROQ_API_KEY)
    - gpt-*/o3-*   → OpenAI direct (OPENAI_API_KEY)
    - fallback     → OpenRouter
    """

    api_key, base_url = _resolve_model(model)

    if not api_key:
        raise ValueError(f"API key not set for model: {model}")

    params: dict[str, Any] = {
        "model":       model,
        "messages":    messages,
        "max_tokens":  max_tokens,
        "temperature": temperature,
        "api_key":     api_key,
    }

    if base_url:
        params["base_url"] = base_url
    if tools:
        params["tools"] = tools
    if extra_headers:
        params["extra_headers"] = extra_headers
    if stream:
        params["stream"] = True

    logger.debug(f"[Providers] Calling: {model} | stream={stream}")

    response = litellm.completion(**params)

    logger.debug(
        f"[Providers] Done | model: {model} | "
        f"tokens: {response.usage.total_tokens if response.usage else 'N/A'}"
    )

    return response


def _resolve_model(model: str) -> tuple[str | None, str | None]:
    """
    Resolve API key and base_url for a model string.
    Uses ProviderRegistry for dynamic resolution — works with any provider
    that has an API key set (via env or dashboard).
    """
    # Try registry first (dynamic — respects runtime-set keys)
    api_key, base_url = provider_registry.resolve_provider_for_model(model)
    if api_key:
        return api_key, base_url

    # Fallback: try OpenRouter for any unrecognized model
    or_key = os.getenv("OPENROUTER_API_KEY")
    if or_key:
        return or_key, OPENROUTER_BASE_URL

    return None, None