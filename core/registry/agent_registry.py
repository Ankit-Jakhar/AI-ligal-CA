# core/registry/agent_registry.py

# Poore system ka agent address book
# Har agent yahan register hota hai
# Naya agent = sirf @register_agent decorator

import logging
from typing import Type, Any

logger = logging.getLogger(__name__)


class AgentRegistry:
    """
    Central registry for all agents in the system.
    
    Implements Singleton pattern — only one instance exists
    across the entire application lifetime.
    
    Responsibilities:
    - Store agent metadata (class, division, capabilities)
    - Provide lookup by name, division, or capability
    - Enable dynamic agent discovery without hardcoding
    """

    _instance = None

    def __new__(cls):
        # Singleton — sirf ek instance poore system mein
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._agents = {} # name → metadata dict
        return cls._instance

    def register(
        self,
        name: str,
        agent_class: Type,
        division: str,
        description: str,
        capabilities: list[str] = []
    ) -> None:
        """
        Register an agent in the registry.

        Args:
            name: Unique agent identifier e.g. 'planner', 'data'
            agent_class: The Python class to instantiate
            division: Logical group e.g. 'system', 'legal', 'compliance'
            description: What this agent does
            capabilities: List of skills e.g. ['case_retrieval', 'gst_check']

        Raises:
            ValueError: If name is empty or agent_class is None
        """
        if not name:
            raise ValueError("Agent name cannot be empty")
        if agent_class is None:
            raise ValueError("Agent class cannot be None")

        # Already registered hai toh warning
        if name in self._agents:
            logger.warning(
                f"[AgentRegistry] '{name}' already registered — overwriting"
            )

        self._agents[name] = {
            "class":        agent_class,
            "division":     division,
            "description":  description,
            "capabilities": capabilities,
            "name":         name,
        }

        logger.info(
            f"[AgentRegistry] Registered: '{name}' "
            f"| division: '{division}' "
            f"| capabilities: {capabilities}"
        )

    def get(self, name: str) -> dict[str, Any] | None:
        """
        Retrieve agent metadata by name.

        Args:
            name: Agent identifier

        Returns:
            Agent metadata dict or None if not found
        """
        agent = self._agents.get(name)
        if not agent:
            logger.warning(f"[AgentRegistry] Agent not found: '{name}'")
        return agent

    def get_class(self, name: str) -> Type | None:
        """
        Retrieve agent class directly for instantiation.

        Args:
            name: Agent identifier

        Returns:
            Agent class or None if not found

        Example:
            cls = registry.get_class('planner')
            agent = cls()
        """
        agent = self.get(name)
        return agent["class"] if agent else None

    def get_by_division(self, division: str) -> list[dict[str, Any]]:
        """
        Retrieve all agents belonging to a division.

        Args:
            division: Division name e.g. 'compliance', 'legal'

        Returns:
            List of agent metadata dicts
        """
        return [
            agent for agent in self._agents.values()
            if agent["division"] == division
        ]

    def get_by_capability(self, capability: str) -> list[dict[str, Any]]:
        """
        Find all agents that have a specific capability.

        Args:
            capability: Skill name e.g. 'precedent_search'

        Returns:
            List of agent metadata dicts that have this capability
        """
        return [
            agent for agent in self._agents.values()
            if capability in agent["capabilities"]
        ]

    def get_all(self) -> dict[str, dict[str, Any]]:
        """
        Return a copy of all registered agents.

        Returns:
            Dict of all agent metadata keyed by agent name
        """
        return self._agents.copy()

    def is_registered(self, name: str) -> bool:
        """
        Check if an agent is registered.

        Args:
            name: Agent identifier

        Returns:
            True if registered, False otherwise
        """
        return name in self._agents

    def list_names(self) -> list[str]:
        """
        Return all registered agent names.

        Returns:
            List of agent name strings
        """
        return list(self._agents.keys())

    def summary(self) -> dict[str, Any]:
        """
        Return a high-level summary of the registry state.
        Useful for dashboard and health checks.

        Returns:
            Dict with total count, divisions, and agent names
        """
        divisions: dict[str, list[str]] = {}
        for agent in self._agents.values():
            div = agent["division"]
            if div not in divisions:
                divisions[div] = []
            divisions[div].append(agent["name"])

        return {
            "total_agents": len(self._agents),
            "divisions":    divisions,
            "agent_names":  self.list_names(),
        }


# ── Singleton instance ──────────────────────────────────
# Yahi ek instance poore project mein use hoga
agent_registry = AgentRegistry()



# ── Public API for agent names (for import convenience) ─
def get_registered_agents() -> list[str]:
    """
    Return a list of all registered agent names.
    """
    return agent_registry.list_names()

# ── Decorator ───────────────────────────────────────────

def register_agent(
    name: str,
    division: str,
    description: str,
    capabilities: list[str] = []
):
    """
    Decorator to register an agent class in the global registry.

    Args:
        name: Unique agent identifier
        division: Logical group this agent belongs to
        description: Human-readable description of agent's role
        capabilities: List of skill identifiers this agent supports

    Returns:
        The original class unchanged — only side effect is registration

    Example:
        @register_agent(
            name="tds",
            division="compliance",
            description="Handles TDS compliance checks",
            capabilities=["tds_check", "form_26as"]
        )
        class TDSAgent(BaseAgent):
            ...
    """
    def decorator(agent_class: Type) -> Type:
        agent_registry.register(
            name=name,
            agent_class=agent_class,
            division=division,
            description=description,
            capabilities=capabilities,
        )
        # Class bilkul same return hoti hai
        # Sirf registry mein add hua — koi change nahi
        return agent_class

    return decorator