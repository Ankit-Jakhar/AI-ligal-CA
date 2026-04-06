# agents/data_agent.py

# Data Agent — MySQL se data fetch karne ka specialist
# Yeh BaseAgent inherit karta hai — tool_use loop wahan se aata hai
# Sirf _execute_tool() override kiya hai — apne tools ke liye


import logging
import uuid
from datetime import datetime, timedelta
from core.registry.agent_registry import register_agent
from agents.base_agent import BaseAgent
from core.registry import tool_registry
from pathlib import Path

logger = logging.getLogger(__name__)

@register_agent(
    name="data",
    division="system",
    description="Data agent (handles data queries, retrieval, and basic analysis)",
    capabilities=["data_query", "data_retrieval", "basic_analysis"]
)
class DataAgent(BaseAgent):
    def __init__(self):
        # System prompt file se load karo
        system_prompt = self._load_prompt()

        # tool_registry se Data Agent ke tools lo
        # Case tools, billing tools — sab yahan se aate hain
        tools = tool_registry.get_tools_for_agent("data")

        super().__init__(
            name="data",
            system_prompt=system_prompt,
            tools=tools
        )

    def _load_prompt(self) -> str:
        """prompts/data_system.txt se system prompt load karo"""
        prompt_path = Path("prompts/data_system.txt")
        if not prompt_path.exists():
            logger.warning("data_system.txt nahi mila — fallback use kar raha hoon")
            return (
                "You are a data retrieval agent for a legal SaaS platform. "
                "Use the provided tools to fetch accurate data. Never fabricate information."
            )
        return prompt_path.read_text(encoding="utf-8")

    def fetch(self, query: str, context: dict) -> str:
        """
        Main method — query aur context lo, data fetch karo.

        context mein hoga:
        - tenant_id: kaun si firm
        - user_id: kaun sa user
        - intent: Planner ne kya samjha
        - module: kaunsa module relevant hai
        """
        logger.info(f"[DataAgent] Fetching data for: '{query[:50]}...'")

        # Claude ko message banao — context bhi do taaki
        # woh sahi tool sahi arguments ke saath call kare
        messages = [
            {
                "role": "user",
                "content": (
                    f"User query: {query}\n\n"
                    f"Context:\n"
                    f"- Tenant ID: {context.get('tenant_id')}\n"
                    f"- Module: {context.get('module')}\n"
                    f"- Intent: {context.get('intent')}\n\n"
                    f"Use the appropriate tool to fetch the required data "
                    f"and present it clearly."
                )
            }
        ]

        force_tier = context.get("force_tier")
        return self.run(messages=messages, force_tier=force_tier)

    def _execute_tool(self, name: str, inputs: dict) -> dict:
        """
        Claude tool maangta hai — hum yahan execute karte hain.

        Production mein: real MySQL queries yahan hongi
        Abhi: mock data return karte hain — agent logic test karne ke liye

        Tool routing — naam ke hisaab se sahi function call karo
        """
        logger.info(f"[DataAgent] Executing: {name} | inputs: {inputs}")

        # ── Tool routing ────────────────────────────────────────────────
        # Har tool ka apna handler function hai neeche
        tool_handlers = {
            "get_case_details":        self._get_case_details,
            "list_cases":              self._list_cases,
            "update_case_status":      self._update_case_status,
            "get_payment_status":      self._get_payment_status,
            "list_pending_invoices":   self._list_pending_invoices,
            "get_compliance_calendar": self._get_compliance_calendar,
            "record_expense":          self._record_expense,
        }

        handler = tool_handlers.get(name)

        if not handler:
            # Tool exist nahi karta — clearly batao Claude ko
            logger.warning(f"[DataAgent] Unknown tool: {name}")
            return {"error": f"Tool '{name}' not found in DataAgent"}

        # Handler call karo aur result return karo
        return handler(inputs)

    # ── Tool Implementations ────────────────────────────────────────────
    # Yeh sab abhi MOCK hain — production mein MySQL queries se replace karo
    # Mock kyun? Kyunki agent logic aur DB logic alag alag test karo

    def _get_case_details(self, inputs: dict) -> dict:
        """
        Production mein:
        SELECT * FROM cases WHERE case_id = %s AND tenant_id = %s
        """
        case_id = inputs.get("case_id")
        logger.debug(f"[DataAgent] Fetching case: {case_id}")

        # TODO: Replace with real MySQL query

        from dummy_data import CASES
        for c in CASES:
            if c["case_id"] == case_id:
                return {
                    "case_id": c["case_id"],
                    "title": c["title"],
                    "client_name": c["client_name"],
                    "client_id": c["client_id"],
                    "status": c["status"],
                    "case_type": c["case_type"],
                    "assigned_advocate": c["assigned_advocate"],
                    "filing_date": c["filing_date"],
                    "next_hearing": c.get("next_hearing"),
                    "court": c["court"],
                    "description": c["description"],
                    "last_updated": datetime.now().isoformat(),
                }

        # Fallback for unknown case IDs
        return {
            "case_id": case_id,
            "title": f"Case {case_id} not found",
            "status": "not_found",
            "last_updated": datetime.now().isoformat(),
        }

    def _list_cases(self, inputs: dict) -> dict:
        """
        Production mein:
        SELECT * FROM cases WHERE tenant_id = %s AND status = %s LIMIT %s
        """
        tenant_id = inputs.get("tenant_id")
        status = inputs.get("status", "all")
        limit = inputs.get("limit", 10)
        logger.debug(f"[DataAgent] Listing cases — tenant: {tenant_id}, status: {status}")

        # TODO: Replace with real MySQL query

        # Mock response from dummy_data
        from dummy_data import CASES
        filtered = CASES
        if status and status != "all":
            filtered = [c for c in CASES if c["status"] == status]
        if tenant_id:
            tenant_filtered = [c for c in filtered if c.get("tenant_id") == tenant_id]
            if tenant_filtered:
                filtered = tenant_filtered
        filtered = filtered[:limit]

        return {
            "tenant_id": tenant_id,
            "total_count": len(filtered),
            "filter": status,
            "cases": [
                {
                    "case_id": c["case_id"],
                    "title": c["title"],
                    "client_name": c["client_name"],
                    "status": c["status"],
                    "case_type": c["case_type"],
                    "next_hearing": c.get("next_hearing"),
                    "assigned_advocate": c["assigned_advocate"],
                }
                for c in filtered
            ]
        }

    def _update_case_status(self, inputs: dict) -> dict:
        """
        Production mein:
        UPDATE cases SET status = %s WHERE case_id = %s
        + INSERT INTO audit_logs ...
        """
        case_id = inputs.get("case_id")
        new_status = inputs.get("new_status")
        reason = inputs.get("reason", "No reason provided")
        logger.debug(f"[DataAgent] Updating case {case_id} → {new_status}")

        # TODO: Replace with real MySQL update + audit log insert

        return {
            "success": True,
            "case_id": case_id,
            "previous_status": "active",   # real mein DB se aayega
            "new_status": new_status,
            "reason": reason,
            "updated_at": datetime.now().isoformat(),
            "updated_by": "system",         # real mein user_id se aayega
            "audit_log_id": "AUDIT-789"     # real mein DB generated ID
        }

    def _get_payment_status(self, inputs: dict) -> dict:
        """
        Production mein:
        SELECT * FROM invoices WHERE invoice_id = %s
        """
        invoice_id = inputs.get("invoice_id")
        logger.debug(f"[DataAgent] Checking payment: {invoice_id}")

        # TODO: Replace with real MySQL query

        # Mock data — match with dummy_data.py invoices
        from dummy_data import INVOICES
        for inv in INVOICES:
            if inv["invoice_id"] == invoice_id:
                return {
                    "invoice_id": inv["invoice_id"],
                    "client_name": inv["client_name"],
                    "total_amount": inv["total_amount"],
                    "base_amount": inv["base_amount"],
                    "gst_amount": inv["gst_amount"],
                    "gst_rate": inv["gst_rate"],
                    "status": inv["status"],
                    "due_date": inv["due_date"],
                    "created_at": inv.get("paid_date") or inv["due_date"],
                    "description": inv["description"],
                }

        # Fallback for unknown invoice IDs
        return {
            "invoice_id": invoice_id,
            "client_name": "Unknown",
            "total_amount": 0,
            "status": "not_found",
            "due_date": None,
            "description": f"Invoice {invoice_id} not found in records",
        }

    def _list_pending_invoices(self, inputs: dict) -> dict:
        """
        Production mein:
        SELECT * FROM invoices
        WHERE tenant_id = %s AND status IN ('pending', 'overdue')
        """
        tenant_id = inputs.get("tenant_id")
        overdue_only = inputs.get("overdue_only", False)
        logger.debug(f"[DataAgent] Listing pending invoices — tenant: {tenant_id}")

        # TODO: Replace with real MySQL query

        from dummy_data import INVOICES
        pending = [i for i in INVOICES if i["status"] in ("pending", "overdue")]
        if tenant_id:
            tenant_filtered = [i for i in pending if i.get("tenant_id") == tenant_id]
            if tenant_filtered:
                pending = tenant_filtered
        if overdue_only:
            pending = [i for i in pending if i["status"] == "overdue"]

        total_amount = sum(i["total_amount"] for i in pending)

        return {
            "tenant_id": tenant_id,
            "total_pending_amount": total_amount,
            "invoice_count": len(pending),
            "invoices": [
                {
                    "invoice_id": i["invoice_id"],
                    "client": i["client_name"],
                    "amount": i["total_amount"],
                    "status": i["status"],
                    "due_date": i["due_date"],
                    "days_overdue": max(0, (datetime.now() - datetime.strptime(i["due_date"], "%Y-%m-%d")).days) if i["status"] == "overdue" else 0,
                }
                for i in pending
            ]
        }
    def _get_compliance_calendar(self, inputs: dict) -> dict:
        """
        Production: SELECT deadlines WHERE tenant_id = ? AND due_date <= NOW() + INTERVAL ? DAY
        """
        tenant_id = inputs.get("tenant_id")
        days_ahead = inputs.get("days_ahead", 30)
        today = datetime.now()
        return {
            "tenant_id": tenant_id,
            "period": f"Next {days_ahead} days",
            "total_deadlines": 4,
            "deadlines": [
                {"type": "GSTR3B",       "description": "GST Return filing Nov 2024",  "due_date": (today + timedelta(days=5)).strftime("%Y-%m-%d"),  "clients_affected": 8,  "priority": "high"},
                {"type": "TDS_DEPOSIT",  "description": "TDS deposit Q3 FY 2024-25",   "due_date": (today + timedelta(days=12)).strftime("%Y-%m-%d"), "clients_affected": 5,  "priority": "high"},
                {"type": "GSTR1",        "description": "GSTR1 filing Nov 2024",        "due_date": (today + timedelta(days=21)).strftime("%Y-%m-%d"), "clients_affected": 8,  "priority": "medium"},
                {"type": "ADVANCE_TAX",  "description": "Advance Tax Q3 installment",  "due_date": (today + timedelta(days=28)).strftime("%Y-%m-%d"), "clients_affected": 12, "priority": "medium"},
            ],
        }

    def _record_expense(self, inputs: dict) -> dict:
        """
        Production: INSERT INTO expenses (case_id, amount, category, description, tenant_id)
        """
        case_id = inputs.get("case_id", "GENERAL")
        amount = inputs.get("amount")
        category = inputs.get("category", "other")
        description = inputs.get("description", "")
        expense_id = f"EXP-{uuid.uuid4().hex[:8].upper()}"
        logger.info(f"[DataAgent] Expense recorded: {expense_id} | ₹{amount} | {category}")
        return {
            "success": True,
            "expense_id": expense_id,
            "case_id": case_id,
            "amount": amount,
            "category": category,
            "description": description,
            "recorded_at": datetime.now().isoformat(),
            "actions_taken": [
                f"Expense {expense_id} recorded against case {case_id}",
                f"Category: {category} | Amount: ₹{amount}",
            ],
        }


# ---

# Ab relationship bilkul clear hai —
# ```
# PlannerAgent.plan()
#     → next_agent: "data"
#         → DataAgent.fetch()
#             → BaseAgent.run()       ← tool_use loop
#                 → Claude tools maangta hai
#                     → _execute_tool()   ← yahan mock/real DB
#                 → Claude final response deta hai