from pydantic import BaseModel, Field
from typing import Any
from enum import Enum


# ── Enums ──────────────────────────────────────────────────────────────────
# Enum isliye ki sirf valid values hi accept ho — typo se bachao

class AgentLevel(str, Enum):
    """User ne kitna complex kaam maanga — teen levels"""
    LOW  = "low"    # simple: client add, status check
    MID  = "mid"    # medium: GST invoice, ITR download
    HIGH = "high"   # complex: audit risk, legal precedent research


class ModuleName(str, Enum):
    """10 SaaS modules — agent decide karega kaunsa relevant hai"""
    DASHBOARD  = "dashboard"
    CASES      = "case_management"
    CLIENTS    = "client_management"
    DOCUMENTS  = "document_management"
    BILLING    = "billing"
    COMPLIANCE = "compliance"
    RESEARCH   = "legal_research"
    TASKS      = "task_workflow"
    CALENDAR   = "court_calendar"
    TEAM       = "team_management"


class AgentName(str, Enum):
    """7 agents — response mein batayenge kaunsa agent kaam aaya"""
    PLANNER    = "planner"
    DATA       = "data"
    RESEARCH   = "research"
    AUTOMATION = "automation"
    VALIDATOR  = "validator"
    CA         = "ca"
    ADVOCATE   = "advocate"


# ── Incoming Request ───────────────────────────────────────────────────────
# PHP backend yeh bhejega hume

class ChatRequest(BaseModel):
    query: str = Field(
        ...,
        min_length=1,
        max_length=2000,
        description="User ka actual sawal ya instruction"
    )
    tenant_id: str = Field(
        ...,
        description="Kaun si law firm hai — multi-tenant isolation ke liye zaroori"
    )
    user_id: str = Field(
        ...,
        description="Firm ke andar kaun sa user — permissions check ke liye"
    )
    level: AgentLevel = Field(
        default=AgentLevel.MID,
        description="Query complexity level"
    )
    session_id: str | None = Field(
        default=None,
        description="Conversation history track karne ke liye — None matlab fresh chat"
    )


# ── Outgoing Response ──────────────────────────────────────────────────────
# Hum PHP backend ko yeh bhejenge — yahi final output schema hai

class AgentResponse(BaseModel):
    intent: str = Field(description="Claude ne kya samjha user ne maanga kya")
    module: ModuleName = Field(description="Kaunsa module relevant hai")
    agent_used: AgentName = Field(description="Pipeline mein kaunsa agent kaam aaya")
    actions: list[str] = Field(default=[], description="Kya kya kiya gaya")
    data_required: list[str] = Field(default=[], description="Kya kya data fetch kiya")
    execution_plan: list[str] = Field(default=[], description="Step by step kya hua")
    final_output: str = Field(description="User ko dikhane wala final jawab")
    confidence_score: float = Field(
        ...,
        ge=0.0,  # greater than or equal to 0
        le=1.0,  # less than or equal to 1
        description="Agent kitna confident hai — 0.0 se 1.0 ke beech"
    )
    metadata: dict[str, Any] = Field(
        default={},
        description="Extra info — token count, latency, debug data"
    )




## 3. `agents/base_agent.py`

# **Yeh file kya karti hai?**
# Yeh poore manual orchestration ka **dil** hai. Tool use loop yahan likha hai. Har agent — Planner, Data, Research, sab — isko inherit karenge. Loop ek baar likha, sab jagah kaam karega.

# **Tool use loop kya hota hai?**
# Claude sirf text generate nahi karta — woh tools bhi maang sakta hai. Jaise —
# ```
# Tum: "Case 123 ki details batao"
# Claude: "mujhe get_case_details tool chahiye"
# Tum: tool run karo, result Claude ko do
# Claude: result padh ke final jawab do