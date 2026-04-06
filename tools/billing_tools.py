# tools/billing_tools.py
# Billing module — GST invoicing, payments, expenses

BILLING_TOOLS = [
    {
        "name": "create_invoice",
        "description": (
            "Creates a new GST-compliant invoice for a client. "
            "Automatically calculates GST based on the provided rate. "
            "Use when the user wants to generate a bill or invoice for services rendered."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "client_id": {
                    "type": "string",
                    "description": "Unique client identifier"
                },
                "amount": {
                    "type": "number",
                    "description": "Base amount before GST in INR"
                },
                "description": {
                    "type": "string",
                    "description": "Service description, e.g. 'ITR Filing FY 2024-25'"
                },
                "gst_rate": {
                    "type": "number",
                    "enum": [0, 5, 12, 18, 28],
                    "description": "Applicable GST rate as percentage. Defaults to 18"
                },
                "due_date": {
                    "type": "string",
                    "description": "Payment due date in YYYY-MM-DD format"
                }
            },
            "required": ["client_id", "amount", "description"]
        }
    },
    {
        "name": "get_payment_status",
        "description": (
            "Retrieves the current payment status of a specific invoice. "
            "Returns paid amount, pending amount, and due date. "
            "Use when the user asks whether a payment has been received."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "invoice_id": {
                    "type": "string",
                    "description": "Unique invoice identifier, e.g. INV-2024-001"
                }
            },
            "required": ["invoice_id"]
        }
    },
    {
        "name": "list_pending_invoices",
        "description": (
            "Returns all unpaid or overdue invoices for a tenant. "
            "Use when the user wants to see outstanding payments "
            "or check which clients have not paid yet."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "tenant_id": {
                    "type": "string",
                    "description": "Law firm identifier for multi-tenant isolation"
                },
                "overdue_only": {
                    "type": "boolean",
                    "description": "If true, returns only overdue invoices past due date"
                }
            },
            "required": ["tenant_id"]
        }
    },
    {
        "name": "record_expense",
        "description": (
            "Records a business expense against a specific case or client. "
            "Use when the user wants to log court fees, travel costs, "
            "or any other billable or non-billable expense."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "case_id": {
                    "type": "string",
                    "description": "Case to associate this expense with"
                },
                "amount": {
                    "type": "number",
                    "description": "Expense amount in INR"
                },
                "category": {
                    "type": "string",
                    "enum": ["court_fees", "travel", "documentation", "consultation", "other"],
                    "description": "Type of expense"
                },
                "description": {
                    "type": "string",
                    "description": "Brief description of the expense"
                }
            },
            "required": ["case_id", "amount", "category"]
        }
    }
]