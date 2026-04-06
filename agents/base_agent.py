# agents/base_agent.py

# BaseAgent — sabka parent class
# Ab LLM Router use karta hai — hardcoded model nahi
# Router khud decide karta hai:
# - Kaunsa model use karein
# - TOON compression
# - Prompt caching
# - Fallback chain
# - Budget check


import json
import logging
import uuid
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Generator

from core.llm_router import llm_router
from core.toon import compress, decompress, is_tabular

logger = logging.getLogger(__name__)


class BaseAgent:
    # Agents that handle tool results and need TOON parsing instructions
    _TOON_AGENTS = {"data", "ca", "automation", "research", "advocate"}

    def __init__(self, name: str, system_prompt: str, tools: list[dict]):
        self.name = name
        # Only add TOON instruction for agents that actually receive tool data
        if name in self._TOON_AGENTS:
            system_prompt += (
                "\n\nData may be in TOON format: [N]{field1,field2}:\nval1,val2\n"
                "Parse each line as a row with the header fields."
                "\n\nNever output tool_code or print() in your response. "
                "Present tool results clearly. You are the expert on this platform."
            )
        self.system_prompt = system_prompt
        self.tools = tools
        logger.info(f"[{self.name}] Agent initialized")

    def run(self, messages: list[dict], force_tier: str | None = None) -> str:
        iteration = 0
        max_iter = 10
        loop_messages = list(messages)
        logger.debug(
            f"[{self.name}] Starting | "
            f"messages: {len(loop_messages)} | "
            f"tools: {len(self.tools)}"
        )
        while iteration < max_iter:
            iteration += 1
            logger.debug(f"[{self.name}] Iteration {iteration}")
            result = llm_router.route(
                agent_name=self.name,
                messages=loop_messages,
                system_prompt=self.system_prompt,
                tools=self.tools if self.tools else None,
                force_tier=force_tier,
            )
            if not result["success"]:
                error = result.get("error", {})
                logger.error(
                    f"[{self.name}] Router error: "
                    f"{error.get('type')} — {error.get('message')}"
                )
                return (
                    f"Request failed: {error.get('message', 'Unknown error')}. "
                    f"{error.get('action', '')}"
                )
            content = result["content"] or ""
            model_used = result["model_used"]
            logger.debug(
                f"[{self.name}] Response | "
                f"model: {model_used} | "
                f"tokens: {result['tokens_used']} | "
                f"cost: ${result['cost_usd']:.4f}"
            )
            raw_response = self._get_raw_response()
            if raw_response and self._has_tool_calls(raw_response):
                tool_results = self._execute_tool_calls(raw_response)
                loop_messages.append({
                    "role":    "assistant",
                    "content": content,
                    "tool_calls": self._extract_tool_calls(raw_response)
                })
                for tool_result in tool_results:
                    loop_messages.append(tool_result)
                continue
            logger.info(
                f"[{self.name}] Done in {iteration} iteration(s) | "
                f"model: {model_used}"
            )
            return content

    def _execute_tool_calls(self, response: Any) -> list[dict]:
        """
        Execute all tool calls found in the LLM response — in parallel if multiple.
        Returns a list of tool result dicts in original call order.
        """
        try:
            tool_calls = response.choices[0].message.tool_calls or []
        except (AttributeError, IndexError):
            logger.error(f"[{self.name}] No tool_calls found in response.")
            return []

        def _run_one(tc) -> dict:
            tool_id = getattr(tc, 'id', None) or getattr(tc, 'tool_call_id', None) or str(uuid.uuid4())
            fn = getattr(tc, 'function', None) or getattr(tc, 'fn', None)
            if fn is None and hasattr(tc, 'name'):
                fn = tc
            tool_name  = getattr(fn, 'name', None) or (fn.get('name') if isinstance(fn, dict) else None)
            tool_input = getattr(fn, 'arguments', None) or (fn.get('arguments') if isinstance(fn, dict) else None)
            if isinstance(tool_input, str):
                try:
                    tool_input = json.loads(tool_input)
                except (json.JSONDecodeError, TypeError):
                    tool_input = {}
            elif tool_input is None:
                tool_input = {}

            logger.info(f"[{self.name}] Tool: {tool_name} | input: {tool_input}")
            try:
                result = self._execute_tool(tool_name, tool_input)
            except NotImplementedError:
                result = {"error": f"Tool '{tool_name}' not implemented", "action": "Override _execute_tool()"}
            except Exception as e:
                result = {"error": str(e), "tool": tool_name}
                logger.error(f"[{self.name}] Tool error: {tool_name} | {e}")

            # TOON-compress only tool results (not user/assistant messages)
            try:
                parsed = json.loads(result) if isinstance(result, str) else result
            except Exception:
                parsed = result
            if is_tabular(parsed):
                result_str = compress(parsed)
                logger.debug(f"[TOON] Compressed tool result: {tool_name}")
            else:
                result_str = json.dumps(result, ensure_ascii=False)

            return {"role": "tool", "tool_call_id": tool_id, "content": result_str}

        # Single tool: no overhead; multiple tools: run in parallel
        if len(tool_calls) == 1:
            return [_run_one(tool_calls[0])]

        with ThreadPoolExecutor(max_workers=min(len(tool_calls), 4)) as pool:
            # map preserves order
            return list(pool.map(_run_one, tool_calls))



    def stream(
        self,
        messages: list[dict],
        force_tier: str | None = None,
    ) -> Generator[str, None, None]:
        """
        Streaming version of run().

        Strategy:
        - Tool-call iterations run synchronously (tools need results before proceeding).
        - Once all tool results are appended to messages, the FINAL synthesis call
          is made via stream_route() so tokens arrive incrementally.
        - If there are no tool calls at all (e.g. planner, direct answer), the
          already-fetched non-stream response is yielded in one shot — no extra call.
        """
        loop_messages = list(messages)
        max_iter = 5

        for iteration in range(max_iter):
            result = llm_router.route(
                agent_name=self.name,
                messages=loop_messages,
                system_prompt=self.system_prompt,
                tools=self.tools if self.tools else None,
                force_tier=force_tier,
            )

            if not result["success"]:
                err = result.get("error", {})
                yield f"[Error: {err.get('message', 'Unknown error')}]"
                return

            raw = self._get_raw_response()

            if raw and self._has_tool_calls(raw):
                # Execute tools synchronously, then stream the synthesis
                content      = result["content"] or ""
                tool_results = self._execute_tool_calls(raw)

                loop_messages.append({
                    "role":       "assistant",
                    "content":    content,
                    "tool_calls": self._extract_tool_calls(raw),
                })
                for tr in tool_results:
                    loop_messages.append(tr)

                # Stream the final synthesis (LLM now has all tool results)
                yield from llm_router.stream_route(
                    agent_name=self.name,
                    messages=loop_messages,
                    system_prompt=self.system_prompt,
                    force_tier=force_tier,
                )
                return

            # No tool calls — direct answer already fetched; yield as-is
            yield result["content"] or ""
            return

        yield "[Max iterations reached]"

    def _execute_tool(self, name: str, inputs: dict) -> Any:
        """
        Execute a specific tool. Child class must implement.
        name: Tool name e.g. 'get_case_details'
        inputs: Tool input parameters
        Returns: Tool execution result (any JSON-serializable type)
        Raises NotImplementedError if child class doesn't implement
        """
        raise NotImplementedError(
            f"[{self.name}] Tool '{name}' not implemented. "
            f"Override _execute_tool() in child class."
        )



    def _get_raw_response(self) -> Any:
        """
        Get raw LiteLLM response for tool call detection.
        Uses thread-local storage first for thread safety,
        falls back to instance attribute for compatibility.
        """
        from core.llm_router.router import _local
        return getattr(_local, 'last_response', getattr(llm_router, '_last_response', None))

    def _has_tool_calls(self, response: Any) -> bool:
        """
        Check if LLM response contains tool calls.
        response: Raw LiteLLM response
        Returns True if tool calls present.
        """
        try:
            tool_calls = response.choices[0].message.tool_calls
            return bool(tool_calls)
        except (AttributeError, IndexError):
            return False

    def _extract_tool_calls(self, response: Any) -> list[dict]:
        """
        Extract tool calls from LiteLLM response.
        Handles Gemini/Anthropic format.
        """
        try:
            tool_calls = response.choices[0].message.tool_calls or []
            result = []
            for tc in tool_calls:
                tc_id = getattr(tc, 'id', None) or getattr(tc, 'tool_call_id', None) or str(uuid.uuid4())
                fn = getattr(tc, 'function', None) or getattr(tc, 'fn', None)
                if fn is None and hasattr(tc, 'name'):
                    fn = tc
                fn_name = getattr(fn, 'name', None) or fn.get('name') if fn else None
                fn_args = getattr(fn, 'arguments', None) or fn.get('arguments') if fn else None
                result.append({
                    "id": tc_id,
                    "type": "function",
                    "function": {
                        "name": fn_name,
                        "arguments": fn_args,
                    }
                })
            return result
        except (AttributeError, IndexError):
            return []