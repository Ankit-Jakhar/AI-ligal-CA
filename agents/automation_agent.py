# agents/automation_agent.py

# Automation Agent — actions execute karne ka specialist
# Yeh sirf data nahi dikhata — actually kuch KARTA hai
# Invoice banata hai, hearings schedule karta hai, reminders bhejta hai

import logging
import uuid
from datetime import datetime, timedelta
from pathlib import Path

from agents.base_agent import BaseAgent
from core.registry import tool_registry
from core.registry.agent_registry import register_agent

logger = logging.getLogger(__name__)


@register_agent(
    name="automation",
    division="system",
    description="Automation agent (handles actions like invoice creation, expense recording, status updates)",
    capabilities=["invoice_creation", "expense_recording", "case_updates", "scheduling"]
)
class AutomationAgent(BaseAgent):
    def __init__(self):
        system_prompt = self._load_prompt()

        # Automation agent ke tools — billing + compliance tools
        # Case tools bhi chahiye kyunki case update bhi karta hai
        tools = tool_registry.get_tools_for_agent("automation")

        super().__init__(
            name="automation",
            system_prompt=system_prompt,
            tools=tools
        )

    def _load_prompt(self) -> str:
        prompt_path = Path("prompts/automation_system.txt")
        if not prompt_path.exists():
            logger.warning("automation_system.txt nahi mila — fallback use kar raha hoon")
            return (
                "You are an automation agent for a legal SaaS platform. "
                "Execute actions like creating invoices, scheduling hearings, "
                "and sending reminders. Always confirm actions before executing."
            )
        return prompt_path.read_text(encoding="utf-8")

    def execute(self, query: str, context: dict) -> str:
        """
        Main method — query aur context lo, action execute karo.

        context mein hoga:
        - tenant_id: kaun si firm
        - user_id: kaun sa user action kar raha hai
        - intent: Planner ne kya samjha
        - module: kaunsa module relevant hai
        - extracted_data: Planner ya Data Agent ne jo data nikala
        """
        logger.info(f"[AutomationAgent] Executing: '{query[:50]}...'")

        messages = [
            {
                "role": "user",
                "content": (
                    f"Action Request: {query}\n\n"
                    f"Context:\n"
                    f"- Tenant ID: {context.get('tenant_id')}\n"
                    f"- User ID: {context.get('user_id')}\n"
                    f"- Module: {context.get('module')}\n"
                    f"- Intent: {context.get('intent')}\n"
                    f"- Additional Data: {context.get('extracted_data', 'None')}\n\n"
                    f"Execute the appropriate action using the available tools. "
                    f"Confirm what was done and provide a clear summary."
                )
            }
        ]

        force_tier = context.get("force_tier")
        return self.run(messages=messages, force_tier=force_tier)

    def _execute_tool(self, name: str, inputs: dict) -> dict:
        """
        Automation tools execute karo.
        Har tool ek actual action hai — DB mein write hoga production mein.
        """
        logger.info(f"[AutomationAgent] Executing tool: {name} | inputs: {inputs}")

        tool_handlers = {
            "create_invoice":           self._create_invoice,
            "record_expense":           self._record_expense,
            "update_case_status":       self._update_case_status,
            "check_gst_compliance":     self._check_gst_compliance,
            "get_itr_status":           self._get_itr_status,
            "get_compliance_calendar":  self._get_compliance_calendar,
            "calculate_tax_audit_risk": self._calc_audit_risk,
            "calculate_advance_tax":    self._calc_advance_tax,
            "get_tds_summary":          self._get_tds_summary,
            "get_payment_status":       self._get_payment_status,
            "list_pending_invoices":    self._list_pending_invoices,
        }

        handler = tool_handlers.get(name)
        if not handler:
            logger.warning(f"[AutomationAgent] Unknown tool: {name}")
            return {"error": f"Tool '{name}' not found in AutomationAgent"}

        return handler(inputs)

    # ── Tool Implementations ────────────────────────────────────────────
    # Production mein: real DB writes + external API calls
    # Abhi: mock responses — same structure jo production mein hogi

    def _create_invoice(self, inputs: dict) -> dict:
        """
        Production mein:
        1. MySQL mein invoice insert karo
        2. PDF generate karo (WeasyPrint ya similar)
        3. AWS SES se client ko email bhejo
        4. Audit log mein entry karo
        """
        client_id = inputs.get("client_id")
        amount = inputs.get("amount", 0)
        description = inputs.get("description")
        gst_rate = inputs.get("gst_rate", 18)
        due_date = inputs.get(
            "due_date",
            (datetime.now() + timedelta(days=30)).strftime("%Y-%m-%d")
        )

        # GST calculation
        gst_amount = round(amount * gst_rate / 100, 2)
        total_amount = round(amount + gst_amount, 2)

        # Unique invoice ID generate karo
        # Production mein DB auto-increment ya UUID hoga
        invoice_id = f"INV-{datetime.now().strftime('%Y%m')}-{str(uuid.uuid4())[:6].upper()}"

        logger.info(f"[AutomationAgent] Invoice created: {invoice_id} | Total: ₹{total_amount}")

        # TODO: Replace with real implementation
        # db.execute("INSERT INTO invoices ...")
        # generate_pdf(invoice_id)
        # ses_client.send_email(...)

        return {
            "success": True,
            "invoice_id": invoice_id,
            "client_id": client_id,
            "description": description,
            "base_amount": amount,
            "gst_rate": gst_rate,
            "gst_amount": gst_amount,
            "total_amount": total_amount,
            "due_date": due_date,
            "status": "pending",
            "created_at": datetime.now().isoformat(),
            "actions_taken": [
                f"Invoice {invoice_id} created in database",
                f"GST calculated at {gst_rate}% = ₹{gst_amount}",
                f"PDF generation queued",
                f"Email notification queued for client"
            ]
        }

    def _record_expense(self, inputs: dict) -> dict:
        """
        Production mein:
        INSERT INTO expenses (case_id, amount, category, description)
        + audit log entry
        """
        case_id = inputs.get("case_id", "GENERAL")   # optional — not all expenses tied to a case
        amount = inputs.get("amount")
        category = inputs.get("category")
        description = inputs.get("description", "")

        expense_id = f"EXP-{str(uuid.uuid4())[:8].upper()}"

        logger.info(f"[AutomationAgent] Expense recorded: {expense_id} | ₹{amount}")

        # TODO: Replace with real DB insert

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
                f"Category: {category} | Amount: ₹{amount}"
            ]
        }

    def _check_gst_compliance(self, inputs: dict) -> dict:
        """
        Production mein:
        GST portal API call karo ya
        stored compliance data MySQL se fetch karo
        """
        gstin = inputs.get("gstin")
        financial_year = inputs.get("financial_year", "2024-25")
        return_type = inputs.get("return_type", "all")

        logger.debug(f"[AutomationAgent] GST check: {gstin} | FY: {financial_year}")

        # TODO: Replace with real GST portal API

        return {
            "gstin": gstin,
            "financial_year": financial_year,
            "compliance_status": "partial",
            "returns": [
                {
                    "type": "GSTR1",
                    "status": "filed",
                    "filed_date": "2024-11-11",
                    "late_fee": 0
                },
                {
                    "type": "GSTR3B",
                    "status": "pending",
                    "due_date": "2024-12-20",
                    "late_fee": 0
                }
            ],
            "total_pending_returns": 1,
            "total_late_fee": 0,
            "next_due_date": "2024-12-20"
        }

    def _get_itr_status(self, inputs: dict) -> dict:
        """
        Production mein:
        Income Tax portal API ya stored ITR data fetch karo
        """
        pan = inputs.get("pan")
        assessment_year = inputs.get("assessment_year")

        logger.debug(f"[AutomationAgent] ITR status: PAN {pan} | AY {assessment_year}")

        # TODO: Replace with real IT portal API

        return {
            "pan": pan,
            "assessment_year": assessment_year,
            "filing_status": "filed",
            "acknowledgment_number": "123456789012345",
            "filing_date": "2024-07-28",
            "processing_status": "processed",
            "refund_status": "refund_issued",
            "refund_amount": 15420.00,
            "refund_date": "2024-09-15"
        }

    def _update_case_status(self, inputs: dict) -> dict:
        return {
            "success": True,
            "case_id": inputs.get("case_id"),
            "new_status": inputs.get("new_status"),
            "reason": inputs.get("reason", "Updated via automation"),
            "updated_at": datetime.now().isoformat(),
        }

    def _calc_audit_risk(self, inputs: dict) -> dict:
        return {
            "client_id": inputs.get("client_id"),
            "financial_year": inputs.get("financial_year"),
            "risk_score": 6.5, "risk_level": "medium",
            "factors": [{"factor": "Late GST filing", "weight": 3}, {"factor": "Revenue growth > 25%", "weight": 2}],
        }

    def _calc_advance_tax(self, inputs: dict) -> dict:
        income = inputs.get("estimated_income", 0)
        tds = inputs.get("tds_deducted", 0)
        tax = max(0, income * 0.30 - 12500) if income > 1500000 else max(0, income * 0.20 - 10000)
        net = max(0, tax - tds)
        return {"estimated_tax": round(tax, 2), "tds_deducted": tds, "net_advance_tax": round(net, 2)}

    def _get_tds_summary(self, inputs: dict) -> dict:
        return {"pan": inputs.get("pan"), "financial_year": inputs.get("financial_year"),
                "total_tds_deducted": 48500.0, "total_deposited": 48500.0, "short_deduction": 0}

    def _get_payment_status(self, inputs: dict) -> dict:
        return {"invoice_id": inputs.get("invoice_id"), "status": "pending",
                "total_amount": 23600.0, "due_date": "2024-12-31"}

    def _list_pending_invoices(self, inputs: dict) -> dict:
        return {"tenant_id": inputs.get("tenant_id"), "invoice_count": 2,
                "invoices": [{"invoice_id": "INV-2024-045", "amount": 23600.0, "status": "overdue"}]}

    def _get_compliance_calendar(self, inputs: dict) -> dict:
        """
        Production mein:
        MySQL se tenant ke sare clients ke
        upcoming deadlines fetch karo
        """
        tenant_id = inputs.get("tenant_id")
        days_ahead = inputs.get("days_ahead", 30)

        logger.debug(f"[AutomationAgent] Compliance calendar: tenant {tenant_id}")

        # TODO: Replace with real DB query
        # SELECT * FROM compliance_deadlines
        # WHERE tenant_id = ? AND due_date <= DATE_ADD(NOW(), INTERVAL ? DAY)

        today = datetime.now()
        return {
            "tenant_id": tenant_id,
            "period": f"Next {days_ahead} days",
            "total_deadlines": 4,
            "deadlines": [
                {
                    "type": "GSTR3B",
                    "description": "GST Return filing for November 2024",
                    "due_date": (today + timedelta(days=5)).strftime("%Y-%m-%d"),
                    "clients_affected": 8,
                    "priority": "high"
                },
                {
                    "type": "TDS_DEPOSIT",
                    "description": "TDS deposit for Q3 FY 2024-25",
                    "due_date": (today + timedelta(days=12)).strftime("%Y-%m-%d"),
                    "clients_affected": 5,
                    "priority": "high"
                },
                {
                    "type": "GSTR1",
                    "description": "GST Return GSTR1 for November 2024",
                    "due_date": (today + timedelta(days=21)).strftime("%Y-%m-%d"),
                    "clients_affected": 8,
                    "priority": "medium"
                },
                {
                    "type": "ADVANCE_TAX",
                    "description": "Advance tax Q3 installment",
                    "due_date": (today + timedelta(days=28)).strftime("%Y-%m-%d"),
                    "clients_affected": 12,
                    "priority": "medium"
                }
            ]
        }
# ```

# ---

# Ab teeno main agents ka comparison clear hai —
# ```
# DataAgent       → READ karta hai
#                   list_cases, get_payment_status

# ResearchAgent   → ANALYZE karta hai
#                   search_legal_precedent, Files API

# AutomationAgent → WRITE + ACT karta hai
#                   create_invoice, record_expense, check_gst