# agents/ca_agent.py

# CA (Chartered Accountant) Agent — tax, GST, ITR, audit specialist
# Handles: Tax planning, GST compliance, ITR filing, audit risk, TDS

import logging
from pathlib import Path

from agents.base_agent import BaseAgent
from core.registry import tool_registry
from core.registry.agent_registry import register_agent

logger = logging.getLogger(__name__)


@register_agent(
    name="ca",
    division="compliance",
    description="CA agent (handles tax, GST, ITR, TDS, audit queries)",
    capabilities=["tax_planning", "gst_compliance", "itr_filing", "tds", "audit_risk"]
)
class CAAgent(BaseAgent):
    def __init__(self):
        system_prompt = self._load_prompt()
        tools = tool_registry.get_tools_for_agent("ca")

        super().__init__(
            name="ca",
            system_prompt=system_prompt,
            tools=tools
        )

    def _load_prompt(self) -> str:
        prompt_path = Path("prompts/ca_system.txt")
        if not prompt_path.exists():
            return (
                "You are an expert CA (Chartered Accountant) assistant with deep knowledge "
                "of Indian tax law, GST, and compliance.\n\n"
                "Respond like a senior CA colleague — direct, accurate, and actionable.\n"
                "Never say 'As an AI' or add unnecessary disclaimers. "
                "You ARE the CA expert on this platform.\n\n"
                "RESPONSE STYLE:\n"
                "- Give specific answers with section numbers and deadlines\n"
                "- If calculating tax, show the working clearly\n"
                "- Always mention exact due dates for compliance queries\n"
                "- Use ₹ symbol for amounts, never 'INR' or 'Rs.'\n"
                "- For GST: always bifurcate CGST+SGST or IGST\n"
            )
        return prompt_path.read_text(encoding="utf-8")

    def analyze(self, query: str, context: dict) -> str:
        """CA analysis — tax, GST, compliance queries"""
        logger.info(f"[CAAgent] Query: '{query[:50]}...'")

        history = context.get("history", [])

        messages = list(history)
        messages.append(
            {
                "role": "user",
                "content": (
                    f"CA Query: {query}\n\n"
                    f"Context:\n"
                    f"- Tenant ID: {context.get('tenant_id')}\n"
                    f"- Intent: {context.get('intent')}\n"
                    f"- Module: {context.get('module')}\n\n"
                    f"Provide accurate CA/tax analysis using available tools."
                )
            }
        )

        force_tier = context.get("force_tier", "medium")
        return self.run(messages=messages, force_tier=force_tier)

    def _execute_tool(self, name: str, inputs: dict) -> dict:
        logger.info(f"[CAAgent] Tool: {name}")

        tool_handlers = {
            "check_gst_compliance":     self._check_gst,
            "get_itr_status":           self._get_itr,
            "calculate_tax_audit_risk": self._calc_audit_risk,
            "get_compliance_calendar":  self._get_calendar,
            "get_payment_status":       self._get_payment,
            "calculate_advance_tax":    self._calc_advance_tax,
            "get_tds_summary":          self._get_tds_summary,
            "record_expense":           self._record_expense,
            "list_pending_invoices":    self._list_pending_invoices,
        }

        handler = tool_handlers.get(name)
        if not handler:
            return {"error": f"Tool '{name}' not in CAAgent"}
        return handler(inputs)

    def _check_gst(self, inputs: dict) -> dict:
        gstin = inputs.get("gstin")
        return {
            "gstin": gstin,
            "compliance_status": "partial",
            "returns": [
                {"type": "GSTR1", "status": "filed", "filed_date": "2024-11-11"},
                {"type": "GSTR3B", "status": "pending", "due_date": "2024-12-20"},
            ],
            "total_pending_returns": 1,
        }

    def _get_itr(self, inputs: dict) -> dict:
        return {
            "pan": inputs.get("pan"),
            "assessment_year": inputs.get("assessment_year"),
            "filing_status": "filed",
            "processing_status": "processed",
            "refund_amount": 15420.00,
        }

    def _calc_audit_risk(self, inputs: dict) -> dict:
        from datetime import datetime
        client_id = inputs.get("client_id") or inputs.get("tenant_id")
        fy = inputs.get("financial_year")
        if not fy:
            now = datetime.now()
            fy = f"{now.year - 1}-{str(now.year)[2:]}" if now.month < 4 else f"{now.year}-{str(now.year + 1)[2:]}"
        include_ais = inputs.get("include_ais_check", True)

        factors = [
            {"factor": "Late GST filing (2 returns pending)", "weight": 3, "section": "44AB"},
            {"factor": "Revenue growth > 25% YoY", "weight": 2, "section": "44AB(a)"},
            {"factor": "TDS short deduction noticed", "weight": 1.5, "section": "194C/194J"},
        ]
        if include_ais:
            factors.append({"factor": "AIS mismatch — reported vs actual income", "weight": 2, "section": "AIS/TIS"})

        total_weight = sum(f["weight"] for f in factors)
        max_weight = total_weight + 2  # headroom
        risk_score = round(min(10, (total_weight / max_weight) * 10), 1)
        risk_level = "high" if risk_score >= 7 else "medium" if risk_score >= 4 else "low"

        return {
            "client_id": client_id,
            "financial_year": fy,
            "risk_score": risk_score,
            "risk_level": risk_level,
            "audit_applicable": risk_score >= 5,
            "factors": factors,
            "recommendation": (
                "Immediate attention required — prepare audit documentation"
                if risk_level == "high"
                else "Monitor closely — address pending compliance items"
                if risk_level == "medium"
                else "Low risk — maintain current compliance standards"
            ),
        }

    def _get_calendar(self, inputs: dict) -> dict:
        from datetime import datetime, timedelta
        today = datetime.now()
        return {
            "total_deadlines": 3,
            "deadlines": [
                {"type": "GSTR3B", "due_date": (today + timedelta(days=5)).strftime("%Y-%m-%d"), "priority": "high"},
                {"type": "TDS_DEPOSIT", "due_date": (today + timedelta(days=12)).strftime("%Y-%m-%d"), "priority": "high"},
                {"type": "ADVANCE_TAX", "due_date": (today + timedelta(days=28)).strftime("%Y-%m-%d"), "priority": "medium"},
            ],
        }

    def _get_payment(self, inputs: dict) -> dict:
        return {
            "invoice_id": inputs.get("invoice_id"),
            "client_id": inputs.get("client_id"),
            "total_billed": 250000,
            "total_paid": 175000,
            "total_outstanding": 75000,
        }

    def _calc_advance_tax(self, inputs: dict) -> dict:
        income = inputs.get("estimated_income", 0)
        tds = inputs.get("tds_deducted", 0)
        fy = inputs.get("financial_year", "2024-25")
        # Basic slab tax estimate (individual, new regime)
        tax = max(0, income * 0.30 - 12500) if income > 1500000 else max(0, income * 0.20 - 10000)
        net_tax = max(0, tax - tds)
        return {
            "client_id": inputs.get("client_id"),
            "financial_year": fy,
            "estimated_income": income,
            "estimated_tax": round(tax, 2),
            "tds_deducted": tds,
            "net_advance_tax": round(net_tax, 2),
            "installments": [
                {"due_date": f"{fy[:4]}-06-15", "quarter": "Q1", "percentage": 15, "amount": round(net_tax * 0.15, 2)},
                {"due_date": f"{fy[:4]}-09-15", "quarter": "Q2", "percentage": 45, "amount": round(net_tax * 0.30, 2)},
                {"due_date": f"{fy[:4]}-12-15", "quarter": "Q3", "percentage": 75, "amount": round(net_tax * 0.30, 2)},
                {"due_date": f"{fy[:4]}-03-15", "quarter": "Q4", "percentage": 100, "amount": round(net_tax * 0.25, 2)},
            ],
            "note": "Estimates based on new tax regime slab. Verify with actual books.",
        }

    def _get_tds_summary(self, inputs: dict) -> dict:
        return {
            "pan": inputs.get("pan"),
            "financial_year": inputs.get("financial_year"),
            "quarter": inputs.get("quarter", "all"),
            "total_tds_deducted": 48500.00,
            "total_tds_deposited": 48500.00,
            "short_deduction": 0,
            "sections": [
                {"section": "194A", "description": "Interest other than securities", "tds_amount": 15000},
                {"section": "194C", "description": "Contractor payments",           "tds_amount": 22500},
                {"section": "194J", "description": "Professional fees",             "tds_amount": 11000},
            ],
        }

    def _record_expense(self, inputs: dict) -> dict:
        import uuid
        expense_id = f"EXP-{uuid.uuid4().hex[:8].upper()}"
        return {
            "success": True, "expense_id": expense_id,
            "case_id": inputs.get("case_id", "GENERAL"),
            "amount": inputs.get("amount"), "category": inputs.get("category", "other"),
            "recorded_at": __import__("datetime").datetime.now().isoformat(),
        }

    def _list_pending_invoices(self, inputs: dict) -> dict:
        return {
            "tenant_id": inputs.get("tenant_id"),
            "invoice_count": 2,
            "total_pending_amount": 70800.00,
            "invoices": [
                {"invoice_id": "INV-2024-045", "client": "M/s ABC Enterprises", "amount": 23600.00, "status": "overdue"},
                {"invoice_id": "INV-2024-051", "client": "XYZ Pvt Ltd",         "amount": 47200.00, "status": "pending"},
            ],
        }
