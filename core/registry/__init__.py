# core/registry/__init__.py

# Registry module — ek jagah se sab access karo
from core.registry.agent_registry import (
    AgentRegistry,
    agent_registry,
    register_agent,
)
from core.registry.tool_registry import (
    ToolRegistry,
    tool_registry,
    register_tool,
)
from core.registry.setup import setup_registry

__all__ = [
    "AgentRegistry",
    "agent_registry",
    "register_agent",
    "ToolRegistry",
    "tool_registry",
    "register_tool",
    "setup_registry",
]