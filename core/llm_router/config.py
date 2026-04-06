# core/llm_router/config.py

# LLM Router configuration
# Kaunsa model kaunse kaam ke liye
# Fallback chain — agar primary model fail ho
# Budget limits — overspend se bachao

from dataclasses import dataclass, field


@dataclass
class ModelTierConfig:
    """
    Configuration for a single LLM tier.
    
    Each tier defines which model to use for a specific
    complexity level, along with fallback chain and limits.
    """
    primary: str              # Primary model to use
    fallbacks: list[str]      # Fallback chain if primary fails
    max_tokens: int           # Maximum output tokens
    temperature: float        # 0.0 = focused, 1.0 = creative
    use_cases: list[str]      # What tasks this tier handles


@dataclass
class BudgetConfig:
    """
    Budget limits to prevent overspending.
    
    System will reject requests if limits are exceeded.
    """
    daily_usd: float      # Daily spend limit in USD
    monthly_usd: float    # Monthly spend limit in USD


@dataclass
class RouterConfig:
    """
    Complete LLM Router configuration.
    
    Contains all tiers, providers, and routing rules.
    """
    tiers: dict[str, ModelTierConfig]
    budget: BudgetConfig

    # Routing settings
    auto_escalate: bool   # small fail → medium → large
    max_retries: int      # Kitni baar retry karein
    toon_enabled: bool    # TOON compression use karein
    prompt_cache: bool    # Anthropic prompt caching


# ── Default Configuration ───────────────────────────────
# Yahi config poore system mein use hogi

DEFAULT_CONFIG = RouterConfig(
    tiers={
        # All tiers now use Google Gemini models only
        "small": ModelTierConfig(
            primary="gemini/gemini-2.5-flash-lite",
            fallbacks=[
                "gemini/gemini-2.5-flash"
            ],
            max_tokens=2048,
            temperature=0.3,
            use_cases=[
                "routing",
                "classification",
                "validation",
                "simple_chat",
                "summarization"
            ]
        ),
        "medium": ModelTierConfig(
            primary="gemini/gemini-2.5-flash-lite",
            fallbacks=[
                "gemini/gemini-2.5-flash"
            ],
            max_tokens=4096,
            temperature=0.5,
            use_cases=[
                "data_fetch",
                "billing",
                "client_queries",
                "form_filling",
                "compliance_check"
            ]
        ),
        "large": ModelTierConfig(
            primary="gemini/gemini-2.5-flash",
            fallbacks=[
                "gemini/gemini-2.5-flash-lite"
            ],
            max_tokens=8192,
            temperature=0.5,
            use_cases=[
                "legal_research",
                "document_analysis",
                "audit_risk",
                "complex_analysis",
                "precedent_search"
            ]
        ),
    },

    budget=BudgetConfig(
        daily_usd=5.0,
        monthly_usd=50.0
    ),

    # Routing rules
    auto_escalate=True,     # Small fail → Medium → Large
    max_retries=3,          # 3 baar try karo
    toon_enabled=True,      # TOON compression on
    prompt_cache=True,      # Prompt caching on
)


# ── Agent to Tier Mapping ───────────────────────────────
# Har agent kaunsa tier use karega

AGENT_TIER_MAP: dict[str, str] = {
    "planner":    "small",    # Simple routing
    "validator":  "small",    # Simple validation
    "data":       "medium",   # Normal data fetch
    "automation": "medium",   # Normal actions
    "research":   "large",    # Complex research
    "ca":         "medium",   # CA — tax/compliance
    "advocate":   "large",    # Advocate — legal analysis
}


def get_tier_for_agent(agent_name: str) -> str:
    """
    Get the appropriate tier for a given agent.
    
    Args:
        agent_name: Agent identifier e.g. 'planner'
        
    Returns:
        Tier name: 'small', 'medium', or 'large'
        Defaults to 'medium' if agent not found
    """
    return AGENT_TIER_MAP.get(agent_name, "medium")


def get_model_for_agent(agent_name: str) -> str:
    """
    Get the primary model for a given agent.
    
    Args:
        agent_name: Agent identifier
        
    Returns:
        Model string e.g. 'anthropic/claude-sonnet-4-6'
    """
    tier_name = get_tier_for_agent(agent_name)
    tier = DEFAULT_CONFIG.tiers[tier_name]
    return tier.primary


def get_fallbacks_for_agent(agent_name: str) -> list[str]:
    """
    Get the fallback model chain for a given agent.
    
    Args:
        agent_name: Agent identifier
        
    Returns:
        List of fallback model strings in priority order
    """
    tier_name = get_tier_for_agent(agent_name)
    tier = DEFAULT_CONFIG.tiers[tier_name]
    return tier.fallbacks