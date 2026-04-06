# core/aql/parser.py

# AQL (Agent Query Language) Parser
# Structured commands ko tool calls mein convert karta hai
# Zero LLM — pure deterministic Python parsing
#
# Syntax:
#   COMMAND tool_name param1=value1 param2="value with spaces"
#
# Commands:
#   FETCH    → Read operations (cacheable)
#   CREATE   → Write operations
#   UPDATE   → Modify operations
#   SEARCH   → Expensive lookup operations
#   CALCULATE → Compute operations
#   ANALYZE  → Document analysis
#
# Examples:
#   FETCH list_cases status=pending limit=10
#   FETCH get_case_details case_id=CASE-2024-001
#   CREATE create_invoice client_id=C001 amount=50000 description="ITR Filing"
#   SEARCH search_legal_precedent query="Section 148" jurisdiction=supreme_court

import logging
import re
from typing import Any

logger = logging.getLogger(__name__)


# ── Valid AQL commands ──────────────────────────────────
VALID_COMMANDS = {
    "FETCH",      # Read-only data fetch
    "CREATE",     # New record create
    "UPDATE",     # Existing record modify
    "SEARCH",     # Legal research / lookup
    "CALCULATE",  # Tax/risk calculations
    "ANALYZE",    # Document analysis
}

# ── Command → Tool mapping ──────────────────────────────
# Kaunsa command kaunse tools ke saath valid hai
COMMAND_TOOL_MAP = {
    "FETCH": [
        "get_case_details", "list_cases",
        "get_payment_status", "list_pending_invoices",
        "check_gst_compliance", "get_itr_status",
        "get_compliance_calendar", "get_statute_section",
    ],
    "CREATE": [
        "create_invoice", "record_expense",
    ],
    "UPDATE": [
        "update_case_status",
    ],
    "SEARCH": [
        "search_legal_precedent",
    ],
    "CALCULATE": [
        "calculate_tax_audit_risk",
    ],
    "ANALYZE": [
        "analyze_document_with_file_id",
    ],
}


class AQLResult:
    """Parse result — success ya failure with details."""

    def __init__(
        self,
        success: bool,
        command: str | None = None,
        tool_name: str | None = None,
        params: dict | None = None,
        error: str | None = None,
        raw: str = "",
    ):
        self.success = success
        self.command = command
        self.tool_name = tool_name
        self.params = params or {}
        self.error = error
        self.raw = raw

    def to_dict(self) -> dict:
        return {
            "success": self.success,
            "command": self.command,
            "tool_name": self.tool_name,
            "params": self.params,
            "error": self.error,
            "raw": self.raw,
        }


class AQLParser:
    """
    AQL command parser + validator.

    Usage:
        parser = AQLParser()
        parser.register_tools_from_list(CASE_TOOLS)
        result = parser.parse("FETCH list_cases status=pending")
        if result.success:
            tool_name = result.tool_name  # "list_cases"
            params = result.params        # {"status": "pending"}
    """

    def __init__(self):
        # tool_name → {"properties": {...}, "required": [...]}
        self._tool_schemas: dict[str, dict] = {}
        logger.info("[AQL] Parser initialized")

    # ── Tool Registration ───────────────────────────────

    def register_tool(self, name: str, input_schema: dict) -> None:
        """Single tool register karo with its schema."""
        self._tool_schemas[name] = input_schema
        logger.debug(f"[AQL] Registered tool: {name}")

    def register_tools_from_list(self, tools_list: list[dict]) -> None:
        """
        Tool definition list se bulk register karo.
        Directly CASE_TOOLS, BILLING_TOOLS etc. pass kar sakte ho.
        """
        for tool in tools_list:
            name = tool.get("name")
            schema = tool.get("input_schema", {})
            if name:
                self.register_tool(name, schema)

    @property
    def registered_tools(self) -> list[str]:
        return list(self._tool_schemas.keys())

    # ── Main Parse Method ───────────────────────────────

    def parse(self, aql_string: str) -> AQLResult:
        """
        AQL string parse karo → AQLResult return karo.

        Args:
            aql_string: e.g. "FETCH list_cases status=pending limit=10"

        Returns:
            AQLResult with success/failure + tool_name + params
        """
        raw = aql_string.strip() if aql_string else ""

        if not raw:
            return AQLResult(
                success=False, error="Empty AQL string", raw=raw
            )

        logger.debug(f"[AQL] Parsing: {raw[:100]}")

        # ── Step 1: Command extract karo ────────────────
        parts = raw.split(None, 2)  # Split max 3 parts
        if len(parts) < 2:
            return AQLResult(
                success=False,
                error=f"Invalid AQL — need at least COMMAND + tool_name. Got: '{raw}'",
                raw=raw,
            )

        command = parts[0].upper()
        tool_name = parts[1].lower()
        params_str = parts[2] if len(parts) > 2 else ""

        # ── Step 2: Command validate karo ───────────────
        if command not in VALID_COMMANDS:
            return AQLResult(
                success=False,
                error=(
                    f"Unknown command: '{command}'. "
                    f"Valid: {', '.join(sorted(VALID_COMMANDS))}"
                ),
                raw=raw,
            )

        # ── Step 3: Tool validate karo ──────────────────
        if tool_name not in self._tool_schemas:
            return AQLResult(
                success=False,
                error=(
                    f"Unknown tool: '{tool_name}'. "
                    f"Registered: {', '.join(self.registered_tools)}"
                ),
                raw=raw,
            )

        # Command-tool compatibility check
        allowed_tools = COMMAND_TOOL_MAP.get(command, [])
        if allowed_tools and tool_name not in allowed_tools:
            return AQLResult(
                success=False,
                error=(
                    f"Tool '{tool_name}' not allowed with {command}. "
                    f"Allowed: {', '.join(allowed_tools)}"
                ),
                raw=raw,
            )

        # ── Step 4: Parameters parse karo ───────────────
        params = self._parse_params(params_str)
        if params is None:
            return AQLResult(
                success=False,
                error=f"Failed to parse parameters: '{params_str}'",
                raw=raw,
            )

        # ── Step 5: Type casting karo ───────────────────
        schema = self._tool_schemas[tool_name]
        typed_params = self._cast_types(params, schema)

        # ── Step 6: Required params validate karo ───────
        required = schema.get("required", [])
        missing = [r for r in required if r not in typed_params]
        if missing:
            return AQLResult(
                success=False,
                error=(
                    f"Missing required params for '{tool_name}': "
                    f"{', '.join(missing)}"
                ),
                raw=raw,
            )

        # ── Success ─────────────────────────────────────
        logger.info(
            f"[AQL] Parsed: {command} {tool_name} | "
            f"params: {len(typed_params)}"
        )

        return AQLResult(
            success=True,
            command=command,
            tool_name=tool_name,
            params=typed_params,
            raw=raw,
        )

    # ── Parameter Parsing ───────────────────────────────

    def _parse_params(self, params_str: str) -> dict | None:
        """
        Key=value pairs parse karo.
        Handles: quoted strings, numbers, booleans.

        Examples:
            'status=pending limit=10'
            → {"status": "pending", "limit": "10"}

            'description="ITR Filing FY 2024-25" amount=50000'
            → {"description": "ITR Filing FY 2024-25", "amount": "50000"}
        """
        if not params_str or not params_str.strip():
            return {}

        params = {}

        # Regex: key=value or key="value with spaces"
        # Matches: key="quoted value" OR key=simple_value
        pattern = r'(\w+)\s*=\s*(?:"([^"]*?)"|(\S+))'

        matches = re.findall(pattern, params_str)

        for key, quoted_val, simple_val in matches:
            value = quoted_val if quoted_val else simple_val
            params[key] = value

        return params

    # ── Type Casting ────────────────────────────────────

    def _cast_types(self, params: dict, schema: dict) -> dict:
        """
        Schema ke hisaab se string values ko sahi type mein cast karo.
        "10" → 10 (integer), "true" → True (boolean), etc.
        """
        properties = schema.get("properties", {})
        typed = {}

        for key, value in params.items():
            prop = properties.get(key, {})
            prop_type = prop.get("type", "string")

            try:
                if prop_type == "integer":
                    typed[key] = int(value)
                elif prop_type == "number":
                    typed[key] = float(value)
                elif prop_type == "boolean":
                    typed[key] = value.lower() in ("true", "1", "yes")
                else:
                    typed[key] = str(value)
            except (ValueError, TypeError):
                # Cast fail → keep as string
                typed[key] = str(value)
                logger.debug(
                    f"[AQL] Type cast failed for {key}={value} "
                    f"(expected {prop_type}), keeping as string"
                )

        return typed

    # ── AQL Detection ───────────────────────────────────

    @staticmethod
    def is_aql(text: str) -> bool:
        """
        Check if text looks like an AQL command.
        Router/Planner ki response mein AQL detect karne ke liye.

        Returns True if text starts with a valid AQL command keyword.
        """
        if not text or not text.strip():
            return False
        first_word = text.strip().split()[0].upper()
        return first_word in VALID_COMMANDS

    @staticmethod
    def extract_aql(text: str) -> str | None:
        """
        LLM response mein se AQL command extract karo.
        LLM might wrap it in ```aql ... ``` blocks or prefix it.

        Returns: AQL string or None if not found.
        """
        if not text:
            return None

        text = text.strip()

        # Direct AQL — starts with a command
        first_word = text.split()[0].upper() if text else ""
        if first_word in VALID_COMMANDS:
            # Take only the first line (AQL is single-line)
            return text.split("\n")[0].strip()

        # Wrapped in code block: ```aql ... ```
        aql_block = re.search(
            r"```(?:aql)?\s*\n?(.*?)\n?```",
            text,
            re.DOTALL,
        )
        if aql_block:
            aql_line = aql_block.group(1).strip().split("\n")[0]
            if AQLParser.is_aql(aql_line):
                return aql_line

        # Tagged: [AQL] FETCH list_cases ...
        tagged = re.search(r"\[AQL\]\s*(.+)", text)
        if tagged:
            aql_line = tagged.group(1).strip()
            if AQLParser.is_aql(aql_line):
                return aql_line

        return None


# ── Singleton ───────────────────────────────────────────
aql_parser = AQLParser()