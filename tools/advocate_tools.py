# tools/advocate_tools.py
# Advocate-specific tools — court management, legal drafting, hearings

ADVOCATE_TOOLS = [
    {
        "name": "schedule_hearing",
        "description": (
            "Schedules a new court hearing for a case. "
            "Use when the user wants to add a hearing date, set a court appearance, "
            "or plan an upcoming hearing for a case."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "case_id":      {"type": "string", "description": "Case to schedule hearing for"},
                "hearing_date": {"type": "string", "description": "Hearing date in YYYY-MM-DD format"},
                "court":        {"type": "string", "description": "Court name and bench"},
                "purpose":      {"type": "string", "description": "Purpose: arguments, evidence, final hearing, etc."},
                "notes":        {"type": "string", "description": "Any preparation notes"},
            },
            "required": ["case_id", "hearing_date", "court"],
        },
    },
    {
        "name": "list_hearings",
        "description": (
            "Returns upcoming court hearings for all cases of a tenant. "
            "Use when the user asks about court schedule, upcoming appearances, "
            "or hearing calendar."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "tenant_id":  {"type": "string", "description": "Law firm identifier"},
                "days_ahead": {"type": "integer", "description": "Look-ahead window in days. Default 30"},
                "case_id":    {"type": "string", "description": "Filter by specific case (optional)"},
            },
            "required": ["tenant_id"],
        },
    },
    {
        "name": "draft_legal_notice",
        "description": (
            "Generates a structured legal notice draft based on the provided details. "
            "Use when the user wants to send a legal notice for breach of contract, "
            "recovery of dues, property disputes, or any legal demand."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "notice_type":  {"type": "string", "enum": ["breach_of_contract", "recovery_of_dues", "property_dispute", "defamation", "employment", "general"], "description": "Type of legal notice"},
                "sender_name":  {"type": "string", "description": "Name of sender / client"},
                "receiver_name":{"type": "string", "description": "Name of recipient"},
                "subject":      {"type": "string", "description": "Brief subject of the dispute"},
                "relief_sought":{"type": "string", "description": "What relief or action is demanded"},
                "case_id":      {"type": "string", "description": "Associated case ID (optional)"},
            },
            "required": ["notice_type", "sender_name", "receiver_name", "subject", "relief_sought"],
        },
    },
    {
        "name": "get_case_timeline",
        "description": (
            "Returns the complete timeline of events for a case — filings, hearings, orders, "
            "and key dates. Use when the user wants case history or a chronological summary."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "case_id": {"type": "string", "description": "Case identifier"},
            },
            "required": ["case_id"],
        },
    },
]
