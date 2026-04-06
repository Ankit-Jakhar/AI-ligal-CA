# core/registry/tool_registry.py

# Har agent ke tools ka central register
# Kaunse tools kaunse agent ke paas hain yahan decide hota hai
# Naya tool = sirf @register_tool decorator

import logging
from typing import Any, Callable

logger = logging.getLogger(__name__)


class ToolRegistry:
    """
    Central registry for all agent tools in the system.

    Implements Singleton pattern — one instance across entire app.

    Responsibilities:
    - Store tool definitions per agent
    - Provide tool lookup by agent name
    - Prevent duplicate tool registration
    - Enable dynamic tool discovery
    """

    _instance = None

    def __new__(cls):
        # Singleton — sirf ek instance
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._tools = {}  # agent_name → list of tool dicts
        return cls._instance

    def register(
        self,
        tool_definition: dict[str, Any],
        agents: list[str]
    ) -> None:
        """
        Register a tool definition for one or more agents.

        Args:
            tool_definition: Claude-compatible tool schema with
                             name, description, input_schema
            agents: List of agent names that can use this tool
                    e.g. ['data', 'automation']

        Raises:
            ValueError: If tool_definition missing required fields
        """
        # Validation — required fields check
        tool_name = tool_definition.get("name")
        if not tool_name:
            raise ValueError(
                "Tool definition must have a 'name' field"
            )

        # Special tool check — web_search jaisi tools mein
        # "type" field hoti hai aur description nahi hoti
        is_special_tool = "type" in tool_definition

        if not is_special_tool:
            if not tool_definition.get("description"):
                raise ValueError(
                    f"Tool '{tool_name}' must have a 'description' field"
                )

        # Har agent ke liye tool add karo
        for agent_name in agents:

            # Agent ki list nahi hai toh banao
            if agent_name not in self._tools:
                self._tools[agent_name] = []

            # Duplicate check
            existing = [
                t.get("name")
                for t in self._tools[agent_name]
            ]
            if tool_name in existing:
                logger.warning(
                    f"[ToolRegistry] '{tool_name}' already registered "
                    f"for '{agent_name}' — skipping"
                )
                continue

            self._tools[agent_name].append(tool_definition)
            logger.info(
                f"[ToolRegistry] '{tool_name}' → agent '{agent_name}'"
            )

    def register_many(
        self,
        tool_definitions: list[dict[str, Any]],
        agents: list[str]
    ) -> None:
        """
        Register multiple tools at once for given agents.

        Args:
            tool_definitions: List of Claude-compatible tool schemas
            agents: List of agent names that can use these tools

        Example:
            registry.register_many(
                tool_definitions=CASE_TOOLS,
                agents=["data"]
            )
        """
        for tool in tool_definitions:
            self.register(
                tool_definition=tool,
                agents=agents
            )

    def get_tools_for_agent(self, agent_name: str) -> list[dict]:
        """
        Retrieve all tools available to a specific agent.

        Args:
            agent_name: Agent identifier e.g. 'data', 'research'

        Returns:
            List of tool definition dicts — empty list if none found
        """
        tools = self._tools.get(agent_name, [])
        logger.debug(
            f"[ToolRegistry] '{agent_name}' → {len(tools)} tools"
        )
        return tools

    def get_all(self) -> dict[str, list[dict]]:
        """
        Return all registered tools grouped by agent.

        Returns:
            Dict keyed by agent name with list of tool dicts
        """
        return self._tools.copy()

    def list_tool_names(self, agent_name: str) -> list[str]:
        """
        Return tool names for a given agent.

        Args:
            agent_name: Agent identifier

        Returns:
            List of tool name strings
        """
        return [
            t.get("name", "unknown")
            for t in self.get_tools_for_agent(agent_name)
        ]

    def is_registered(
        self,
        tool_name: str,
        agent_name: str
    ) -> bool:
        """
        Check if a tool is registered for a specific agent.

        Args:
            tool_name: Tool identifier
            agent_name: Agent identifier

        Returns:
            True if registered, False otherwise
        """
        return tool_name in self.list_tool_names(agent_name)

    def summary(self) -> dict[str, Any]:
        """
        Return a high-level summary of tool registry state.
        Useful for dashboard and health checks.

        Returns:
            Dict with total tools per agent and overall count
        """
        per_agent = {
            agent: len(tools)
            for agent, tools in self._tools.items()
        }
        total = sum(per_agent.values())

        return {
            "total_tools":  total,
            "per_agent":    per_agent,
            "agent_names":  list(self._tools.keys()),
        }


# ── Singleton instance ──────────────────────────────────
# Yahi ek instance poore project mein use hoga
tool_registry = ToolRegistry()


# ── Decorator ───────────────────────────────────────────

def register_tool(agents: list[str]):
    """
    Decorator to register a tool function in the global registry.

    The decorated function must return a Claude-compatible
    tool definition dict with name, description, input_schema.

    Args:
        agents: List of agent names that can use this tool

    Returns:
        Original function unchanged — only side effect is registration

    Example:
        @register_tool(agents=["data", "automation"])
        def get_case_details_tool():
            return {
                "name": "get_case_details",
                "description": "Retrieves case details by ID",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "case_id": {
                            "type": "string",
                            "description": "Unique case identifier"
                        }
                    },
                    "required": ["case_id"]
                }
            }
    """
    def decorator(tool_func: Callable) -> Callable:
        # Function call karke tool definition lo
        tool_definition = tool_func()

        # Registry mein register karo
        tool_registry.register(
            tool_definition=tool_definition,
            agents=agents
        )

        # Function same return karo — koi change nahi
        return tool_func

    return decorator