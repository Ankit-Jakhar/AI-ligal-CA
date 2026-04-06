# core/a2a/bus.py

# Agent-to-Agent (A2A) Communication Bus
# Agents can send messages to each other through this bus
# Use cases:
# - Research agent asks Data agent for case details
# - CA agent asks Advocate agent for case strategy
# - Orchestrator can broadcast to all agents

import logging
import time
import uuid
from dataclasses import dataclass, field
from typing import Any, Callable

logger = logging.getLogger(__name__)


@dataclass
class A2AMessage:
    """Single agent-to-agent message"""
    id: str = ""
    from_agent: str = ""
    to_agent: str = ""
    msg_type: str = "request"  # request | response | broadcast
    content: dict[str, Any] = field(default_factory=dict)
    timestamp: str = ""
    reply_to: str | None = None  # Message ID this replies to

    def __post_init__(self):
        if not self.id:
            self.id = str(uuid.uuid4())[:8]
        if not self.timestamp:
            self.timestamp = time.strftime("%Y-%m-%d %H:%M:%S")


class AgentBus:
    """
    Central message bus for inter-agent communication.

    Agents register handlers → other agents send messages →
    bus routes to correct handler → response returned.
    """

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            inst = super().__new__(cls)
            inst._handlers = {}        # dict[str, Callable]
            inst._message_log = []     # list[dict]
            inst._stats = {
                "total_messages": 0,
                "total_broadcasts": 0,
                "by_agent": {},        # agent → {sent, received, errors}
            }
            cls._instance = inst
        return cls._instance

    def register(self, agent_name: str, handler: Callable) -> None:
        """Register an agent's message handler"""
        self._handlers[agent_name] = handler
        if agent_name not in self._stats["by_agent"]:
            self._stats["by_agent"][agent_name] = {"sent": 0, "received": 0, "errors": 0}
        logger.info(f"[A2A] Registered: {agent_name}")

    def send(self, message: A2AMessage) -> A2AMessage | None:
        """
        Send a message from one agent to another.
        Returns the response message, or None if target not found.
        """
        self._log_message(message)

        handler = self._handlers.get(message.to_agent)
        if not handler:
            logger.warning(f"[A2A] No handler for: {message.to_agent}")
            return None

        logger.info(
            f"[A2A] {message.from_agent} → {message.to_agent} | "
            f"type: {message.msg_type}"
        )

        # Update stats
        self._stats["total_messages"] += 1
        self._update_agent_stat(message.from_agent, "sent")
        self._update_agent_stat(message.to_agent, "received")

        try:
            result = handler(message)

            response = A2AMessage(
                from_agent=message.to_agent,
                to_agent=message.from_agent,
                msg_type="response",
                content=result if isinstance(result, dict) else {"response": str(result)},
                reply_to=message.id,
            )
            self._log_message(response)
            return response

        except Exception as e:
            logger.error(f"[A2A] Handler error: {e}")
            self._update_agent_stat(message.to_agent, "errors")
            return A2AMessage(
                from_agent=message.to_agent,
                to_agent=message.from_agent,
                msg_type="response",
                content={"error": str(e)},
                reply_to=message.id,
            )

    def broadcast(self, from_agent: str, content: dict) -> list[A2AMessage]:
        """Broadcast message to all registered agents"""
        self._stats["total_broadcasts"] += 1
        responses = []
        for agent_name in self._handlers:
            if agent_name == from_agent:
                continue
            msg = A2AMessage(
                from_agent=from_agent,
                to_agent=agent_name,
                msg_type="broadcast",
                content=content,
            )
            resp = self.send(msg)
            if resp:
                responses.append(resp)
        return responses

    def get_registered_agents(self) -> list[str]:
        return list(self._handlers.keys())

    def get_message_log(self, limit: int = 50) -> list[dict]:
        return self._message_log[-limit:]

    def get_stats(self) -> dict:
        return {
            "total_messages": self._stats["total_messages"],
            "total_broadcasts": self._stats["total_broadcasts"],
            "registered_agents": list(self._handlers.keys()),
            "by_agent": self._stats["by_agent"],
        }

    def _update_agent_stat(self, agent: str, key: str) -> None:
        if agent not in self._stats["by_agent"]:
            self._stats["by_agent"][agent] = {"sent": 0, "received": 0, "errors": 0}
        self._stats["by_agent"][agent][key] += 1

    def _log_message(self, msg: A2AMessage) -> None:
        self._message_log.append({
            "id": msg.id,
            "from_agent": msg.from_agent,
            "to_agent": msg.to_agent,
            "msg_type": msg.msg_type,
            "content": str(msg.content)[:200],
            "timestamp": msg.timestamp,
            "reply_to": msg.reply_to,
        })
        # Keep last 200
        if len(self._message_log) > 200:
            self._message_log = self._message_log[-200:]


# Singleton
agent_bus = AgentBus()
