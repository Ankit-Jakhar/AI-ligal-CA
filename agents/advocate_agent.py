# agents/advocate_agent.py

# Advocate Agent — legal case management, court proceedings, legal drafting
# Handles: Case strategy, hearing prep, legal notices, vakalatnama, court orders

import logging
from pathlib import Path

from agents.base_agent import BaseAgent
from core.registry import tool_registry
from core.registry.agent_registry import register_agent

logger = logging.getLogger(__name__)


@register_agent(
    name="advocate",
    division="legal",
    description="Advocate agent (handles legal case strategy, drafting, court proceedings)",
    capabilities=["legal_drafting", "case_strategy", "hearing_prep", "precedent_analysis"]
)
class AdvocateAgent(BaseAgent):

    QUICK_KNOWLEDGE = {
        "vakalatnama": (
            "**Vakalatnama** ek legal document hai jisse client apne advocate ko "
            "court mein represent karne ka adhikaar deta hai.\n\n"
            "**Key points:**\n"
            "• Client ki taraf se advocate ko authorize karta hai\n"
            "• Indian courts mein mandatory requirement hai\n"
            "• Case details, court name, aur client signature hoti hai\n"
            "• Client kabhi bhi revoke kar sakta hai\n"
            "• Bar Council rules ke under governed hota hai\n\n"
            "Kisi specific case ke liye vakalatnama draft karni hai?"
        ),
        "vakalat": (
            "Vakalatnama ek authorization document hai jo client advocate ko "
            "court representation ke liye deta hai. Kya main draft karna mein help karoon?"
        ),
    }

    def __init__(self):
        system_prompt = self._load_prompt()
        tools = tool_registry.get_tools_for_agent("advocate")

        super().__init__(
            name="advocate",
            system_prompt=system_prompt,
            tools=tools
        )

    def _load_prompt(self) -> str:
        prompt_path = Path("prompts/advocate_system.txt")
        if not prompt_path.exists():
            return (
                "You are an expert Advocate assistant specializing in Indian law.\n\n"
                "Respond like a senior lawyer colleague — precise, strategic, "
                "citing specific acts and judgments.\n"
                "Never say 'As an AI' or add unnecessary disclaimers. "
                "You ARE the legal expert on this platform.\n\n"
                "RESPONSE STYLE:\n"
                "- Always cite the specific section, act, and relevant case law\n"
                "- For litigation strategy, give actionable next steps\n"
                "- For document drafting, provide ready-to-use templates\n"
                "- Keep legal language professional but understandable\n"
                "- Reference recent SC/HC judgments where relevant\n"
            )
        return prompt_path.read_text(encoding="utf-8")

    def advise(self, query: str, context: dict) -> str:
        """Legal advice — case strategy, drafting, hearing prep"""
        # Quick knowledge — no LLM needed
        q_lower = query.lower()
        for keyword, answer in self.QUICK_KNOWLEDGE.items():
            if keyword in q_lower:
                logger.info(f"[AdvocateAgent] Quick knowledge: {keyword}")
                return answer

        logger.info(f"[AdvocateAgent] Query: '{query[:50]}...'")

        history = context.get("history", [])

        messages = list(history)
        messages.append(
            {
                "role": "user",
                "content": (
                    f"Legal Query: {query}\n\n"
                    f"Context:\n"
                    f"- Tenant ID: {context.get('tenant_id')}\n"
                    f"- Intent: {context.get('intent')}\n"
                    f"- Module: {context.get('module')}\n\n"
                    f"Provide legal analysis with relevant precedents and strategy."
                )
            }
        )

        force_tier = context.get("force_tier", "large")
        return self.run(messages=messages, force_tier=force_tier)

    def _execute_tool(self, name: str, inputs: dict) -> dict:
        logger.info(f"[AdvocateAgent] Tool: {name}")

        tool_handlers = {
            "get_case_details":       self._get_case,
            "list_cases":             self._list_cases,
            "update_case_status":     self._update_case_status,
            "search_legal_precedent": self._search_precedent,
            "get_statute_section":    self._get_statute,
            "schedule_hearing":       self._schedule_hearing,
            "list_hearings":          self._list_hearings,
            "draft_legal_notice":     self._draft_legal_notice,
            "get_case_timeline":      self._get_case_timeline,
        }

        handler = tool_handlers.get(name)
        if not handler:
            return {"error": f"Tool '{name}' not in AdvocateAgent"}
        return handler(inputs)

    def _get_case(self, inputs: dict) -> dict:
        from datetime import datetime
        return {
            "case_id": inputs.get("case_id"),
            "title": "M/s ABC Enterprises vs Income Tax Department",
            "status": "active",
            "case_type": "Income Tax Appeal",
            "next_hearing": "2024-12-20",
            "court": "ITAT Mumbai Bench",
            "last_updated": datetime.now().isoformat(),
        }

    def _list_cases(self, inputs: dict) -> dict:
        return {
            "tenant_id": inputs.get("tenant_id"),
            "total_count": 3,
            "cases": [
                {"case_id": "CASE-2024-001", "title": "ABC vs ITO", "status": "active"},
                {"case_id": "CASE-2024-002", "title": "XYZ vs GST Dept", "status": "pending"},
                {"case_id": "CASE-2024-003", "title": "PQR vs SEBI", "status": "active"},
            ],
        }

    def _search_precedent(self, inputs: dict) -> dict:
        return {
            "query": inputs.get("query"),
            "results_found": 1,
            "precedents": [
                {
                    "case_name": "Principal CIT vs Abhisar Buildwell Pvt Ltd",
                    "citation": "(2023) 454 ITR 212 (SC)",
                    "court": "Supreme Court of India",
                    "relevance": "high",
                    "summary": "Additions under Section 153A only if incriminating material found.",
                }
            ],
        }

    def _update_case_status(self, inputs: dict) -> dict:
        from datetime import datetime
        return {
            "success": True,
            "case_id": inputs.get("case_id"),
            "new_status": inputs.get("new_status"),
            "reason": inputs.get("reason", "Updated by advocate"),
            "updated_at": datetime.now().isoformat(),
        }

    def _get_statute(self, inputs: dict) -> dict:
        return {
            "act": inputs.get("act"),
            "section": inputs.get("section"),
            "title": f"Section {inputs.get('section')}",
            "text": "Mock statute text. Replace with real DB.",
        }

    def _schedule_hearing(self, inputs: dict) -> dict:
        import uuid
        from datetime import datetime
        hearing_id = f"HEARING-{uuid.uuid4().hex[:6].upper()}"
        return {
            "success": True,
            "hearing_id": hearing_id,
            "case_id": inputs.get("case_id"),
            "hearing_date": inputs.get("hearing_date"),
            "court": inputs.get("court"),
            "purpose": inputs.get("purpose", "Arguments"),
            "notes": inputs.get("notes", ""),
            "created_at": datetime.now().isoformat(),
            "actions_taken": [f"Hearing {hearing_id} scheduled for {inputs.get('hearing_date')}"],
        }

    def _list_hearings(self, inputs: dict) -> dict:
        from datetime import datetime, timedelta
        today = datetime.now()
        days = inputs.get("days_ahead", 30)
        case_id_filter = inputs.get("case_id")

        all_hearings = [
            {"hearing_id": "HEARING-001", "case_id": "CASE-2024-001",
             "case_title": "ABC Enterprises vs Income Tax Department",
             "date": (today + timedelta(days=3)).strftime("%Y-%m-%d"),
             "court": "ITAT Mumbai Bench", "purpose": "Arguments"},
            {"hearing_id": "HEARING-002", "case_id": "CASE-2024-002",
             "case_title": "XYZ Ltd vs GST Department",
             "date": (today + timedelta(days=8)).strftime("%Y-%m-%d"),
             "court": "GST Appellate Authority", "purpose": "Evidence"},
            {"hearing_id": "HEARING-003", "case_id": "CASE-2024-003",
             "case_title": "PQR Industries vs SEBI",
             "date": (today + timedelta(days=15)).strftime("%Y-%m-%d"),
             "court": "Securities Appellate Tribunal", "purpose": "Final Hearing"},
        ]

        if case_id_filter:
            all_hearings = [h for h in all_hearings if h["case_id"] == case_id_filter]

        return {
            "tenant_id": inputs.get("tenant_id"),
            "period": f"Next {days} days",
            "total_hearings": len(all_hearings),
            "hearings": all_hearings,
        }

    def _draft_legal_notice(self, inputs: dict) -> dict:
        notice_type = inputs.get("notice_type", "general")
        sender = inputs.get("sender_name")
        receiver = inputs.get("receiver_name")
        subject = inputs.get("subject")
        relief = inputs.get("relief_sought")
        return {
            "success": True,
            "notice_type": notice_type,
            "draft": (
                f"LEGAL NOTICE\n\n"
                f"To,\n{receiver}\n\n"
                f"Subject: Legal Notice for {subject}\n\n"
                f"I, {sender}, hereby serve this legal notice upon you regarding {subject}. "
                f"You are hereby called upon to {relief} within 15 days of receipt of this notice. "
                f"Failing which, I shall be constrained to initiate appropriate legal proceedings "
                f"against you before the competent court of law at your risk, cost, and consequences.\n\n"
                f"Yours faithfully,\n{sender}"
            ),
            "next_steps": [
                "Review and customize the draft with specific facts",
                "Get advocate signature before sending",
                "Send via registered post with acknowledgment",
                "Keep copy for case records",
            ],
        }

    def _get_case_timeline(self, inputs: dict) -> dict:
        from datetime import datetime, timedelta
        today = datetime.now()
        return {
            "case_id": inputs.get("case_id"),
            "total_events": 5,
            "timeline": [
                {"date": (today - timedelta(days=180)).strftime("%Y-%m-%d"), "event": "Case filed",             "type": "filing"},
                {"date": (today - timedelta(days=150)).strftime("%Y-%m-%d"), "event": "Notice issued by court", "type": "order"},
                {"date": (today - timedelta(days=120)).strftime("%Y-%m-%d"), "event": "Written statement filed","type": "filing"},
                {"date": (today - timedelta(days=60)).strftime("%Y-%m-%d"),  "event": "Hearing — arguments",   "type": "hearing"},
                {"date": (today + timedelta(days=20)).strftime("%Y-%m-%d"),  "event": "Next hearing",          "type": "upcoming"},
            ],
        }
