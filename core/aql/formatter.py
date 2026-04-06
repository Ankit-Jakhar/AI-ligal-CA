# core/aql/formatter.py

# AQL Response Formatter
# Tool ka raw JSON output → human-readable response
# Zero LLM calls — pure template-based formatting
# Har tool ka apna formatter hai

import json
import logging
from typing import Any

logger = logging.getLogger(__name__)


class AQLFormatter:
    """
    Converts raw tool output into clean, readable text.
    
    Used by AQL fast-track path where specialist agent
    (which normally formats responses) is skipped.
    """

    def format(self, tool_name: str, params: dict, output: Any) -> str:
        """
        Tool output ko human-readable text mein convert karo.
        
        Args:
            tool_name: Which tool was called
            params: Parameters that were passed
            output: Raw tool output (dict, list, or string)
            
        Returns:
            Formatted human-readable string
        """
        # Tool-specific formatter dhundho
        formatter = getattr(self, f"_fmt_{tool_name}", None)

        if formatter:
            try:
                return formatter(params, output)
            except Exception as e:
                logger.warning(
                    f"[AQLFormatter] {tool_name} formatter failed: {e}"
                )
                return self._fmt_generic(tool_name, params, output)

        # Generic fallback
        return self._fmt_generic(tool_name, params, output)

    # ── Case Tools ──────────────────────────────────────

    def _fmt_get_case_details(self, params: dict, output: Any) -> str:
        if not isinstance(output, dict):
            return self._fmt_generic("get_case_details", params, output)

        lines = [f"Case Details — {output.get('case_id', params.get('case_id', 'N/A'))}"]
        lines.append("")

        field_map = {
            "client_name": "Client",
            "case_type": "Case Type",
            "title": "Title",
            "description": "Description",
            "status": "Status",
            "court": "Court",
            "filing_date": "Filing Date",
            "next_hearing": "Next Hearing",
            "assigned_advocate": "Assigned Advocate",
            "priority": "Priority",
        }

        for key, label in field_map.items():
            val = output.get(key)
            if val:
                lines.append(f"{label}: {val}")

        # Extra fields jo map mein nahi hain
        skip = set(field_map.keys()) | {"case_id"}
        for key, val in output.items():
            if key not in skip and val:
                label = key.replace("_", " ").title()
                lines.append(f"{label}: {val}")

        return "\n".join(lines)

    def _fmt_list_cases(self, params: dict, output: Any) -> str:
        # Handle both list and dict-with-cases-key format
        if isinstance(output, dict):
            cases_list = output.get("cases", [])
            if isinstance(cases_list, list):
                output = cases_list
            else:
                return self._fmt_generic("list_cases", params, output)
        if not isinstance(output, list):
            return self._fmt_generic("list_cases", params, output)

        if not output:
            status = params.get("status", "any")
            return f"No {status} cases found."

        status = params.get("status", "all")
        lines = [f"Found {len(output)} {status} case(s):", ""]

        for i, case in enumerate(output, 1):
            case_id = case.get("case_id", "N/A")
            title = case.get("title", case.get("client_name", "Untitled"))
            case_status = case.get("status", "—")
            next_hearing = case.get("next_hearing", "")

            line = f"{i}. {case_id} — {title} ({case_status})"
            if next_hearing:
                line += f" | Next hearing: {next_hearing}"
            lines.append(line)

        return "\n".join(lines)

    def _fmt_update_case_status(self, params: dict, output: Any) -> str:
        case_id = params.get("case_id", "N/A")
        new_status = params.get("new_status", "N/A")
        return f"Case {case_id} status updated to '{new_status}' successfully."

    # ── Billing Tools ───────────────────────────────────

    def _fmt_create_invoice(self, params: dict, output: Any) -> str:
        if not isinstance(output, dict):
            return self._fmt_generic("create_invoice", params, output)

        inv_id = output.get("invoice_id", "N/A")
        client = params.get("client_id", output.get("client_id", "N/A"))
        amount = output.get("total_amount", output.get("amount", params.get("amount", 0)))
        gst = output.get("gst_amount", "")
        desc = params.get("description", output.get("description", ""))

        lines = [f"Invoice created successfully."]
        lines.append("")
        lines.append(f"Invoice ID: {inv_id}")
        lines.append(f"Client: {client}")
        if desc:
            lines.append(f"Description: {desc}")
        lines.append(f"Total Amount: INR {amount:,.2f}" if isinstance(amount, (int, float)) else f"Total Amount: {amount}")
        if gst:
            lines.append(f"GST Amount: INR {gst:,.2f}" if isinstance(gst, (int, float)) else f"GST: {gst}")

        return "\n".join(lines)

    def _fmt_get_payment_status(self, params: dict, output: Any) -> str:
        if not isinstance(output, dict):
            return self._fmt_generic("get_payment_status", params, output)

        inv_id = params.get("invoice_id", output.get("invoice_id", "N/A"))
        status = output.get("status", output.get("payment_status", "N/A"))
        total = output.get("total_amount", output.get("amount", "N/A"))
        paid = output.get("paid_amount", "")
        pending = output.get("pending_amount", "")
        due = output.get("due_date", "")

        lines = [f"Payment Status for {inv_id}"]
        lines.append("")
        lines.append(f"Status: {status}")

        if isinstance(total, (int, float)):
            lines.append(f"Total Amount: INR {total:,.2f}")
        elif total != "N/A":
            lines.append(f"Total Amount: {total}")

        if paid:
            lines.append(f"Paid: INR {paid:,.2f}" if isinstance(paid, (int, float)) else f"Paid: {paid}")
        if pending:
            lines.append(f"Pending: INR {pending:,.2f}" if isinstance(pending, (int, float)) else f"Pending: {pending}")
        if due:
            lines.append(f"Due Date: {due}")

        return "\n".join(lines)

    def _fmt_list_pending_invoices(self, params: dict, output: Any) -> str:
        if not isinstance(output, list):
            # Might be a dict with a list inside
            if isinstance(output, dict):
                invoices = output.get("invoices", output.get("data", []))
                if isinstance(invoices, list):
                    output = invoices
                else:
                    return self._fmt_generic("list_pending_invoices", params, output)
            else:
                return self._fmt_generic("list_pending_invoices", params, output)

        if not output:
            return "No pending invoices found."

        total_amount = sum(
            inv.get("amount", inv.get("total_amount", 0))
            for inv in output
            if isinstance(inv.get("amount", inv.get("total_amount", 0)), (int, float))
        )

        lines = [f"Found {len(output)} pending invoice(s) — Total: INR {total_amount:,.2f}", ""]

        for inv in output:
            inv_id = inv.get("invoice_id", "N/A")
            client = inv.get("client", inv.get("client_name", "N/A"))
            amount = inv.get("amount", inv.get("total_amount", 0))
            due = inv.get("due_date", "")
            overdue = inv.get("days_overdue", inv.get("overdue_days", ""))

            line = f"• {inv_id} — {client} — INR {amount:,.2f}" if isinstance(amount, (int, float)) else f"• {inv_id} — {client} — {amount}"
            if due:
                line += f" (Due: {due})"
            if overdue and int(str(overdue)) > 0:
                line += f" — {overdue} days overdue"
            lines.append(line)

        return "\n".join(lines)

    def _fmt_record_expense(self, params: dict, output: Any) -> str:
        case_id = params.get("case_id", "N/A")
        amount = params.get("amount", 0)
        category = params.get("category", "N/A").replace("_", " ").title()

        amount_str = f"INR {amount:,.2f}" if isinstance(amount, (int, float)) else str(amount)
        return f"Expense recorded — {amount_str} for {category} against case {case_id}."

    # ── Compliance Tools ────────────────────────────────

    def _fmt_check_gst_compliance(self, params: dict, output: Any) -> str:
        if not isinstance(output, dict):
            return self._fmt_generic("check_gst_compliance", params, output)

        gstin = params.get("gstin", output.get("gstin", "N/A"))
        fy = params.get("financial_year", output.get("financial_year", ""))
        status = output.get("compliance_status", output.get("status", "N/A"))

        lines = [f"GST Compliance Status — {gstin}"]
        if fy:
            lines[0] += f" (FY {fy})"
        lines.append("")
        lines.append(f"Overall Status: {status}")

        # Pending returns
        pending = output.get("pending_returns", output.get("pending", []))
        if pending:
            if isinstance(pending, list):
                lines.append(f"Pending Returns: {', '.join(str(p) for p in pending)}")
            else:
                lines.append(f"Pending Returns: {pending}")

        # Filed returns
        filed = output.get("filed_returns", output.get("filed", []))
        if filed:
            if isinstance(filed, list):
                lines.append(f"Filed Returns: {', '.join(str(f) for f in filed)}")
            else:
                lines.append(f"Filed Returns: {filed}")

        # Late fees
        late_fee = output.get("late_fees", output.get("late_fee", ""))
        if late_fee:
            lines.append(f"Late Fees: INR {late_fee:,.2f}" if isinstance(late_fee, (int, float)) else f"Late Fees: {late_fee}")

        return "\n".join(lines)

    def _fmt_get_itr_status(self, params: dict, output: Any) -> str:
        if not isinstance(output, dict):
            return self._fmt_generic("get_itr_status", params, output)

        pan = params.get("pan", output.get("pan", "N/A"))
        ay = params.get("assessment_year", output.get("assessment_year", ""))
        status = output.get("filing_status", output.get("status", "N/A"))

        lines = [f"ITR Status — PAN {pan}"]
        if ay:
            lines[0] += f" (AY {ay})"
        lines.append("")
        lines.append(f"Filing Status: {status}")

        ack = output.get("acknowledgment_number", output.get("ack_no", ""))
        if ack:
            lines.append(f"Acknowledgment No: {ack}")

        refund = output.get("refund_status", output.get("refund", ""))
        if refund:
            lines.append(f"Refund: {refund}")

        return "\n".join(lines)

    def _fmt_calculate_tax_audit_risk(self, params: dict, output: Any) -> str:
        if not isinstance(output, dict):
            return self._fmt_generic("calculate_tax_audit_risk", params, output)

        client = params.get("client_id", "N/A")
        fy = params.get("financial_year", "")
        score = output.get("risk_score", output.get("score", "N/A"))
        level = output.get("risk_level", output.get("level", ""))

        lines = [f"Tax Audit Risk Assessment — {client}"]
        if fy:
            lines[0] += f" (FY {fy})"
        lines.append("")
        lines.append(f"Risk Score: {score}/100")
        if level:
            lines.append(f"Risk Level: {level}")

        factors = output.get("risk_factors", output.get("factors", []))
        if factors and isinstance(factors, list):
            lines.append("")
            lines.append("Key Risk Factors:")
            for factor in factors:
                if isinstance(factor, dict):
                    lines.append(f"• {factor.get('name', factor.get('factor', str(factor)))}")
                else:
                    lines.append(f"• {factor}")

        return "\n".join(lines)

    def _fmt_get_compliance_calendar(self, params: dict, output: Any) -> str:
        if not isinstance(output, list):
            if isinstance(output, dict):
                items = output.get("deadlines", output.get("calendar", output.get("data", [])))
                if isinstance(items, list):
                    output = items
                else:
                    return self._fmt_generic("get_compliance_calendar", params, output)
            else:
                return self._fmt_generic("get_compliance_calendar", params, output)

        days = params.get("days_ahead", 30)

        if not output:
            return f"No compliance deadlines in the next {days} days."

        lines = [f"Upcoming Compliance Deadlines (next {days} days):", ""]

        for item in output:
            date = item.get("due_date", item.get("date", "N/A"))
            desc = item.get("description", item.get("name", item.get("task", "N/A")))
            rtype = item.get("return_type", item.get("type", ""))

            line = f"• {date} — {desc}"
            if rtype:
                line += f" ({rtype})"
            lines.append(line)

        return "\n".join(lines)

    # ── Research Tools ──────────────────────────────────

    def _fmt_search_legal_precedent(self, params: dict, output: Any) -> str:
        if not isinstance(output, (list, dict)):
            return self._fmt_generic("search_legal_precedent", params, output)

        results = output if isinstance(output, list) else output.get("precedents", output.get("results", output.get("cases", [output])))
        query = params.get("query", "N/A")

        if not results:
            return f"No legal precedents found for: {query}"

        lines = [f"Legal Precedents — {query}", ""]

        for i, case in enumerate(results, 1):
            if isinstance(case, dict):
                name = case.get("case_name", case.get("title", case.get("name", "Untitled")))
                citation = case.get("citation", "")
                court = case.get("court", "")
                year = case.get("year", "")
                summary = case.get("summary", case.get("holding", ""))

                lines.append(f"{i}. {name}")
                if citation:
                    lines.append(f"   Citation: {citation}")
                if court:
                    lines.append(f"   Court: {court}")
                if year:
                    lines.append(f"   Year: {year}")
                if summary:
                    lines.append(f"   Summary: {summary}")
                lines.append("")
            else:
                lines.append(f"{i}. {case}")

        return "\n".join(lines).strip()

    def _fmt_get_statute_section(self, params: dict, output: Any) -> str:
        if not isinstance(output, dict):
            return self._fmt_generic("get_statute_section", params, output)

        act = params.get("act", "N/A").replace("_", " ").title()
        section = params.get("section", output.get("section", "N/A"))
        title = output.get("title", output.get("heading", ""))
        text = output.get("text", output.get("content", output.get("body", "")))
        interpretation = output.get("interpretation", output.get("notes", ""))

        lines = [f"Section {section} — {act}"]
        if title:
            lines.append(f"Title: {title}")
        lines.append("")
        if text:
            lines.append(text)
        if interpretation:
            lines.append("")
            lines.append(f"Interpretation: {interpretation}")

        return "\n".join(lines)

    def _fmt_analyze_document_with_file_id(self, params: dict, output: Any) -> str:
        if not isinstance(output, dict):
            return str(output) if output else "Document analysis complete."

        instruction = params.get("instruction", "Analysis")
        analysis = output.get("analysis", output.get("result", output.get("summary", "")))

        if analysis:
            return f"Document Analysis — {instruction}\n\n{analysis}"

        return self._fmt_generic("analyze_document_with_file_id", params, output)

    # ── Generic Fallback ────────────────────────────────

    def _fmt_generic(self, tool_name: str, params: dict, output: Any) -> str:
        """
        Koi specific formatter nahi mila — generic readable format.
        JSON dump se better hai.
        """
        tool_label = tool_name.replace("_", " ").title()

        if output is None:
            return f"{tool_label}: No data returned."

        if isinstance(output, str):
            return output

        if isinstance(output, dict):
            lines = [f"{tool_label} Result:", ""]
            for key, val in output.items():
                label = key.replace("_", " ").title()
                if isinstance(val, list):
                    lines.append(f"{label}: {len(val)} items")
                    for item in val[:5]:  # Max 5 items
                        lines.append(f"  • {item}")
                elif isinstance(val, dict):
                    lines.append(f"{label}:")
                    for k, v in val.items():
                        lines.append(f"  {k.replace('_', ' ').title()}: {v}")
                else:
                    lines.append(f"{label}: {val}")
            return "\n".join(lines)

        if isinstance(output, list):
            if not output:
                return f"{tool_label}: No records found."
            lines = [f"{tool_label} — {len(output)} result(s):", ""]
            for i, item in enumerate(output[:10], 1):  # Max 10
                if isinstance(item, dict):
                    summary = " | ".join(f"{k}: {v}" for k, v in list(item.items())[:4])
                    lines.append(f"{i}. {summary}")
                else:
                    lines.append(f"{i}. {item}")
            if len(output) > 10:
                lines.append(f"... and {len(output) - 10} more")
            return "\n".join(lines)

        return str(output)


# ── Singleton ───────────────────────────────────────────
aql_formatter = AQLFormatter()