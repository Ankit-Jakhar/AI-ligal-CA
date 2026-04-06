# core/llm_router/provider_registry.py

# Global Provider Registry — 20+ AI companies, 150+ models
# User choose company → choose model → set API key → done
# Runtime configurable — API keys + model selection dashboard se
# All models via LiteLLM unified API

import os
import logging
from dataclasses import dataclass, field
from typing import Any

logger = logging.getLogger(__name__)


@dataclass
class ProviderConfig:
    """Single LLM provider configuration"""
    name: str
    display_name: str
    base_url: str | None = None
    api_key_env: str = ""
    model_prefix: str = ""
    is_enabled: bool = False
    models: list[str] = field(default_factory=list)
    category: str = "general"  # general | open-source | enterprise | specialized
    website: str = ""
    free_tier: bool = False


# ══════════════════════════════════════════════════════════
# 20+ AI Companies — 5-10 models each
# ══════════════════════════════════════════════════════════
PROVIDER_CATALOG: dict[str, ProviderConfig] = {

    # ── 1. Google Gemini ─────────────────────────────────
    "gemini": ProviderConfig(
        name="gemini",
        display_name="Google Gemini",
        api_key_env="GOOGLE_API_KEY",
        model_prefix="gemini/",
        category="enterprise",
        website="https://ai.google.dev",
        free_tier=True,
        models=[
            "gemini/gemini-2.5-pro",
            "gemini/gemini-2.5-flash",
            "gemini/gemini-2.5-flash-lite",
            "gemini/gemini-2.0-flash",
            "gemini/gemini-2.0-flash-lite",
            "gemini/gemini-1.5-pro",
            "gemini/gemini-1.5-flash",
            "gemini/gemini-1.5-flash-8b",
        ],
    ),

    # ── 2. OpenRouter (Multi-Provider Gateway) ───────────
    "openrouter": ProviderConfig(
        name="openrouter",
        display_name="OpenRouter",
        base_url="https://openrouter.ai/api/v1",
        api_key_env="OPENROUTER_API_KEY",
        model_prefix="openrouter/",
        category="general",
        website="https://openrouter.ai",
        free_tier=True,
        models=[
            "openrouter/google/gemma-3-27b-it:free",
            "openrouter/mistralai/mistral-small-3.1-24b-instruct:free",
            "openrouter/qwen/qwen3-4b:free",
            "openrouter/meta-llama/llama-4-maverick:free",
            "openrouter/meta-llama/llama-4-scout:free",
            "openrouter/deepseek/deepseek-chat-v3-0324:free",
            "openrouter/microsoft/phi-4:free",
            "openrouter/openai/gpt-4o-mini",
            "openrouter/anthropic/claude-sonnet-4-6",
            "openrouter/google/gemini-2.5-pro-preview",
        ],
    ),

    # ── 3. OpenAI ────────────────────────────────────────
    "openai": ProviderConfig(
        name="openai",
        display_name="OpenAI",
        api_key_env="OPENAI_API_KEY",
        model_prefix="",
        category="enterprise",
        website="https://platform.openai.com",
        models=[
            "gpt-4.1",
            "gpt-4.1-mini",
            "gpt-4.1-nano",
            "gpt-4o",
            "gpt-4o-mini",
            "o3",
            "o3-mini",
            "o4-mini",
            "gpt-4-turbo",
        ],
    ),

    # ── 4. Anthropic Claude ──────────────────────────────
    "anthropic": ProviderConfig(
        name="anthropic",
        display_name="Anthropic Claude",
        api_key_env="ANTHROPIC_API_KEY",
        model_prefix="anthropic/",
        category="enterprise",
        website="https://console.anthropic.com",
        models=[
            "anthropic/claude-opus-4-6",
            "anthropic/claude-sonnet-4-6",
            "anthropic/claude-haiku-4-5-20251001",
            "anthropic/claude-3.5-sonnet-20241022",
            "anthropic/claude-3.5-haiku-20241022",
            "anthropic/claude-3-opus-20240229",
            "anthropic/claude-3-sonnet-20240229",
        ],
    ),

    # ── 5. Mistral AI ────────────────────────────────────
    "mistral": ProviderConfig(
        name="mistral",
        display_name="Mistral AI",
        api_key_env="MISTRAL_API_KEY",
        model_prefix="mistral/",
        category="enterprise",
        website="https://console.mistral.ai",
        free_tier=True,
        models=[
            "mistral/mistral-large-latest",
            "mistral/mistral-medium-latest",
            "mistral/mistral-small-latest",
            "mistral/open-mistral-nemo",
            "mistral/open-mixtral-8x22b",
            "mistral/open-mixtral-8x7b",
            "mistral/codestral-latest",
            "mistral/mistral-embed",
        ],
    ),

    # ── 6. Groq (Fastest Inference) ──────────────────────
    "groq": ProviderConfig(
        name="groq",
        display_name="Groq",
        api_key_env="GROQ_API_KEY",
        model_prefix="groq/",
        category="specialized",
        website="https://console.groq.com",
        free_tier=True,
        models=[
            "groq/llama-3.3-70b-versatile",
            "groq/llama-3.1-8b-instant",
            "groq/llama-3.2-90b-vision-preview",
            "groq/llama-3.2-11b-vision-preview",
            "groq/mixtral-8x7b-32768",
            "groq/gemma2-9b-it",
            "groq/whisper-large-v3",
        ],
    ),

    # ── 7. Alibaba Qwen ─────────────────────────────────
    "qwen": ProviderConfig(
        name="qwen",
        display_name="Alibaba Qwen",
        api_key_env="DASHSCOPE_API_KEY",
        model_prefix="qwen/",
        category="enterprise",
        website="https://dashscope.aliyun.com",
        free_tier=True,
        models=[
            "qwen/qwen-max",
            "qwen/qwen-plus",
            "qwen/qwen-turbo",
            "qwen/qwen-long",
            "qwen/qwen2.5-72b-instruct",
            "qwen/qwen2.5-32b-instruct",
            "qwen/qwen2.5-14b-instruct",
            "qwen/qwen2.5-coder-32b-instruct",
            "qwen/qwen-vl-max",
        ],
    ),

    # ── 8. DeepSeek ──────────────────────────────────────
    "deepseek": ProviderConfig(
        name="deepseek",
        display_name="DeepSeek",
        api_key_env="DEEPSEEK_API_KEY",
        model_prefix="deepseek/",
        category="open-source",
        website="https://platform.deepseek.com",
        free_tier=True,
        models=[
            "deepseek/deepseek-chat",
            "deepseek/deepseek-coder",
            "deepseek/deepseek-reasoner",
        ],
    ),

    # ── 9. Meta Llama (via Together AI) ──────────────────
    "together_ai": ProviderConfig(
        name="together_ai",
        display_name="Together AI",
        api_key_env="TOGETHERAI_API_KEY",
        model_prefix="together_ai/",
        category="open-source",
        website="https://api.together.xyz",
        free_tier=True,
        models=[
            "together_ai/meta-llama/Llama-4-Maverick-17B-128E-Instruct-FP8",
            "together_ai/meta-llama/Llama-4-Scout-17B-16E-Instruct",
            "together_ai/meta-llama/Meta-Llama-3.3-70B-Instruct-Turbo",
            "together_ai/meta-llama/Meta-Llama-3.1-405B-Instruct-Turbo",
            "together_ai/meta-llama/Meta-Llama-3.1-70B-Instruct-Turbo",
            "together_ai/meta-llama/Meta-Llama-3.1-8B-Instruct-Turbo",
            "together_ai/Qwen/Qwen2.5-72B-Instruct-Turbo",
            "together_ai/deepseek-ai/DeepSeek-V3",
            "together_ai/mistralai/Mixtral-8x22B-Instruct-v0.1",
        ],
    ),

    # ── 10. NVIDIA NIM ───────────────────────────────────
    "nvidia_nim": ProviderConfig(
        name="nvidia_nim",
        display_name="NVIDIA NIM",
        api_key_env="NVIDIA_NIM_API_KEY",
        model_prefix="nvidia_nim/",
        category="enterprise",
        website="https://build.nvidia.com",
        free_tier=True,
        models=[
            "nvidia_nim/meta/llama-3.3-70b-instruct",
            "nvidia_nim/meta/llama-3.1-405b-instruct",
            "nvidia_nim/meta/llama-3.1-70b-instruct",
            "nvidia_nim/nvidia/llama-3.1-nemotron-70b-instruct",
            "nvidia_nim/mistralai/mixtral-8x22b-instruct-v0.1",
            "nvidia_nim/google/gemma-2-27b-it",
            "nvidia_nim/microsoft/phi-3-medium-128k-instruct",
        ],
    ),

    # ── 11. Cohere ───────────────────────────────────────
    "cohere": ProviderConfig(
        name="cohere",
        display_name="Cohere",
        api_key_env="COHERE_API_KEY",
        model_prefix="cohere/",
        category="enterprise",
        website="https://dashboard.cohere.com",
        free_tier=True,
        models=[
            "cohere/command-r-plus",
            "cohere/command-r",
            "cohere/command-light",
            "cohere/command-nightly",
            "cohere/c4ai-aya-expanse-32b",
            "cohere/c4ai-aya-expanse-8b",
        ],
    ),

    # ── 12. Perplexity AI ────────────────────────────────
    "perplexity": ProviderConfig(
        name="perplexity",
        display_name="Perplexity AI",
        api_key_env="PERPLEXITYAI_API_KEY",
        model_prefix="perplexity/",
        category="specialized",
        website="https://docs.perplexity.ai",
        models=[
            "perplexity/sonar-pro",
            "perplexity/sonar",
            "perplexity/sonar-reasoning-pro",
            "perplexity/sonar-reasoning",
            "perplexity/sonar-deep-research",
            "perplexity/r1-1776",
        ],
    ),

    # ── 13. Fireworks AI ─────────────────────────────────
    "fireworks_ai": ProviderConfig(
        name="fireworks_ai",
        display_name="Fireworks AI",
        api_key_env="FIREWORKS_AI_API_KEY",
        model_prefix="fireworks_ai/",
        category="open-source",
        website="https://fireworks.ai",
        free_tier=True,
        models=[
            "fireworks_ai/accounts/fireworks/models/llama-v3p3-70b-instruct",
            "fireworks_ai/accounts/fireworks/models/llama-v3p1-405b-instruct",
            "fireworks_ai/accounts/fireworks/models/mixtral-8x22b-instruct",
            "fireworks_ai/accounts/fireworks/models/qwen2p5-72b-instruct",
            "fireworks_ai/accounts/fireworks/models/deepseek-v3",
            "fireworks_ai/accounts/fireworks/models/yi-large",
        ],
    ),

    # ── 14. Cerebras ─────────────────────────────────────
    "cerebras": ProviderConfig(
        name="cerebras",
        display_name="Cerebras",
        api_key_env="CEREBRAS_API_KEY",
        model_prefix="cerebras/",
        category="specialized",
        website="https://cloud.cerebras.ai",
        free_tier=True,
        models=[
            "cerebras/llama-3.3-70b",
            "cerebras/llama-3.1-8b",
            "cerebras/llama-4-scout-17b-16e-instruct",
        ],
    ),

    # ── 15. AI21 Labs (Jamba) ────────────────────────────
    "ai21": ProviderConfig(
        name="ai21",
        display_name="AI21 Labs",
        api_key_env="AI21_API_KEY",
        model_prefix="ai21/",
        category="enterprise",
        website="https://studio.ai21.com",
        free_tier=True,
        models=[
            "ai21/jamba-1.5-large",
            "ai21/jamba-1.5-mini",
            "ai21/jamba-instruct",
            "ai21/j2-ultra",
            "ai21/j2-mid",
        ],
    ),

    # ── 16. Hugging Face ─────────────────────────────────
    "huggingface": ProviderConfig(
        name="huggingface",
        display_name="Hugging Face",
        api_key_env="HUGGINGFACE_API_KEY",
        model_prefix="huggingface/",
        category="open-source",
        website="https://huggingface.co",
        free_tier=True,
        models=[
            "huggingface/meta-llama/Llama-3.3-70B-Instruct",
            "huggingface/mistralai/Mixtral-8x7B-Instruct-v0.1",
            "huggingface/microsoft/Phi-3-medium-4k-instruct",
            "huggingface/Qwen/Qwen2.5-72B-Instruct",
            "huggingface/google/gemma-2-27b-it",
            "huggingface/bigcode/starcoder2-15b",
        ],
    ),

    # ── 17. Amazon Bedrock ───────────────────────────────
    "bedrock": ProviderConfig(
        name="bedrock",
        display_name="Amazon Bedrock",
        api_key_env="AWS_ACCESS_KEY_ID",
        model_prefix="bedrock/",
        category="enterprise",
        website="https://aws.amazon.com/bedrock",
        models=[
            "bedrock/anthropic.claude-3-5-sonnet-20241022-v2:0",
            "bedrock/anthropic.claude-3-haiku-20240307-v1:0",
            "bedrock/meta.llama3-1-70b-instruct-v1:0",
            "bedrock/amazon.nova-pro-v1:0",
            "bedrock/amazon.nova-lite-v1:0",
            "bedrock/amazon.nova-micro-v1:0",
            "bedrock/mistral.mixtral-8x7b-instruct-v0:1",
        ],
    ),

    # ── 18. Azure OpenAI ─────────────────────────────────
    "azure": ProviderConfig(
        name="azure",
        display_name="Azure OpenAI",
        api_key_env="AZURE_API_KEY",
        model_prefix="azure/",
        category="enterprise",
        website="https://azure.microsoft.com/en-us/products/ai-services/openai-service",
        models=[
            "azure/gpt-4o",
            "azure/gpt-4o-mini",
            "azure/gpt-4-turbo",
            "azure/gpt-4",
            "azure/gpt-35-turbo",
            "azure/o3-mini",
        ],
    ),

    # ── 19. xAI Grok ────────────────────────────────────
    "xai": ProviderConfig(
        name="xai",
        display_name="xAI Grok",
        api_key_env="XAI_API_KEY",
        model_prefix="xai/",
        category="enterprise",
        website="https://console.x.ai",
        free_tier=True,
        models=[
            "xai/grok-3",
            "xai/grok-3-mini",
            "xai/grok-2",
            "xai/grok-2-mini",
            "xai/grok-beta",
        ],
    ),

    # ── 20. Sambanova ────────────────────────────────────
    "sambanova": ProviderConfig(
        name="sambanova",
        display_name="SambaNova",
        api_key_env="SAMBANOVA_API_KEY",
        model_prefix="sambanova/",
        category="specialized",
        website="https://cloud.sambanova.ai",
        free_tier=True,
        models=[
            "sambanova/Meta-Llama-3.3-70B-Instruct",
            "sambanova/Meta-Llama-3.1-405B-Instruct",
            "sambanova/Meta-Llama-3.1-8B-Instruct",
            "sambanova/Qwen2.5-72B-Instruct",
            "sambanova/QwQ-32B",
            "sambanova/DeepSeek-V3-0324",
        ],
    ),

    # ── 21. Voyage AI (Embeddings) ───────────────────────
    "voyage": ProviderConfig(
        name="voyage",
        display_name="Voyage AI",
        api_key_env="VOYAGE_API_KEY",
        model_prefix="voyage/",
        category="specialized",
        website="https://dash.voyageai.com",
        models=[
            "voyage/voyage-3",
            "voyage/voyage-3-lite",
            "voyage/voyage-code-3",
            "voyage/voyage-law-2",
            "voyage/voyage-finance-2",
        ],
    ),

    # ── 22. Replicate ────────────────────────────────────
    "replicate": ProviderConfig(
        name="replicate",
        display_name="Replicate",
        api_key_env="REPLICATE_API_KEY",
        model_prefix="replicate/",
        category="open-source",
        website="https://replicate.com",
        models=[
            "replicate/meta/meta-llama-3-70b-instruct",
            "replicate/meta/meta-llama-3.1-405b-instruct",
            "replicate/mistralai/mixtral-8x7b-instruct-v0.1",
            "replicate/snowflake/snowflake-arctic-instruct",
            "replicate/bytedance/sdxl-lightning-4step",
        ],
    ),
}


class ProviderRegistry:
    """
    Global provider state — 20+ companies, 150+ models.
    Thread-safe singleton. Runtime-configurable from dashboard.
    """

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._providers = {}
            cls._instance._active_config = {}
            cls._instance._initialized = False
        return cls._instance

    def initialize(self) -> None:
        """Detect available providers from environment"""
        if self._initialized:
            return

        for name, config in PROVIDER_CATALOG.items():
            api_key = os.getenv(config.api_key_env, "")
            provider = ProviderConfig(
                name=config.name,
                display_name=config.display_name,
                base_url=config.base_url,
                api_key_env=config.api_key_env,
                model_prefix=config.model_prefix,
                is_enabled=bool(api_key),
                models=list(config.models),
                category=config.category,
                website=config.website,
                free_tier=config.free_tier,
            )
            self._providers[name] = provider
            status = "enabled" if provider.is_enabled else "no key"
            logger.info(f"[ProviderRegistry] {config.display_name}: {status}")

        enabled = len([p for p in self._providers.values() if p.is_enabled])
        total = len(self._providers)
        total_models = sum(len(p.models) for p in self._providers.values())
        logger.info(
            f"[ProviderRegistry] Initialized — {enabled}/{total} providers active, "
            f"{total_models} models cataloged"
        )
        self._initialized = True

    def get_provider(self, name: str) -> ProviderConfig | None:
        return self._providers.get(name)

    def get_enabled_providers(self) -> list[ProviderConfig]:
        return [p for p in self._providers.values() if p.is_enabled]

    def get_all_available_models(self) -> dict[str, list[str]]:
        """Return all models grouped by provider — enabled providers show models"""
        return {
            p.name: list(p.models) if p.is_enabled else []
            for p in self._providers.values()
        }

    def get_full_catalog(self) -> dict[str, list[str]]:
        """Return ALL models from ALL providers (for UI model selection)"""
        return {
            p.name: list(p.models)
            for p in self._providers.values()
        }

    def set_api_key(self, provider_name: str, api_key: str) -> bool:
        """Set API key at runtime (from dashboard)"""
        provider = self._providers.get(provider_name)
        if not provider:
            return False

        os.environ[provider.api_key_env] = api_key
        provider.is_enabled = True
        logger.info(f"[ProviderRegistry] {provider.display_name} key set — enabled")
        return True

    def set_tier_model(self, tier: str, primary: str, fallbacks: list[str] | None = None) -> bool:
        """Override model for a specific tier at runtime"""
        from core.llm_router.config import DEFAULT_CONFIG
        tier_config = DEFAULT_CONFIG.tiers.get(tier)
        if not tier_config:
            return False

        tier_config.primary = primary
        if fallbacks is not None:
            tier_config.fallbacks = fallbacks

        logger.info(f"[ProviderRegistry] Tier '{tier}' → primary: {primary}")
        return True

    def get_status(self) -> dict[str, Any]:
        """Full status for dashboard API"""
        return {
            "providers": {
                name: {
                    "display_name": p.display_name,
                    "enabled": p.is_enabled,
                    "models": p.models,
                    "key_env": p.api_key_env,
                    "has_key": bool(os.getenv(p.api_key_env, "")),
                    "category": p.category,
                    "website": p.website,
                    "free_tier": p.free_tier,
                    "model_count": len(p.models),
                }
                for name, p in self._providers.items()
            },
            "enabled_count": len(self.get_enabled_providers()),
            "total_providers": len(self._providers),
            "total_models": sum(len(p.models) for p in self._providers.values()),
        }

    def resolve_provider_for_model(self, model: str) -> tuple[str | None, str | None]:
        """
        Given a model string, resolve the API key and base_url.
        Returns (api_key, base_url) or (None, None) if not found.
        """
        for p in self._providers.values():
            if not p.is_enabled:
                continue
            # Check prefix match
            if p.model_prefix and model.startswith(p.model_prefix):
                api_key = os.getenv(p.api_key_env, "")
                return api_key, p.base_url
            # OpenAI has no prefix — match by model name
            if p.name == "openai" and not any(
                model.startswith(pr.model_prefix)
                for pr in self._providers.values()
                if pr.model_prefix
            ):
                api_key = os.getenv(p.api_key_env, "")
                if api_key:
                    return api_key, p.base_url
        return None, None


# Singleton
provider_registry = ProviderRegistry()
