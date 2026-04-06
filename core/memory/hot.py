# core/memory/hot.py

# Hot Memory — Redis mein conversation history
# Session based — 24 hours TTL
# Max 10 messages per session

import json
import logging
import os
from datetime import datetime
from typing import Any

import redis

logger = logging.getLogger(__name__)

# Max messages per session — zyada hogi toh purani delete
MAX_MESSAGES = 10
# 24 hours TTL
TTL_SECONDS = int(os.getenv("REDIS_TTL", 86400))


def _get_redis() -> redis.Redis:
    """Redis connection lo."""
    url = os.getenv("REDIS_URL", "redis://localhost:6379")
    return redis.from_url(url, decode_responses=True)


class HotMemory:
    """
    Redis-based conversation history manager.
    
    Stores last N messages per session.
    Enables multi-turn conversations with context.
    
    Key format: session:{session_id}:messages
    """

    def __init__(self):
        self._redis = None
        self._connect()

    def _connect(self):
        try:
            self._redis = _get_redis()
            self._redis.ping()
        except Exception as e:
            logger.warning(f"[HotMemory] Redis connect failed: {e}")
            self._redis = None

    def _get_client(self):
        if self._redis is None:
            self._connect()
        return self._redis

    def save_message(
        self,
        session_id: str,
        role: str,
        content: str
    ) -> None:
        """
        Ek message session history mein save karo.

        Args:
            session_id: Unique session identifier
            role: 'user' ya 'assistant'
            content: Message content
        """
        if not session_id:
            return

        key = f"session:{session_id}:messages"

        message = {
            "role":      role,
            "content":   content,
            "timestamp": datetime.now().isoformat()
        }

        try:
            client = self._get_client()
            if not client:
                logger.warning("[HotMemory] No Redis connection — message not saved")
                return

            existing = client.get(key)
            messages = json.loads(existing) if existing else []

            messages.append(message)

            if len(messages) > MAX_MESSAGES:
                messages = messages[-MAX_MESSAGES:]

            client.setex(
                key,
                TTL_SECONDS,
                json.dumps(messages, ensure_ascii=False)
            )

            logger.debug(
                f"[HotMemory] Saved {role} message | "
                f"session: {session_id} | "
                f"total: {len(messages)}"
            )

        except Exception as e:
            logger.warning(f"[HotMemory] Save failed: {e}")

    def get_history(self, session_id: str) -> list[dict]:
        """
        Session ki poori history lo.

        Args:
            session_id: Unique session identifier

        Returns:
            List of message dicts with role and content
            Empty list if no history
        """
        if not session_id:
            return []

        key = f"session:{session_id}:messages"

        try:
            client = self._get_client()
            if not client:
                return []

            existing = client.get(key)
            if not existing:
                return []

            messages = json.loads(existing)

            # Sirf role aur content return karo — timestamp nahi
            # LLM ko sirf yeh chahiye
            return [
                {"role": m["role"], "content": m["content"]}
                for m in messages
            ]

        except Exception as e:
            logger.warning(f"[HotMemory] Get failed: {e}")
            return []

    def get_messages_for_llm(
        self,
        session_id: str,
        max_messages: int | None = None
    ) -> list[dict]:
        """
        LLM ke liye formatted messages lo.
        
        History + context — seedha LLM call mein use karo.
        max_messages se token usage control karo.

        Args:
            session_id: Session identifier
            max_messages: Limit messages (None = all)

        Returns:
            List of {role, content} dicts
        """
        history = self.get_history(session_id)
        if max_messages and len(history) > max_messages:
            history = history[-max_messages:]
        return history

    def clear_session(self, session_id: str) -> None:
        """
        Session history delete karo.

        Args:
            session_id: Session to clear
        """
        if not session_id:
            return

        key = f"session:{session_id}:messages"
        try:
            client = self._get_client()
            if not client:
                return
            client.delete(key)
            logger.info(f"[HotMemory] Cleared session: {session_id}")
        except Exception as e:
            logger.warning(f"[HotMemory] Clear failed: {e}")

    def get_session_stats(self, session_id: str) -> dict[str, Any]:
        """
        Session stats — dashboard ke liye.

        Returns:
            Dict with message count and TTL
        """
        if not session_id:
            return {"messages": 0, "ttl": 0}

        key = f"session:{session_id}:messages"
        try:
            client = self._get_client()
            if not client:
                return {"messages": 0, "ttl": 0}
            existing = client.get(key)
            messages = json.loads(existing) if existing else []
            ttl = client.ttl(key)
            return {
                "session_id": session_id,
                "messages":   len(messages),
                "ttl_seconds": ttl,
            }
        except Exception as e:
            logger.warning(f"[HotMemory] Stats failed: {e}")
            return {"messages": 0, "ttl": 0}


# ── Singleton ───────────────────────────────────────────
hot_memory = HotMemory()