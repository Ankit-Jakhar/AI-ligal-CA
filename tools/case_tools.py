# tools/case_tools.py

# Case Management module ke tool definitions
# Yeh JSON schemas hain — Claude inhe padhke decide karta hai
# ki kaunsa tool kab call karna hai aur kya input dena hai

CASE_TOOLS = [
    {
        "name": "get_case_details",
        "description": (
            "Retrieves complete details of a specific legal case including "
            "client name, current status, hearing dates, assigned advocate, "
            "and full case history. Use when the user references a specific case ID "
            "or asks for details about a particular case."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "case_id": {
                    "type": "string",
                    "description": "Unique case identifier, e.g. CASE-2024-001"
                }
            },
            "required": ["case_id"]
        }
    },
    {
        "name": "list_cases",
        "description": (
            "Returns a filtered list of legal cases for a specific tenant. "
            "Use when the user asks to see all cases, pending cases, "
            "or wants an overview of active matters."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "tenant_id": {
                    "type": "string",
                    "description": "Law firm identifier for multi-tenant isolation"
                },
                "status": {
                    "type": "string",
                    "enum": ["active", "pending", "closed", "all"],
                    "description": "Filter by case status. Defaults to 'all'"
                },
                "limit": {
                    "type": "integer",
                    "description": "Maximum number of cases to return. Defaults to 10"
                }
            },
            "required": ["tenant_id"]
        }
    },
    {
        "name": "update_case_status",
        "description": (
            "Updates the status of an existing legal case. "
            "Use when the user wants to close a case, reopen it, "
            "or change its current status."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "case_id": {
                    "type": "string",
                    "description": "Unique case identifier"
                },
                "new_status": {
                    "type": "string",
                    "enum": ["active", "pending", "closed"],
                    "description": "The new status to set"
                },
                "reason": {
                    "type": "string",
                    "description": "Reason for status change, recorded in audit trail"
                }
            },
            "required": ["case_id", "new_status"]
        }
    }
]