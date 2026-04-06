# agents/orchestrator.py

# Orchestrator — poore 5-agent pipeline ka director
# Yeh file sab agents ko connect karti hai
# Ek query andar aati hai, structured response bahar jaata hai

import logging
import time
import json
from typing import Any

from agents.schemas import ChatRequest, AgentResponse, AgentLevel, ModuleName, AgentName
from core.a2a import agent_bus
from core.memory import hot_memory
from core.toon import compress, is_tabular
from core.aql import aql_parser
from core.aql.formatter import aql_formatter
from core.registry.agent_registry import get_registered_agents
from core.llm_router.router import token_tracker

logger = logging.getLogger(__name__)




class Orchestrator:
    SIMPLE_PATTERNS = [
        # Greetings
        "hi", "hello", "hey", "hii", "hiii", "namaste",
        "good morning", "good afternoon", "good evening",
        # Small talk
        "how are you", "how r u", "what's up", "whats up",
        "kaise ho", "kya haal", "sab theek",
        # Thanks
        "thanks", "thank you", "thankyou", "shukriya", "dhanyavaad",
        # Goodbye
        "bye", "goodbye", "good night", "see you", "alvida",
        # Help / Identity
        "help", "what can you do", "who are you", "who r u",
        "kya kar sakte ho", "what is legalmind", "what is this",
        "kya hai ye", "kaun ho tum", "aap kaun ho",
        # Filler
        "ok", "okay", "got it", "accha", "theek hai", "hmm", "haan", "ji",
    ]

    # Natural, context-aware responses for simple queries
    SIMPLE_RESPONSES: dict[str, str] = {
        # Greetings
        "hi":             "Hello! How can I help you today?",
        "hello":          "Hello! What can I assist you with?",
        "hey":            "Hey! What do you need help with?",
        "hii":            "Hi there! How can I help?",
        "hiii":           "Hi! What's on your mind?",
        "namaste":        "Namaste! Aaj kya kaam karna hai?",
        # Morning / time-of-day
        "good morning":   "Good morning! What would you like to work on today?",
        "good afternoon": "Good afternoon! How can I assist you?",
        "good evening":   "Good evening! What do you need help with?",
        # Small talk
        "how are you":    "Doing well, thanks for asking! What can I help you with?",
        "how r u":        "All good! What do you need?",
        "what's up":      "Nothing much — ready to help! What do you need?",
        "whats up":       "Ready to help! What's on your mind?",
        "kaise ho":       "Bilkul theek hoon! Batao, kya kaam hai?",
        "kya haal":       "Sab theek hai! Aaj kya karna hai?",
        "sab theek":      "Haan, sab theek! Aur batao?",
        # Thanks
        "thanks":         "You're welcome! Anything else?",
        "thank you":      "Happy to help! Is there anything else you need?",
        "thankyou":       "Glad I could help! What else do you need?",
        "shukriya":       "Koi baat nahi! Aur kuch chahiye?",
        "dhanyavaad":     "Khushi hui! Kuch aur kaam ho toh batao.",
        # Goodbye
        "bye":            "Take care! Have a productive day.",
        "goodbye":        "Goodbye! Let me know if you need anything.",
        "good night":     "Good night! See you tomorrow.",
        "see you":        "See you! Have a great day.",
        "alvida":         "Alvida! Kuch kaam ho toh zaroor poochho.",
        # OK / filler
        "ok":             "Got it! Let me know if you need anything.",
        "okay":           "Sure! Let me know if there's anything else.",
        "got it":         "Great! Is there anything else you need?",
        "accha":          "Theek hai! Aur kuch?",
        "theek hai":      "Bilkul! Kuch aur chahiye?",
        "hmm":            "Take your time — I'm here when you're ready.",
        "haan":           "Haan! Kuch aur kaam hai?",
        "ji":             "Ji! Batao, kya karna hai?",
        # Help
        "help": (
            "I can help you with:\n"
            "• **Cases** — view, search, update case details\n"
            "• **Billing** — create invoices, check payments\n"
            "• **Compliance** — GST, ITR, TDS deadlines\n"
            "• **Legal Research** — precedents, statute sections\n"
            "What would you like to do?"
        ),
        "what can you do": (
            "I'm your AI assistant for CA and legal work. I can:\n"
            "• Manage cases and hearings\n"
            "• Create and track invoices\n"
            "• Check compliance status and deadlines\n"
            "• Research legal precedents\n"
            "Just ask me anything!"
        ),
        "who are you": (
            "I'm your AI assistant for CA and legal work — "
            "think of me as a trained colleague who knows your cases, "
            "billing, and compliance deadlines. How can I help?"
        ),
        "who r u":        "I'm your legal and CA AI assistant. What do you need?",
        "what is legalmind": (
            "LegalMind AI is your intelligent assistant for CA and Advocate firms. "
            "I can manage cases, billing, compliance, and legal research. "
            "What would you like to start with?"
        ),
    }

    # General queries not related to legal/CA work —
    # redirect warmly rather than cold rejection
    GENERAL_PATTERNS = [
        "capital of", "rajdhani", "president of", "prime minister",
        "weather", "mausam", "date today", "time now",
        "full form of", "meaning of", "translate",
        "joke", "mazaak", "poem", "shayari", "funny",
        "recipe", "khana", "song", "movie", "film",
        "web series", "netflix", "hotstar",
        "cricket", "football", "hockey", "tennis",
        "ipl", "match result", "kaun jita", "score kya",
        "world cup", "ipl mein", "cricket mein",
        "country", "population", "distance between",
        "who invented", "who discovered", "who is", "kaun hai",
        "what is the capital", "ki rajdhani",
        "history of", "ka itihas",
        "explain quantum", "what is bitcoin",
    ]

    # Reasoning agents that must NEVER use AQL fast-track
    REASONING_AGENTS = {"research", "advocate", "ca"}

    def __init__(self):
        logger.info("[Orchestrator] Initializing all agents...")

        from agents.planner_agent import PlannerAgent
        from agents.data_agent import DataAgent
        from agents.research_agent import ResearchAgent
        from agents.automation_agent import AutomationAgent
        from agents.validator_agent import ValidatorAgent
        from agents.ca_agent import CAAgent
        from agents.advocate_agent import AdvocateAgent

        self.agents = {
            "planner":    PlannerAgent(),
            "data":       DataAgent(),
            "research":   ResearchAgent(),
            "automation": AutomationAgent(),
            "validator":  ValidatorAgent(),
            "ca":         CAAgent(),
            "advocate":   AdvocateAgent(),
        }

        logger.info(f"[Orchestrator] {len(self.agents)} agents ready.")

        agent_bus.register("data",       lambda msg: self.agents["data"].fetch(msg.content.get("query", ""), msg.content))
        agent_bus.register("research",   lambda msg: self.agents["research"].research(msg.content.get("query", ""), msg.content))
        agent_bus.register("automation", lambda msg: self.agents["automation"].execute(msg.content.get("query", ""), msg.content))
        agent_bus.register("ca",         lambda msg: self.agents["ca"].analyze(msg.content.get("query", ""), msg.content))
        agent_bus.register("advocate",   lambda msg: self.agents["advocate"].advise(msg.content.get("query", ""), msg.content))
        logger.info("[Orchestrator] A2A bus: 5 agents registered")

        # ── AQL Parser — tool registration ──────────────
        # Tools are already registered at file-level in core/registry/setup.py
        # Do NOT re-register here to avoid duplicates
        logger.info(
            f"[Orchestrator] AQL parser: "
            f"{len(aql_parser.registered_tools)} tools registered (via setup.py)"
        )

    # ── Tool → Agent mapping ────────────────────────────
    # Kaunsa tool kaunse agent ke paas hai
    TOOL_AGENT_MAP = {
        # Case tools → data/automation/advocate agent
        "get_case_details": "data",
        "list_cases": "data",
        "update_case_status": "automation",
        "get_case_timeline": "advocate",
        "schedule_hearing": "advocate",
        "list_hearings": "advocate",
        "draft_legal_notice": "advocate",
        # Billing tools → data/automation agent
        "create_invoice": "automation",
        "get_payment_status": "data",
        "list_pending_invoices": "data",
        "record_expense": "automation",
        # Compliance tools → ca/data agent
        "check_gst_compliance": "ca",
        "get_itr_status": "ca",
        "calculate_tax_audit_risk": "ca",
        "get_compliance_calendar": "data",
        "calculate_advance_tax": "ca",
        "get_tds_summary": "ca",
        # Research tools → research agent
        "search_legal_precedent": "research",
        "analyze_document_with_file_id": "research",
        "get_statute_section": "research",
    }

    def run(self, request: ChatRequest) -> AgentResponse:
        """
        Main pipeline — ChatRequest lo, AgentResponse return karo.
        Steps: Simple bypass → Memory fetch → Planner → Agent → Validator → Memory save
        """
        start_time = time.time()
        token_snap = token_tracker.snapshot()  # Token delta ke liye

        logger.info(
            f"[Orchestrator] New request | "
            f"tenant: {request.tenant_id} | "
            f"level: {request.level} | "
            f"query: '{request.query[:50]}...'"
        )

        try:
            # ── Simple query bypass ─────────────────────────
            if self._is_simple_query(request.query):
                logger.info("[Orchestrator] Simple query — bypassing pipeline")

                # Memory mein save karo — taaki history complete rahe
                hot_memory.save_message(
                    session_id=request.session_id,
                    role="user",
                    content=request.query
                )

                simple_response = self._get_simple_response(request.query)

                hot_memory.save_message(
                    session_id=request.session_id,
                    role="assistant",
                    content=simple_response
                )

                return AgentResponse(
                    intent=request.query,
                    module=ModuleName.DASHBOARD,
                    agent_used=AgentName.DATA,
                    actions=[],
                    data_required=[],
                    execution_plan=["simple_query_bypass"],
                    final_output=simple_response,
                    confidence_score=1.0,
                    metadata={
                        "bypassed": True,
                        "tokens": {"llm_calls": 0, "input_tokens": 0, "output_tokens": 0, "total_tokens": 0, "cost_usd": 0},
                    }
                )

            # ── General query bypass ───────────────────────
            # Non-legal queries ko politely redirect karo — zero LLM calls
            if self._is_general_query(request.query):
                logger.info("[Orchestrator] General query — bypassing pipeline")

                hot_memory.save_message(
                    session_id=request.session_id,
                    role="user",
                    content=request.query
                )

                general_response = self._get_general_redirect(request.query)

                hot_memory.save_message(
                    session_id=request.session_id,
                    role="assistant",
                    content=general_response
                )

                return AgentResponse(
                    intent=request.query,
                    module=ModuleName.DASHBOARD,
                    agent_used=AgentName.DATA,
                    actions=[],
                    data_required=[],
                    execution_plan=["general_query_bypass"],
                    final_output=general_response,
                    confidence_score=1.0,
                    metadata={
                        "bypassed": True,
                        "reason": "non_legal_query",
                        "tokens": {"llm_calls": 0, "input_tokens": 0, "output_tokens": 0, "total_tokens": 0, "cost_usd": 0},
                    }
                )

            # ── Memory — history fetch karo ─────────────────
            history = hot_memory.get_messages_for_llm(
                request.session_id,
                max_messages=4  # Token optimization: sirf last 4 messages
            )
            logger.info(
                f"[Orchestrator] Session history: {len(history)} messages"
            )

            # User message save karo
            hot_memory.save_message(
                session_id=request.session_id,
                role="user",
                content=request.query
            )

            # ── Step 1: Planner ─────────────────────────────
            planner_agent = self.agents.get("planner")
            if not planner_agent:
                raise Exception("Planner agent not found.")

            logger.info("[Orchestrator] Step 1: Planner running...")
            planner_result = planner_agent.plan(
                query=request.query,
                level=request.level,
                tenant_id=request.tenant_id,
                history=history
            )
            logger.info(
                f"[Orchestrator] Planner → "
                f"module: {planner_result.get('module')} | "
                f"next_agent: {planner_result.get('next_agent')}"
            )

            # ── Step 1.5: AQL Fast-Track ────────────────────
            # Agar planner ne AQL command diya toh seedha tool execute karo
            # BUT: research/ca/advocate agents ko AQL se bypass NAHI karna —
            # woh LLM reasoning use karte hain
            aql_command = planner_result.get("aql")
            next_agent_name = planner_result.get("next_agent", "data")

            # Skip AQL for reasoning-heavy agents — they need LLM
            if aql_command and next_agent_name in self.REASONING_AGENTS:
                logger.info(
                    f"[Orchestrator] Skipping AQL for reasoning agent '{next_agent_name}' "
                    f"— forcing LLM path"
                )
                aql_command = None

            if aql_command:
                # Replace {{TENANT_ID}} placeholder with actual tenant_id
                aql_command = aql_command.replace("{{TENANT_ID}}", request.tenant_id or "")
                aql_result = aql_parser.parse(aql_command)

                if aql_result.success:
                    logger.info(
                        f"[Orchestrator] AQL fast-track: "
                        f"{aql_result.command} {aql_result.tool_name}"
                    )

                    tool_output = self._execute_aql(aql_result)

                    if tool_output is not None:
                        # Build response — no specialist, no validator needed
                        aql_response = self._build_aql_response(
                            query=request.query,
                            planner_result=planner_result,
                            aql_result=aql_result,
                            tool_output=tool_output,
                        )

                        # Memory save karo
                        hot_memory.save_message(
                            session_id=request.session_id,
                            role="assistant",
                            content=aql_response.final_output
                        )

                        # Metadata
                        elapsed = round(time.time() - start_time, 2)
                        token_delta = token_tracker.delta(token_snap)
                        aql_response.metadata.update({
                            "processing_time_seconds": elapsed,
                            "tenant_id": request.tenant_id,
                            "session_id": request.session_id,
                            "aql_command": aql_command,
                            "aql_tool": aql_result.tool_name,
                            "pipeline": ["planner", "aql_fast_track"],
                            "llm_calls_saved": 2,
                            "tokens": token_delta,
                        })

                        logger.info(
                            f"[Orchestrator] AQL done in {elapsed}s | "
                            f"saved 2 LLM calls"
                        )
                        return aql_response

                    else:
                        logger.warning(
                            "[Orchestrator] AQL tool execution failed — "
                            "falling back to specialist agent"
                        )
                else:
                    logger.warning(
                        f"[Orchestrator] AQL parse failed: "
                        f"{aql_result.error} — falling back"
                    )

            # ── Step 2: Specialist Agent ────────────────────
            # Context ke liye history trim karo — agent ko last 5 kaafi hain
            agent_history = history[-5:] if len(history) > 5 else history

            context = {
                "tenant_id":      request.tenant_id,
                "user_id":        request.user_id,
                "intent":         planner_result.get("intent"),
                "module":         planner_result.get("module"),
                "complexity":     planner_result.get("complexity"),
                "extracted_data": planner_result.get("reasoning"),
                "history":        agent_history,
                "file_id":        None
            }

            # TOON compress — context mein tabular data ho toh compress karo
            context = self._compress_context(context)

            logger.info(
                f"[Orchestrator] Step 2: "
                f"{planner_result.get('next_agent')} agent running..."
            )

            agent_response = self._route_to_agent(
                next_agent=next_agent_name,
                query=request.query,
                context=context,
                level=request.level
            )

            # ── Step 3: Validator ───────────────────────────
            validator_agent = self.agents.get("validator")
            if not validator_agent:
                raise Exception("Validator agent not found.")

            logger.info("[Orchestrator] Step 3: Validator running...")
            final_response = validator_agent.validate(
                original_query=request.query,
                agent_response=agent_response,
                planner_context=planner_result
            )

            # ── Memory — response save karo ─────────────────
            hot_memory.save_message(
                session_id=request.session_id,
                role="assistant",
                content=final_response.final_output
            )

            # ── Metadata update ─────────────────────────────
            elapsed = round(time.time() - start_time, 2)
            token_delta = token_tracker.delta(token_snap)
            final_response.metadata.update({
                "processing_time_seconds": elapsed,
                "tenant_id":   request.tenant_id,
                "session_id":  request.session_id,
                "agent_level": request.level.value,
                "history_messages": len(history),
                "pipeline": [
                    "planner",
                    planner_result.get("next_agent", "data"),
                    "validator"
                ],
                "tokens": token_delta,
            })

            logger.info(
                f"[Orchestrator] Done in {elapsed}s | "
                f"confidence: {final_response.confidence_score}"
            )
            return final_response

        except Exception as e:
            logger.error(f"[Orchestrator] Pipeline failed: {e}", exc_info=True)
            return self._error_response(request.query, str(e))

    def _route_to_agent(
        self,
        next_agent: str,
        query: str,
        context: dict,
        level: AgentLevel
    ) -> str:
        """
        Route to the correct agent dynamically using registry.
        """
        # HIGH level means deep analysis — force large model tier
        # but still use planner's routing decision for correct agent
        if level == AgentLevel.HIGH:
            logger.info("[Orchestrator] HIGH level → forcing large tier")
            context["force_tier"] = "large"

        # Normal routing — next_agent ke hisaab se
        agent = self.agents.get(next_agent)
        if not agent:
            logger.warning(f"[Orchestrator] Agent '{next_agent}' not found, using 'data' agent as fallback.")
            agent = self.agents.get("data")
            if not agent:
                raise Exception("Data agent not found in registry.")

        # Agent-specific method map — har agent ka apna entry-point hai
        # IMPORTANT: `run()` sabke paas hai (BaseAgent se), isliye
        # pehle specific methods check karo, `run()` last fallback hai
        AGENT_METHOD_MAP = {
            "data":       "fetch",
            "research":   "research",
            "automation": "execute",
            "ca":         "analyze",
            "advocate":   "advise",
        }

        method_name = AGENT_METHOD_MAP.get(next_agent)
        if method_name and hasattr(agent, method_name):
            logger.info(f"[Orchestrator] Routing to '{next_agent}' via {method_name}()")
            method = getattr(agent, method_name)
            result = method(query=query, context=context)
            return result if isinstance(result, str) else str(result)

        # Fallback — generic run() with properly formatted messages
        logger.info(f"[Orchestrator] Routing to '{next_agent}' via run() (fallback)")
        result = agent.run([{"role": "user", "content": query}])
        return result if isinstance(result, str) else str(result)

    def _execute_aql(self, aql_result) -> Any:
        """
        AQL parsed result se tool execute karo.
        Agent ka _execute_tool method use karta hai — zero LLM calls.
        
        Returns: Tool output (dict/list/str) or None if failed.
        """
        tool_name = aql_result.tool_name
        params = aql_result.params

        # Kaunsa agent is tool ko handle karega
        agent_name = self.TOOL_AGENT_MAP.get(tool_name)
        if not agent_name:
            logger.warning(f"[AQL] No agent mapped for tool: {tool_name}")
            return None

        agent = self.agents.get(agent_name)
        if not agent:
            logger.warning(f"[AQL] Agent '{agent_name}' not found")
            return None

        try:
            result = agent._execute_tool(tool_name, params)
            logger.info(
                f"[AQL] Tool executed: {tool_name} via {agent_name} | "
                f"result type: {type(result).__name__}"
            )
            return result

        except NotImplementedError:
            logger.warning(
                f"[AQL] Tool '{tool_name}' not implemented in {agent_name}"
            )
            return None
        except Exception as e:
            logger.error(f"[AQL] Tool execution failed: {e}")
            return None

    def _build_aql_response(
        self,
        query: str,
        planner_result: dict,
        aql_result,
        tool_output,
    ) -> AgentResponse:
        """
        AQL tool output se AgentResponse banao.
        Specialist agent aur validator SKIP ho gaye — direct response.
        Formatter use karo — raw JSON user ko nahi dikhana.
        """
        # ── Human-readable format ───────────────────────
        # Pehle: json.dumps(tool_output) → user ko raw JSON dikhta tha
        # Ab: aql_formatter.format() → clean readable text
        output_str = aql_formatter.format(
            tool_name=aql_result.tool_name,
            params=aql_result.params,
            output=tool_output,
        )

        # Module aur agent name planner se lo
        module = planner_result.get("module", "dashboard")
        agent_name = self.TOOL_AGENT_MAP.get(
            aql_result.tool_name, "data"
        )

        # Module name validate karo
        try:
            module_enum = ModuleName(module)
        except ValueError:
            module_enum = ModuleName.DASHBOARD

        try:
            agent_enum = AgentName(agent_name)
        except ValueError:
            agent_enum = AgentName.DATA

        return AgentResponse(
            intent=planner_result.get("intent", query),
            module=module_enum,
            agent_used=agent_enum,
            actions=[aql_result.tool_name],
            data_required=[],
            execution_plan=["planner", "aql_fast_track"],
            final_output=output_str,
            confidence_score=0.9,
            metadata={
                "aql_fast_track": True,
                "tool_name": aql_result.tool_name,
                "tool_params": aql_result.params,
                "aql_command": aql_result.command,
            }
        )

    def _compress_context(self, context: dict) -> dict:
        """
        Context dict mein tabular data ho toh TOON compress karo.
        extracted_data, history — yeh common targets hain.
        
        Token savings: 15-30% on data-heavy contexts.
        """
        compressed = dict(context)

        for key in ("extracted_data",):
            value = compressed.get(key)
            if value is None:
                continue

            # List of dicts → TOON candidate
            if isinstance(value, list) and is_tabular(value):
                compressed[key] = compress(value)
                logger.debug(f"[Orchestrator] TOON compressed context['{key}']")

            # String mein JSON ho sakta hai
            elif isinstance(value, str) and value.strip().startswith("["):
                try:
                    data = json.loads(value)
                    if is_tabular(data):
                        compressed[key] = compress(data)
                        logger.debug(
                            f"[Orchestrator] TOON compressed context['{key}'] from JSON string"
                        )
                except (json.JSONDecodeError, TypeError):
                    pass

        return compressed

    def _is_simple_query(self, query: str) -> bool:
        """
        Detect if the query is a simple greeting or help request.
        Exact match ya pattern + space/punctuation — taaki
        "hi" match kare "hi there" but NOT "hire a lawyer".
        "hello show me all active cases" → False (real query after greeting)
        """
        if not query:
            return False
        q = query.lower().strip().rstrip("?!.")

        for p in self.SIMPLE_PATTERNS:
            if q == p:
                return True
            if q.startswith(p) and len(q) > len(p):
                remainder = q[len(p):].strip()
                # 2+ words after greeting = real query, send to pipeline
                if len(remainder.split()) >= 2:
                    return False
                if q[len(p)] in " ,.!?":
                    return True

        return False

    def _is_general_query(self, query: str) -> bool:
        """
        Detect non-legal general knowledge queries.
        These should NOT go through the agent pipeline — waste of tokens.
        """
        if not query:
            return False
        q = query.lower().strip()
        return any(pattern in q for pattern in self.GENERAL_PATTERNS)

    def _get_simple_response(self, query: str) -> str:
        """
        Context-aware natural response for simple/greeting queries.
        Exact match first, then prefix match, then default.
        """
        q = query.lower().strip().rstrip("?!.")
        # Exact match
        if q in self.SIMPLE_RESPONSES:
            return self.SIMPLE_RESPONSES[q]
        # Prefix match — "hi there" → "hi" pattern
        for pattern, response in self.SIMPLE_RESPONSES.items():
            if q.startswith(pattern) and (
                len(q) == len(pattern) or q[len(pattern)] in " ,.!?"
            ):
                return response
        return "Hello! How can I help you today?"

    def _get_general_redirect(self, query: str) -> str:
        """
        Warm redirect for off-topic queries — never cold rejection.
        """
        q = query.lower()

        if any(w in q for w in ["ipl", "cricket", "football", "hockey", "tennis",
                                "match", "kaun jita", "score", "world cup"]):
            return (
                "Haha, sports mein toh main expert nahi hoon! 😄 "
                "Cases, billing, ya compliance mein kuch help chahiye?"
            )
        if any(w in q for w in ["weather", "mausam"]):
            return (
                "I don't have weather updates, but I can check your compliance "
                "deadlines — any upcoming ones you're worried about?"
            )
        if any(w in q for w in ["joke", "mazaak", "funny"]):
            return (
                "Here's one: Why do lawyers wear suits? "
                "Because they can't go to court in their pajamas! 😄 "
                "Now, what legal work can I help with?"
            )
        if any(w in q for w in ["poem", "shayari"]):
            return (
                "I'm better with legal briefs than poems! "
                "Can I help you with a case or compliance query?"
            )
        if any(w in q for w in ["capital", "rajdhani", "president", "prime minister"]):
            return (
                "That's general knowledge territory — I'm specialized in "
                "legal and CA work. What can I help you with for your practice?"
            )
        if any(w in q for w in ["recipe", "food", "khana"]):
            return (
                "Cooking is outside my skillset! But I can certainly help "
                "with GST on food businesses if that's relevant. What do you need?"
            )
        if any(w in q for w in ["translate", "meaning of"]):
            return (
                "For general translations I'm not the best tool, but I can "
                "explain legal and tax terminology in plain Hindi or English. "
                "What term do you need help with?"
            )
        # Default warm redirect
        return (
            "That's a bit outside my expertise! I'm best at:\n"
            "• Case management and legal research\n"
            "• Billing and invoice tracking\n"
            "• GST/ITR/TDS compliance\n"
            "What would you like help with?"
        )

    def _error_response(self, query: str, error: str) -> AgentResponse:
        """
        Pipeline fail ho jaaye toh
        PHP ko yeh safe response milegi.
        Kabhi empty ya crash response nahi.
        """
        logger.error(f"[Orchestrator] Returning error response: {error}")

        # User-friendly message — technical error user ko mat dikhao
        user_message = (
            "I was unable to process your request at this time. "
            "This could be due to a temporary issue. "
            "Please try rephrasing your query or contact support "
            "if the problem persists."
        )

        return AgentResponse(
            intent=query,
            module=ModuleName.DASHBOARD,
            agent_used=AgentName.DATA,
            actions=[],
            data_required=[],
            execution_plan=["Pipeline failed — see metadata for details"],
            final_output=user_message,
            confidence_score=0.0,
            metadata={
                "error": error,
                "pipeline_failed": True,
                "original_query": query  # debug ke liye
            }
        )