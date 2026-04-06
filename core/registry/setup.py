# core/registry/setup.py
# Registry setup — server start pe ek baar chalega

import logging

from core.registry.tool_registry import tool_registry
from core.aql import aql_parser

from tools.case_tools import CASE_TOOLS
from tools.billing_tools import BILLING_TOOLS
from tools.compliance_tools import COMPLIANCE_TOOLS
from tools.research_tools import RESEARCH_TOOLS
from tools.advocate_tools import ADVOCATE_TOOLS

# Register all tools with AQL parser (for fast-track execution)
for _tlist in (CASE_TOOLS, BILLING_TOOLS, COMPLIANCE_TOOLS, RESEARCH_TOOLS, ADVOCATE_TOOLS):
    aql_parser.register_tools_from_list(_tlist)

logger = logging.getLogger(__name__)


def setup_registry() -> None:
    """
    Initialize the global tool registry with all available tools.
    Called once at server startup. Tool-to-agent mapping:
      READ ops          → data agent
      WRITE/ACTION ops  → automation agent
      COMPLIANCE/TAX    → ca agent (+ automation as fallback)
      LEGAL RESEARCH    → research agent
      ADVOCATE-SPECIFIC → advocate agent
    """
    logger.info("[Setup] Starting registry setup...")

    # ── Case Tools ──────────────────────────────────────────
    for tool in CASE_TOOLS:
        name = tool.get("name")
        if name == "update_case_status":
            tool_registry.register(tool_definition=tool, agents=["automation", "advocate"])
        else:
            tool_registry.register(tool_definition=tool, agents=["data", "advocate"])

    # ── Billing Tools ───────────────────────────────────────
    _billing_write = {"create_invoice", "record_expense"}
    for tool in BILLING_TOOLS:
        if tool.get("name") in _billing_write:
            # Also register with data so routing mismatch is handled gracefully
            tool_registry.register(tool_definition=tool, agents=["automation", "data"])
        else:
            tool_registry.register(tool_definition=tool, agents=["data", "ca"])

    # ── Compliance Tools ────────────────────────────────────
    # All compliance tools → ca agent (primary) + automation (fallback)
    # get_compliance_calendar → also data agent
    for tool in COMPLIANCE_TOOLS:
        name = tool.get("name")
        agents = ["ca", "automation"]
        if name == "get_compliance_calendar":
            agents = ["ca", "automation", "data"]
        tool_registry.register(tool_definition=tool, agents=agents)

    # ── Research Tools ──────────────────────────────────────
    for tool in RESEARCH_TOOLS:
        tool_registry.register(tool_definition=tool, agents=["research", "advocate"])

    # ── Advocate Tools ──────────────────────────────────────
    for tool in ADVOCATE_TOOLS:
        tool_registry.register(tool_definition=tool, agents=["advocate"])

    # ── Summary log ─────────────────────────────────────────
    summary = tool_registry.summary()
    logger.info(
        f"[Setup] Registry ready — "
        f"total tools: {summary['total_tools']} | "
        f"agents: {summary['per_agent']}"
    )
