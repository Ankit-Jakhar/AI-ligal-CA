# tools/research_tools.py

# Legal Research module ke tool definitions
# Files API use karega — RAG nahi
# Documents ek baar upload, file_id se refer karo

# tools/research_tools.py
# Legal Research module — uses Anthropic Files API, NOT RAG
# Documents uploaded once → referenced by file_id in every request
# Kyun Files API? Chunking se legal context toot jaata hai — Files API
# poora document ek saath Claude ko deta hai

# tools/research_tools.py

# Legal Research module ke tool definitions
# Web Search — Anthropic built-in tool — koi extra API nahi
# Files API — document reuse ke liye
# Cost: web search $10/1000 searches = ₹0.94 per search

RESEARCH_TOOLS = [

    # ── Internal Legal Search ────────────────────────────
    {
        "name": "search_legal_precedent",
        "description": (
            "Searches uploaded legal documents and case law database "
            "for relevant Indian legal precedents and judgments. "
            "ALWAYS use this tool first before web_search. "
            "Use when the user asks about case laws, judgments, "
            "or legal precedents on a specific matter."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": (
                        "Legal question to research, e.g. "
                        "'Section 148 reassessment notice validity' "
                        "or 'GST ITC reversal on exempt supplies'"
                    )
                },
                "jurisdiction": {
                    "type": "string",
                    "enum": ["supreme_court", "high_court", "itat", "cestat", "all"],
                    "description": "Court or tribunal jurisdiction to search"
                },
                "year_from": {
                    "type": "integer",
                    "description": "Filter cases from this year onwards e.g. 2018"
                }
            },
            "required": ["query"]
        }
    },

    # ── Files API Document Analysis ──────────────────────
    {
        "name": "analyze_document_with_file_id",
        "description": (
            "Analyzes a previously uploaded legal document using "
            "Anthropic Files API file_id. Full document is sent to "
            "Claude context — no chunking, complete analysis. "
            "Use when user wants to analyze a specific uploaded "
            "document such as court order, legal notice, or agreement."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "file_id": {
                    "type": "string",
                    "description": "Anthropic Files API identifier e.g. 'file_abc123'"
                },
                "instruction": {
                    "type": "string",
                    "description": (
                        "What to do with the document e.g. "
                        "'summarize key obligations' or "
                        "'identify risks in this agreement'"
                    )
                }
            },
            "required": ["file_id", "instruction"]
        }
    },

    # ── Statute Section Lookup ───────────────────────────
    {
        "name": "get_statute_section",
        "description": (
            "Retrieves text and interpretation of a specific section "
            "from Indian tax or corporate law statutes. "
            "Covers Income Tax Act, GST Act, Companies Act, and FEMA. "
            "If section not found internally, fall back to web_search."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "act": {
                    "type": "string",
                    "enum": [
                        "income_tax_act",
                        "gst_act",
                        "companies_act",
                        "fema"
                    ],
                    "description": "The statute to look up"
                },
                "section": {
                    "type": "string",
                    "description": "Section number e.g. '148', '80C', '194A'"
                }
            },
            "required": ["act", "section"]
        }
    }
]

# ---

# Ab poora tool flow clear hai —
# ```
# PHP query aati hai
#       ↓
# Claude tool maangta hai — jaise get_case_details
#       ↓
# tool_registry se tool milta hai
#       ↓
# base_agent ka loop execute karta hai
#       ↓
# result Claude ko wapas
#       ↓
# Claude final jawab deta hai