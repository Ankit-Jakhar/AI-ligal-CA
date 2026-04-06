# tools/compliance_tools.py
# Compliance module — GST, ITR, tax audit risk
# Most critical module for CA professionals

COMPLIANCE_TOOLS = [
    {
        "name": "check_gst_compliance",
        "description": (
            "Checks the GST compliance status of a client for a given financial year. "
            "Returns filing status, pending returns, and applicable late fees. "
            "Use when the user asks about GST returns, GSTR status, or compliance health."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "gstin": {
                    "type": "string",
                    "description": "Client's 15-digit GSTIN number"
                },
                "financial_year": {
                    "type": "string",
                    "description": "Financial year in format YYYY-YY, e.g. '2024-25'"
                },
                "return_type": {
                    "type": "string",
                    "enum": ["GSTR1", "GSTR3B", "GSTR9", "all"],
                    "description": "Specific return type to check. Defaults to all"
                }
            },
            "required": ["gstin"]
        }
    },
    {
        "name": "get_itr_status",
        "description": (
            "Retrieves the Income Tax Return filing status for a client. "
            "Checks acknowledgment, processing status, and refund if applicable. "
            "Use when the user asks about ITR filing or income tax return status."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "pan": {
                    "type": "string",
                    "description": "Client's 10-character PAN number"
                },
                "assessment_year": {
                    "type": "string",
                    "description": "Assessment year in format YYYY-YY, e.g. '2024-25'"
                }
            },
            "required": ["pan", "assessment_year"]
        }
    },
    {
        "name": "calculate_tax_audit_risk",
        "description": (
            "Performs a comprehensive tax audit risk assessment for a client "
            "based on 12 parameters including turnover thresholds, AIS mismatches, "
            "GST vs income tax discrepancies, and historical compliance record. "
            "Returns a risk score from 0-100 with detailed breakdown. "
            "This is a HIGH complexity operation — use only for detailed audit analysis."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "client_id": {
                    "type": "string",
                    "description": "Unique client identifier"
                },
                "financial_year": {
                    "type": "string",
                    "description": "Financial year to assess, e.g. '2024-25'"
                },
                "include_ais_check": {
                    "type": "boolean",
                    "description": "Whether to cross-check with Annual Information Statement. Defaults to true"
                }
            },
            "required": ["client_id"]
        }
    },
    {
        "name": "calculate_advance_tax",
        "description": (
            "Calculates advance tax liability for a client based on estimated income. "
            "Returns installment-wise breakdown (15 Jun, 15 Sep, 15 Dec, 15 Mar) "
            "under Section 208. Use when user asks about advance tax planning or quarterly dues."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "client_id":        {"type": "string",  "description": "Client identifier"},
                "estimated_income": {"type": "number",  "description": "Estimated gross income for the year in INR"},
                "financial_year":   {"type": "string",  "description": "Financial year e.g. '2024-25'"},
                "tds_deducted":     {"type": "number",  "description": "TDS already deducted at source (optional)"},
                "business_type":    {"type": "string",  "enum": ["individual", "firm", "company", "llp"], "description": "Type of assessee"},
            },
            "required": ["client_id", "estimated_income", "financial_year"],
        },
    },
    {
        "name": "get_tds_summary",
        "description": (
            "Returns TDS deduction summary for a client — amounts deducted, deposited, "
            "and any short deduction. Useful for 26AS reconciliation and TDS return filing."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "pan":              {"type": "string", "description": "Client PAN number"},
                "financial_year":   {"type": "string", "description": "Financial year e.g. '2024-25'"},
                "quarter":          {"type": "string", "enum": ["Q1", "Q2", "Q3", "Q4", "all"], "description": "Quarter to check. Defaults to all"},
            },
            "required": ["pan", "financial_year"],
        },
    },
    {
        "name": "get_compliance_calendar",
        "description": (
            "Returns upcoming compliance deadlines for a tenant — "
            "GST due dates, ITR filing dates, TDS deposit dates, and audit deadlines. "
            "Use when the user asks about upcoming due dates or compliance schedule."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "tenant_id": {
                    "type": "string",
                    "description": "Law firm identifier"
                },
                "days_ahead": {
                    "type": "integer",
                    "description": "How many days ahead to look. Defaults to 30"
                }
            },
            "required": ["tenant_id"]
        }
    }
]