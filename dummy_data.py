# dummy_data.py
# Test data for LegalMind AI dashboard
# Yeh data development mein use hoga — production mein MySQL se aayega

from datetime import datetime, timedelta
import random

# ── Tenants (Law Firms) ────────────────────────────────
TENANTS = [
    {"tenant_id": "TENANT-001", "name": "Sharma & Associates", "type": "CA Firm", "city": "Mumbai"},
    {"tenant_id": "TENANT-002", "name": "Mehta Legal Partners", "type": "Advocate Firm", "city": "Delhi"},
    {"tenant_id": "TENANT-003", "name": "Gupta Tax Consultants", "type": "CA Firm", "city": "Bangalore"},
]

# ── Users ───────────────────────────────────────────────
USERS = [
    {"user_id": "USER-001", "name": "Rajesh Sharma", "role": "Senior Partner", "tenant_id": "TENANT-001"},
    {"user_id": "USER-002", "name": "Priya Mehta", "role": "Advocate", "tenant_id": "TENANT-002"},
    {"user_id": "USER-003", "name": "Amit Gupta", "role": "CA", "tenant_id": "TENANT-003"},
    {"user_id": "USER-004", "name": "Sneha Patel", "role": "Junior Associate", "tenant_id": "TENANT-001"},
]

# ── Clients ─────────────────────────────────────────────
CLIENTS = [
    {
        "client_id": "CLIENT-001", "name": "M/s ABC Enterprises", "type": "Company",
        "pan": "AABCA1234B", "gstin": "27AABCA1234B1Z5", "tenant_id": "TENANT-001",
        "email": "abc@enterprise.com", "phone": "+91 98765 43210", "status": "Active"
    },
    {
        "client_id": "CLIENT-002", "name": "Ramesh Kumar", "type": "Individual",
        "pan": "BHRPK5678C", "gstin": None, "tenant_id": "TENANT-001",
        "email": "ramesh@gmail.com", "phone": "+91 98765 11111", "status": "Active"
    },
    {
        "client_id": "CLIENT-003", "name": "XYZ Ltd", "type": "Company",
        "pan": "AABCX9876D", "gstin": "07AABCX9876D1Z3", "tenant_id": "TENANT-002",
        "email": "info@xyzltd.com", "phone": "+91 11 2345 6789", "status": "Active"
    },
    {
        "client_id": "CLIENT-004", "name": "PQR Industries Pvt Ltd", "type": "Company",
        "pan": "AABCP4321E", "gstin": "29AABCP4321E1Z1", "tenant_id": "TENANT-003",
        "email": "cfo@pqrindustries.com", "phone": "+91 80 4567 8901", "status": "Active"
    },
    {
        "client_id": "CLIENT-005", "name": "Sunita Devi", "type": "Individual",
        "pan": "CVRPS2345F", "gstin": None, "tenant_id": "TENANT-002",
        "email": "sunita.devi@yahoo.com", "phone": "+91 99887 76655", "status": "Inactive"
    },
]

# ── Cases ───────────────────────────────────────────────
CASES = [
    {
        "case_id": "CASE-2024-001", "title": "ABC Enterprises vs Income Tax Department",
        "client_id": "CLIENT-001", "client_name": "M/s ABC Enterprises",
        "status": "active", "case_type": "Income Tax Appeal",
        "assigned_advocate": "Adv. Rajesh Sharma", "filing_date": "2024-03-15",
        "next_hearing": "2025-04-20", "court": "ITAT Mumbai Bench",
        "description": "Appeal against disallowance under Section 37(1) for AY 2022-23",
        "tenant_id": "TENANT-001"
    },
    {
        "case_id": "CASE-2024-002", "title": "XYZ Ltd vs GST Department",
        "client_id": "CLIENT-003", "client_name": "XYZ Ltd",
        "status": "pending", "case_type": "GST Dispute",
        "assigned_advocate": "Adv. Priya Mehta", "filing_date": "2024-06-10",
        "next_hearing": "2025-04-28", "court": "GST Appellate Tribunal Delhi",
        "description": "Challenge to ITC reversal demand of ₹45 Lakhs under Rule 42",
        "tenant_id": "TENANT-002"
    },
    {
        "case_id": "CASE-2024-003", "title": "PQR Industries vs SEBI",
        "client_id": "CLIENT-004", "client_name": "PQR Industries Pvt Ltd",
        "status": "active", "case_type": "Securities Appeal",
        "assigned_advocate": "Adv. Amit Gupta", "filing_date": "2024-09-01",
        "next_hearing": "2025-05-05", "court": "SAT Mumbai",
        "description": "Appeal against penalty order for delayed disclosure under LODR Regulations",
        "tenant_id": "TENANT-003"
    },
    {
        "case_id": "CASE-2024-004", "title": "Ramesh Kumar vs ITO Ward 5(2)",
        "client_id": "CLIENT-002", "client_name": "Ramesh Kumar",
        "status": "active", "case_type": "Income Tax Reassessment",
        "assigned_advocate": "Adv. Sneha Patel", "filing_date": "2024-11-20",
        "next_hearing": "2025-06-15", "court": "CIT(A) Mumbai",
        "description": "Challenge to Section 148 notice for AY 2019-20 beyond time limit",
        "tenant_id": "TENANT-001"
    },
    {
        "case_id": "CASE-2025-001", "title": "Sunita Devi vs Municipal Corporation",
        "client_id": "CLIENT-005", "client_name": "Sunita Devi",
        "status": "closed", "case_type": "Property Dispute",
        "assigned_advocate": "Adv. Priya Mehta", "filing_date": "2023-07-12",
        "next_hearing": None, "court": "District Court Delhi",
        "description": "Property tax assessment challenge — settled via mediation",
        "tenant_id": "TENANT-002"
    },
]

# ── Invoices ────────────────────────────────────────────
INVOICES = [
    {
        "invoice_id": "INV-202503-A1B2C3", "client_id": "CLIENT-001",
        "client_name": "M/s ABC Enterprises", "description": "Legal consultation — ITAT appeal",
        "base_amount": 50000, "gst_rate": 18, "gst_amount": 9000,
        "total_amount": 59000, "status": "paid", "due_date": "2025-03-15",
        "paid_date": "2025-03-10", "tenant_id": "TENANT-001"
    },
    {
        "invoice_id": "INV-202503-D4E5F6", "client_id": "CLIENT-003",
        "client_name": "XYZ Ltd", "description": "GST dispute representation — Q4",
        "base_amount": 100000, "gst_rate": 18, "gst_amount": 18000,
        "total_amount": 118000, "status": "pending", "due_date": "2025-04-10",
        "paid_date": None, "tenant_id": "TENANT-002"
    },
    {
        "invoice_id": "INV-202502-G7H8I9", "client_id": "CLIENT-002",
        "client_name": "Ramesh Kumar", "description": "ITR filing assistance AY 2024-25",
        "base_amount": 15000, "gst_rate": 18, "gst_amount": 2700,
        "total_amount": 17700, "status": "overdue", "due_date": "2025-02-28",
        "paid_date": None, "tenant_id": "TENANT-001"
    },
    {
        "invoice_id": "INV-202503-J1K2L3", "client_id": "CLIENT-004",
        "client_name": "PQR Industries Pvt Ltd", "description": "SEBI appeal — hearing preparation",
        "base_amount": 200000, "gst_rate": 18, "gst_amount": 36000,
        "total_amount": 236000, "status": "pending", "due_date": "2025-04-30",
        "paid_date": None, "tenant_id": "TENANT-003"
    },
]

# ── Compliance Data ─────────────────────────────────────
COMPLIANCE_RECORDS = [
    {
        "client_id": "CLIENT-001", "gstin": "27AABCA1234B1Z5",
        "financial_year": "2024-25",
        "gst_returns": [
            {"type": "GSTR1", "month": "Jan 2025", "status": "filed", "date": "2025-02-11"},
            {"type": "GSTR1", "month": "Feb 2025", "status": "filed", "date": "2025-03-10"},
            {"type": "GSTR1", "month": "Mar 2025", "status": "pending", "date": None},
            {"type": "GSTR3B", "month": "Jan 2025", "status": "filed", "date": "2025-02-20"},
            {"type": "GSTR3B", "month": "Feb 2025", "status": "filed", "date": "2025-03-18"},
            {"type": "GSTR3B", "month": "Mar 2025", "status": "pending", "date": None},
        ],
        "overall_status": "compliant",
        "pending_returns": 2,
        "late_fees": 0
    },
    {
        "client_id": "CLIENT-003", "gstin": "07AABCX9876D1Z3",
        "financial_year": "2024-25",
        "gst_returns": [
            {"type": "GSTR1", "month": "Jan 2025", "status": "filed", "date": "2025-02-12"},
            {"type": "GSTR1", "month": "Feb 2025", "status": "late", "date": "2025-03-25"},
            {"type": "GSTR3B", "month": "Jan 2025", "status": "filed", "date": "2025-02-20"},
            {"type": "GSTR3B", "month": "Feb 2025", "status": "late", "date": "2025-03-22"},
        ],
        "overall_status": "at_risk",
        "pending_returns": 0,
        "late_fees": 2500
    },
]

# ── Compliance Calendar ─────────────────────────────────
COMPLIANCE_DEADLINES = [
    {"date": "2025-04-07", "type": "TDS", "description": "TDS deposit for March 2025", "status": "upcoming"},
    {"date": "2025-04-11", "type": "GSTR1", "description": "GSTR-1 filing for March 2025", "status": "upcoming"},
    {"date": "2025-04-20", "type": "GSTR3B", "description": "GSTR-3B filing for March 2025", "status": "upcoming"},
    {"date": "2025-04-30", "type": "ITR", "description": "TDS Return (Form 24Q) — Q4 FY2024-25", "status": "upcoming"},
    {"date": "2025-05-15", "type": "PF", "description": "PF/ESI deposit for April 2025", "status": "upcoming"},
    {"date": "2025-07-31", "type": "ITR", "description": "ITR filing deadline — non-audit cases", "status": "upcoming"},
    {"date": "2025-09-30", "type": "Audit", "description": "Tax audit report due — Section 44AB", "status": "upcoming"},
    {"date": "2025-10-31", "type": "ITR", "description": "ITR filing deadline — audit cases", "status": "upcoming"},
]

# ── Sample Queries for Testing ──────────────────────────
SAMPLE_QUERIES = [
    # Data Agent queries — Cases
    {"query": "Show me all active cases", "level": "low", "category": "Cases", "agent": "data"},
    {"query": "Get details of case CASE-2024-001", "level": "low", "category": "Cases", "agent": "data"},
    {"query": "List all pending cases", "level": "low", "category": "Cases", "agent": "data"},
    {"query": "Show cases assigned to Adv. Rajesh Sharma", "level": "low", "category": "Cases", "agent": "data"},

    # Data Agent + Automation queries — Billing
    {"query": "List all pending invoices for TENANT-001", "level": "low", "category": "Billing", "agent": "data"},
    {"query": "What is the payment status of invoice INV-202502-G7H8I9?", "level": "low", "category": "Billing", "agent": "data"},
    {"query": "Create an invoice for CLIENT-001 for ₹75,000 for ITR filing services", "level": "mid", "category": "Billing", "agent": "automation"},
    {"query": "Record an expense of ₹5,000 for court fees against CASE-2024-001", "level": "mid", "category": "Billing", "agent": "automation"},

    # CA Agent queries — Compliance
    {"query": "Check GST compliance for GSTIN 27AABCA1234B1Z5", "level": "mid", "category": "Compliance", "agent": "ca"},
    {"query": "Get ITR status for PAN BHRPK5678C for AY 2024-25", "level": "mid", "category": "Compliance", "agent": "ca"},
    {"query": "Show compliance calendar for next 60 days", "level": "mid", "category": "Compliance", "agent": "ca"},
    {"query": "Calculate tax audit risk for CLIENT-001 for FY 2024-25", "level": "mid", "category": "Compliance", "agent": "ca"},
    {"query": "Get TDS summary for PAN AABCA1234B for FY 2024-25", "level": "mid", "category": "Compliance", "agent": "ca"},
    {"query": "Calculate advance tax for CLIENT-001 with estimated income ₹25,00,000", "level": "mid", "category": "Compliance", "agent": "ca"},

    # Research Agent queries
    {"query": "Find Supreme Court precedents on Section 148 reassessment notice validity after 2020", "level": "high", "category": "Research", "agent": "research"},
    {"query": "What does Section 80C of Income Tax Act say about deductions?", "level": "high", "category": "Research", "agent": "research"},
    {"query": "Search for ITAT judgments on disallowance under Section 37(1) for business expenses", "level": "high", "category": "Research", "agent": "research"},
    {"query": "Analyze GST ITC reversal rules under Rule 42 and 43", "level": "high", "category": "Research", "agent": "research"},

    # Advocate Agent queries — Legal Strategy
    {"query": "Draft a legal notice for recovery of ₹5,00,000 from M/s XYZ Ltd", "level": "high", "category": "Legal", "agent": "advocate"},
    {"query": "What is the strategy for appeal in ITAT Mumbai for Section 37(1) disallowance?", "level": "high", "category": "Legal", "agent": "advocate"},
    {"query": "Prepare hearing notes for case CASE-2024-001 next hearing", "level": "high", "category": "Legal", "agent": "advocate"},
    {"query": "What are the limitation periods for filing appeal under Income Tax Act?", "level": "high", "category": "Legal", "agent": "advocate"},
]

# ── Audit Risk Sample Data ──────────────────────────────
AUDIT_RISK_SAMPLES = [
    {
        "client_id": "CLIENT-001", "client_name": "M/s ABC Enterprises",
        "financial_year": "2024-25", "risk_score": 42,
        "risk_level": "medium",
        "factors": [
            {"parameter": "Turnover Threshold", "score": 8, "max": 10, "detail": "Turnover ₹2.1 Cr — above 44AB threshold"},
            {"parameter": "AIS Mismatch", "score": 3, "max": 10, "detail": "Minor mismatch in interest income"},
            {"parameter": "GST vs IT Discrepancy", "score": 7, "max": 10, "detail": "₹4.5L difference in reported turnover"},
            {"parameter": "Cash Transactions", "score": 5, "max": 10, "detail": "Cash receipts 12% of turnover"},
            {"parameter": "Previous Year Scrutiny", "score": 0, "max": 10, "detail": "No prior scrutiny history"},
        ]
    },
    {
        "client_id": "CLIENT-004", "client_name": "PQR Industries Pvt Ltd",
        "financial_year": "2024-25", "risk_score": 71,
        "risk_level": "high",
        "factors": [
            {"parameter": "Turnover Threshold", "score": 10, "max": 10, "detail": "Turnover ₹15 Cr — mandatory audit"},
            {"parameter": "AIS Mismatch", "score": 8, "max": 10, "detail": "Significant TDS mismatch ₹12L"},
            {"parameter": "GST vs IT Discrepancy", "score": 9, "max": 10, "detail": "₹28L turnover discrepancy"},
            {"parameter": "Related Party Transactions", "score": 7, "max": 10, "detail": "Multiple RPTs above threshold"},
            {"parameter": "Previous Year Scrutiny", "score": 5, "max": 10, "detail": "Scrutiny in AY 2023-24"},
        ]
    },
]
