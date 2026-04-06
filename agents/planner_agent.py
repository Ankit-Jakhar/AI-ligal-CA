# agents/planner_agent.py

# Planner Agent — pipeline ka pehla agent
# Kaam: query padhna, intent detect karna, next agent decide karna
# Tier: small — Haiku use karega (fast + cheap)
# Tools: koi nahi — sirf sochta hai


import json
import logging
from pathlib import Path
from core.registry.agent_registry import register_agent
from agents.base_agent import BaseAgent
from agents.schemas import AgentLevel, ModuleName

logger = logging.getLogger(__name__)

@register_agent(
    name="planner",
    division="system",
    description="Pipeline ka pehla agent (intent detection, routing)",
    capabilities=["intent_detection", "routing"]
)
class PlannerAgent(BaseAgent):
    """
    First agent in the pipeline — routes queries to specialists.
    
    Responsibilities:
    - Understand user intent
    - Identify relevant module
    - Decide which specialist agent should handle the request
    - Generate AQL command for simple queries (fast-track)
    - Return structured routing decision as JSON
    
    Uses small tier (Haiku) — simple classification task.
    No tools needed — pure LLM reasoning.
    """

    def __init__(self):
        system_prompt = self._load_prompt()

        super().__init__(
            name="planner",
            system_prompt=system_prompt,
            tools=[]  # Planner ke paas koi tool nahi
        )

    def _load_prompt(self) -> str:
        """
        Load system prompt from file.
        
        Returns:
            System prompt string
        """
        prompt_path = Path("prompts/planner_system.txt")

        if not prompt_path.exists():
            logger.warning(
                "[Planner] planner_system.txt not found — using fallback"
            )
            return (
                "You are a planner agent for a legal SaaS platform. "
                "Analyze the user query and return a JSON routing decision. "
                "Always return valid JSON only."
            )

        return prompt_path.read_text(encoding="utf-8")

    def plan(
        self,
        query: str,
        level: AgentLevel,
        tenant_id: str,
        history: list[dict] | None = None
    ) -> dict:
        """
        Context-aware planning with conversation history.
        
        Args:
            query: User's original query
            level: Complexity level (low/mid/high)
            tenant_id: Law firm identifier
            history: Previous conversation messages for context
            
        Returns:
            Dict with intent, module, next_agent, complexity, reasoning, aql(optional)
        """
        logger.info(f"[Planner] Planning: '{query[:50]}...'")

        # Build history context for follow-up detection
        history_context = ""
        if history:
            recent = history[-2:]  # Only last 2 messages — saves ~150 tokens
            history_context = "\n\nRecent conversation:\n"
            for msg in recent:
                role = "User" if msg["role"] == "user" else "Assistant"
                history_context += f"{role}: {msg['content'][:80]}\n"

        messages = [
            {
                "role": "user",
                "content": (
                    f"Query: \"{query}\"\n"
                    f"Tenant ID: {tenant_id}\n"
                    f"Level: {level.value}"
                    f"{history_context}"
                )
            }
        ]

        # Small tier use karo — Planner simple task hai
        raw_response = self.run(
            messages=messages,
            force_tier="small"
        )

        return self._parse_response(raw_response, query)

    def _parse_response(
        self,
        raw: str,
        original_query: str
    ) -> dict:
        """
        Parse LLM JSON response into routing decision.
        Tries direct parse → regex extract → keyword fallback.
        """
        import re

        # Try 1: strip markdown fences then parse
        try:
            cleaned = re.sub(r'```json|```', '', raw).strip()
            result = json.loads(cleaned)
            return self._validate_result(result, original_query)
        except json.JSONDecodeError:
            pass

        # Try 2: extract first {...} block from text
        match = re.search(r'\{.*\}', raw, re.DOTALL)
        if match:
            try:
                result = json.loads(match.group())
                return self._validate_result(result, original_query)
            except json.JSONDecodeError:
                pass

        logger.warning(f"[Planner] All JSON parse attempts failed — using keyword fallback")
        return self._keyword_fallback_routing(original_query)

    def _validate_result(self, result: dict, original_query: str) -> dict:
        """Validate and normalise a parsed planner dict."""
        # Module validate
        try:
            result["module"] = ModuleName(result.get("module", "dashboard")).value
        except ValueError:
            logger.warning(f"[Planner] Invalid module: {result.get('module')} — using dashboard")
            result["module"] = ModuleName.DASHBOARD.value

        # next_agent validate
        valid_agents = ["data", "research", "automation", "ca", "advocate"]
        if result.get("next_agent") not in valid_agents:
            logger.warning(f"[Planner] Invalid next_agent: {result.get('next_agent')} — using keyword fallback")
            # Don't blindly default to data — use keyword routing for better accuracy
            fallback = self._keyword_fallback_routing(original_query)
            result["next_agent"] = fallback["next_agent"]
            result["module"] = result["module"] or fallback["module"]

        if result.get("aql"):
            logger.info(f"[Planner] AQL generated: {result['aql'][:80]}")
        else:
            logger.debug("[Planner] No AQL in response (complex query)")

        logger.info(
            f"[Planner] Routed → "
            f"module: {result.get('module')} | "
            f"next_agent: {result.get('next_agent')}"
        )
        return result

    def _keyword_fallback_routing(self, query: str) -> dict:
        """
        Keyword-based routing when LLM output is unparseable.
        Better than crashing or defaulting everything to data agent.
        """
        q = query.lower()

        # Billing — write operations → automation; read → data
        if any(w in q for w in ["invoice", "billing", "payment", "expense", "receipt"]):
            is_write = any(w in q for w in ["create", "make", "record", "add", "new", "generate"])
            return {
                "intent":     "billing operation",
                "module":     "billing",
                "next_agent": "automation" if is_write else "data",
                "aql":        None,
                "confidence": 0.7,
                "reasoning":  "keyword fallback — billing",
            }

        # Compliance / Tax
        if any(w in q for w in ["gst", "itr", "tds", "tax", "compliance",
                                  "deadline", "advance tax", "audit"]):
            return {
                "intent":     "compliance/tax query",
                "module":     "compliance",
                "next_agent": "ca",
                "aql":        None,
                "confidence": 0.7,
                "reasoning":  "keyword fallback — compliance",
            }

        # Legal Research
        if any(w in q for w in ["section", "precedent", "case law", "judgment",
                                  "supreme court", "high court", "itat", "cestat",
                                  "statute", " act ", "rule"]):
            return {
                "intent":     "legal research",
                "module":     "legal_research",
                "next_agent": "research",
                "aql":        None,
                "confidence": 0.7,
                "reasoning":  "keyword fallback — research",
            }

        # Advocate / drafting
        if any(w in q for w in ["draft", "notice", "vakalatnama", "vakalat",
                                  "hearing", "court date", "legal notice", "plaint",
                                  "power of attorney", "court procedure"]):
            return {
                "intent":     "legal drafting",
                "module":     "cases",
                "next_agent": "advocate",
                "aql":        None,
                "confidence": 0.7,
                "reasoning":  "keyword fallback — advocate",
            }

        # Cases
        if any(w in q for w in ["case", "hearing", "matter", "client", "advocate"]):
            return {
                "intent":     "case management",
                "module":     "cases",
                "next_agent": "data",
                "aql":        None,
                "confidence": 0.7,
                "reasoning":  "keyword fallback — cases",
            }

        # Default
        return {
            "intent":     query,
            "module":     ModuleName.DASHBOARD.value,
            "next_agent": "data",
            "aql":        None,
            "confidence": 0.5,
            "reasoning":  "default fallback",
        }

    def _fallback_response(self, query: str) -> dict:
        """Legacy alias — now delegates to keyword fallback."""
        return self._keyword_fallback_routing(query)

    def _execute_tool(self, name: str, inputs: dict):
        """
        Planner has no tools — this should never be called.
        """
        logger.warning(f"[Planner] Unexpected tool call: {name}")
        return {"error": "Planner does not use tools"}