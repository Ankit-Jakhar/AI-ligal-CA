/* ═══════════════════════════════════════════════════
   LegalMind AI — Dashboard Application
   Dynamic SPA — fetches from /dashboard/* APIs
   ═══════════════════════════════════════════════════ */

// Set your API_SECRET_KEY here (must match .env API_SECRET_KEY)
const API_KEY = "change-me-to-match-your-env";
const BASE = "";

// Persistent session ID for conversation memory
const SESSION_ID = "session-" + Math.random().toString(36).slice(2, 10);

// ── State ──────────────────────────────────────────
let systemInfo = null;
let currentPage = "overview";
let chatHistory = JSON.parse(sessionStorage.getItem("lm_chatHistory") || "[]");
let tenants = [], users = [], clients = [], cases = [], invoices = [];
let compliance = {}, auditRisk = [], sampleQueries = [];
let llmConfig = null, tokenStats = null, a2aLog = null, providerHealth = null;

// Persist chat history on every change
function saveChatHistory() {
    try { sessionStorage.setItem("lm_chatHistory", JSON.stringify(chatHistory)); } catch {}
}

// ── Init ───────────────────────────────────────────
document.addEventListener("DOMContentLoaded", async () => {
    setupNavigation();
    setupSidebar();
    await loadAllData();
    navigateTo("overview");
    checkHealth();
    setInterval(checkHealth, 30000);
});

// ── Data Loading ───────────────────────────────────
async function loadAllData() {
    try {
        const [sys, t, u, c, cs, inv, comp, ar, sq, llm, ts, a2a, ph] = await Promise.all([
            api("/dashboard/system-info"),
            api("/dashboard/data/tenants"),
            api("/dashboard/data/users"),
            api("/dashboard/data/clients"),
            api("/dashboard/data/cases"),
            api("/dashboard/data/invoices"),
            api("/dashboard/data/compliance"),
            api("/dashboard/data/audit-risk"),
            api("/dashboard/data/sample-queries"),
            api("/dashboard/llm-config").catch(() => null),
            api("/dashboard/token-stats").catch(() => null),
            api("/dashboard/a2a-log").catch(() => null),
            api("/dashboard/provider-health").catch(() => null),
        ]);
        systemInfo = sys;
        tenants = t.tenants || [];
        users = u.users || [];
        clients = c.clients || [];
        cases = cs.cases || [];
        invoices = inv.invoices || [];
        compliance = comp || {};
        auditRisk = ar.samples || [];
        sampleQueries = sq.queries || [];
        llmConfig = llm;
        tokenStats = ts;
        a2aLog = a2a;
        providerHealth = ph;
        populateTenantSelector();
    } catch (e) {
        console.error("Failed to load data:", e);
        toast("Failed to load system data", "error");
    }
}

async function api(path, opts = {}) {
    const res = await fetch(BASE + path, {
        headers: { "Content-Type": "application/json", "X-API-Key": API_KEY, ...opts.headers },
        ...opts,
    });
    return res.json();
}

async function checkHealth() {
    const el = document.getElementById("healthIndicator");
    try {
        const data = await api("/health");
        el.className = "health-indicator online";
        el.querySelector(".health-text").textContent = "Online";
    } catch {
        el.className = "health-indicator offline";
        el.querySelector(".health-text").textContent = "Offline";
    }
}

function populateTenantSelector() {
    const sel = document.getElementById("tenantSelect");
    sel.innerHTML = tenants.map(t => `<option value="${t.tenant_id}">${t.name}</option>`).join("");
}

// ── Navigation ─────────────────────────────────────
function setupNavigation() {
    document.getElementById("sidebarNav").addEventListener("click", (e) => {
        const item = e.target.closest(".nav-item");
        if (!item) return;
        e.preventDefault();
        // Save chat scroll position when navigating away
        if (currentPage === "ai-chat") {
            const msgs = document.getElementById("chatMessages");
            if (msgs) sessionStorage.setItem("lm_chatScroll", msgs.scrollTop);
        }
        const page = item.dataset.page;
        navigateTo(page);
        document.getElementById("sidebar").classList.remove("open");
    });
}

function setupSidebar() {
    document.getElementById("mobileMenuBtn")?.addEventListener("click", () => {
        document.getElementById("sidebar").classList.toggle("open");
    });
}

function navigateTo(page) {
    currentPage = page;
    document.querySelectorAll(".nav-item").forEach(n => n.classList.toggle("active", n.dataset.page === page));
    const titles = {
        overview: "Overview", agents: "Agents", chat: "AI Chat", cases: "Case Management",
        clients: "Client Management", billing: "Billing & Invoicing", compliance: "Compliance",
        research: "Legal Research", documents: "Document Processor",
        tools: "All Tools", pipeline: "Pipeline View", llmconfig: "LLM Configuration",
        tokens: "Token Usage", a2a: "A2A Bus", config: "Configuration",
    };
    document.getElementById("pageTitle").textContent = titles[page] || page;
    renderPage(page);
}

// ── Page Renderer ──────────────────────────────────
function renderPage(page) {
    const container = document.getElementById("pageContainer");
    const renderers = {
        overview: renderOverview, agents: renderAgents, chat: renderChat,
        cases: renderCases, clients: renderClients, billing: renderBilling,
        compliance: renderCompliance, research: renderResearch,
        documents: renderDocuments, tools: renderTools,
        pipeline: renderPipeline, llmconfig: renderLLMConfig,
        tokens: renderTokens, a2a: renderA2A, config: renderConfig,
    };
    const renderer = renderers[page];
    if (renderer) {
        container.innerHTML = "";
        renderer(container);
    }
    lucide.createIcons();
}

// ═══════════════════════════════════════════════════
// PAGE: Overview
// ═══════════════════════════════════════════════════
function renderOverview(el) {
    const activeCases = cases.filter(c => c.status === "active").length;
    const pendingInv = invoices.filter(i => i.status === "pending" || i.status === "overdue").length;
    const totalRevenue = invoices.filter(i => i.status === "paid").reduce((s, i) => s + i.total_amount, 0);
    const upcomingDl = (compliance.deadlines || []).length;

    el.innerHTML = `
    <div class="grid grid-4" style="margin-bottom:24px">
        <div class="stat-card">
            <div class="stat-icon" style="background:var(--info-bg);color:var(--info)"><i data-lucide="briefcase"></i></div>
            <div class="stat-info">
                <div class="stat-label">Active Cases</div>
                <div class="stat-value">${activeCases}</div>
                <div class="stat-change" style="color:var(--text-muted)">${cases.length} total</div>
            </div>
        </div>
        <div class="stat-card">
            <div class="stat-icon" style="background:var(--success-bg);color:var(--success)"><i data-lucide="indian-rupee"></i></div>
            <div class="stat-info">
                <div class="stat-label">Revenue (Paid)</div>
                <div class="stat-value">₹${formatNum(totalRevenue)}</div>
                <div class="stat-change" style="color:var(--text-muted)">${invoices.length} invoices</div>
            </div>
        </div>
        <div class="stat-card">
            <div class="stat-icon" style="background:var(--warning-bg);color:var(--warning)"><i data-lucide="clock"></i></div>
            <div class="stat-info">
                <div class="stat-label">Pending Invoices</div>
                <div class="stat-value">${pendingInv}</div>
                <div class="stat-change" style="color:var(--danger)">Needs attention</div>
            </div>
        </div>
        <div class="stat-card">
            <div class="stat-icon" style="background:var(--purple-bg);color:var(--purple)"><i data-lucide="shield-check"></i></div>
            <div class="stat-info">
                <div class="stat-label">Compliance Deadlines</div>
                <div class="stat-value">${upcomingDl}</div>
                <div class="stat-change" style="color:var(--text-muted)">Upcoming</div>
            </div>
        </div>
    </div>

    <div class="grid grid-2" style="margin-bottom:24px">
        <!-- Agents Overview -->
        <div class="card">
            <div class="card-header">
                <div class="card-title"><i data-lucide="bot"></i> AI Agents</div>
                <button class="btn btn-sm btn-outline" onclick="navigateTo('agents')">View All</button>
            </div>
            <div style="display:flex;flex-direction:column;gap:10px">
                ${Object.entries(systemInfo?.agents || {}).map(([k, a]) => `
                <div style="display:flex;align-items:center;gap:10px;padding:8px 0;border-bottom:1px solid var(--border)">
                    <div style="width:32px;height:32px;border-radius:8px;background:${a.color}22;color:${a.color};display:flex;align-items:center;justify-content:center">
                        <i data-lucide="${a.icon}"></i>
                    </div>
                    <div style="flex:1">
                        <div style="font-size:13px;font-weight:600">${a.name}</div>
                        <div style="font-size:11px;color:var(--text-muted)">${a.tier} tier — ${(systemInfo?.tools?.[k] || []).length} tools</div>
                    </div>
                    <span class="badge badge-${a.tier === 'small' ? 'info' : a.tier === 'medium' ? 'warning' : 'purple'}">${a.tier}</span>
                </div>
                `).join("")}
            </div>
        </div>

        <!-- Upcoming Deadlines -->
        <div class="card">
            <div class="card-header">
                <div class="card-title"><i data-lucide="calendar"></i> Compliance Calendar</div>
                <button class="btn btn-sm btn-outline" onclick="navigateTo('compliance')">View All</button>
            </div>
            ${(compliance.deadlines || []).slice(0, 5).map(d => {
                const dt = new Date(d.date);
                return `<div class="deadline-item">
                    <div class="deadline-date">
                        <div class="deadline-day">${dt.getDate()}</div>
                        <div class="deadline-month">${dt.toLocaleDateString('en',{month:'short'})}</div>
                    </div>
                    <div class="deadline-info">
                        <div class="deadline-type" style="color:${d.type==='ITR'?'var(--success)':d.type==='GSTR1'||d.type==='GSTR3B'?'var(--warning)':'var(--info)'}">${d.type}</div>
                        <div class="deadline-desc">${d.description}</div>
                    </div>
                </div>`;
            }).join("")}
        </div>
    </div>

    <!-- Recent Cases -->
    <div class="card">
        <div class="card-header">
            <div class="card-title"><i data-lucide="briefcase"></i> Recent Cases</div>
            <button class="btn btn-sm btn-outline" onclick="navigateTo('cases')">View All</button>
        </div>
        <div class="table-wrapper">
        <table>
            <thead><tr><th>Case ID</th><th>Title</th><th>Client</th><th>Status</th><th>Next Hearing</th><th>Court</th></tr></thead>
            <tbody>
                ${cases.slice(0, 5).map(c => `<tr>
                    <td style="font-weight:600;color:var(--accent)">${c.case_id}</td>
                    <td style="color:var(--text-primary)">${c.title}</td>
                    <td>${c.client_name}</td>
                    <td>${statusBadge(c.status)}</td>
                    <td>${c.next_hearing || '—'}</td>
                    <td style="font-size:11px">${c.court}</td>
                </tr>`).join("")}
            </tbody>
        </table>
        </div>
    </div>
    `;
}


// ═══════════════════════════════════════════════════
// PAGE: Agents
// ═══════════════════════════════════════════════════
function renderAgents(el) {
    const agents = systemInfo?.agents || {};
    const tools = systemInfo?.tools || {};

    el.innerHTML = `
    <div class="grid grid-3" style="margin-bottom:24px">
        ${Object.entries(agents).map(([key, a]) => `
        <div class="agent-card" style="border-top: 3px solid ${a.color}" onclick="showAgentDetail('${key}')">
            <div class="agent-icon" style="background:${a.color}22;color:${a.color}"><i data-lucide="${a.icon}"></i></div>
            <div class="agent-name">${a.name}</div>
            <div class="agent-desc">${a.description}</div>
            <div class="agent-meta">
                <span class="agent-badge" style="background:${a.color}22;color:${a.color}">${a.tier} tier</span>
                <span class="agent-badge" style="background:var(--bg-hover);color:var(--text-muted)">${(tools[key] || []).length} tools</span>
            </div>
            <div style="margin-top:12px; font-size:11px; color:var(--text-muted)">
                <span style="font-weight:500">Model:</span> ${a.model.split('/').pop()}
            </div>
        </div>
        `).join("")}
    </div>

    <!-- Agent Detail Panel -->
    <div id="agentDetailPanel"></div>
    `;
}

window.showAgentDetail = function(agentKey) {
    const a = systemInfo.agents[agentKey];
    const agentTools = systemInfo.tools[agentKey] || [];
    const panel = document.getElementById("agentDetailPanel");

    panel.innerHTML = `
    <div class="card" style="border-top:3px solid ${a.color}">
        <div class="card-header">
            <div class="card-title" style="color:${a.color}"><i data-lucide="${a.icon}"></i> ${a.name} — Detail View</div>
        </div>
        <div class="grid grid-2" style="gap:20px">
            <div>
                <h4 style="font-size:13px;margin-bottom:10px;color:var(--text-secondary)">Configuration</h4>
                <div style="display:flex;flex-direction:column;gap:6px;font-size:12px">
                    <div><span style="color:var(--text-muted)">Tier:</span> <strong>${a.tier}</strong></div>
                    <div><span style="color:var(--text-muted)">Model:</span> <strong>${a.model}</strong></div>
                    <div><span style="color:var(--text-muted)">Fallbacks:</span> ${(systemInfo.tiers[a.tier]?.fallbacks || []).map(f => `<span class="badge badge-muted" style="margin-left:4px">${f.split('/').pop()}</span>`).join(' ')}</div>
                    <div><span style="color:var(--text-muted)">Max Tokens:</span> ${systemInfo.tiers[a.tier]?.max_tokens}</div>
                    <div><span style="color:var(--text-muted)">Temperature:</span> ${systemInfo.tiers[a.tier]?.temperature}</div>
                </div>
            </div>
            <div>
                <h4 style="font-size:13px;margin-bottom:10px;color:var(--text-secondary)">Tools (${agentTools.length})</h4>
                <div style="display:flex;flex-direction:column;gap:6px">
                    ${agentTools.length === 0 ? '<div style="font-size:12px;color:var(--text-muted)">No tools — pure LLM reasoning</div>' :
                    agentTools.map(t => `
                    <div style="padding:8px;background:var(--bg-hover);border-radius:6px">
                        <div class="tool-name" style="font-size:12px">${t.name}</div>
                        <div style="font-size:10px;color:var(--text-muted)">${t.description?.substring(0,80) || t.type || ''}...</div>
                        <div style="margin-top:4px">${t.required_params.map(p => `<span class="tool-param required">${p}*</span>`).join(' ')} ${t.params.filter(p => !t.required_params.includes(p)).map(p => `<span class="tool-param">${p}</span>`).join(' ')}</div>
                    </div>`).join("")}
                </div>
            </div>
        </div>
        <div style="margin-top:16px">
            <button class="btn btn-primary btn-sm" onclick="navigateTo('chat');setTimeout(()=>{document.getElementById('chatInput').value='Test ${a.name.toLowerCase()} with a sample query';},100)">
                <i data-lucide="message-square"></i> Test This Agent
            </button>
        </div>
    </div>`;
    lucide.createIcons();
    panel.scrollIntoView({ behavior: "smooth" });
};


// ═══════════════════════════════════════════════════
// PAGE: AI Chat
// ═══════════════════════════════════════════════════
function renderChat(el) {
    const categories = [...new Set(sampleQueries.map(q => q.category))];

    el.innerHTML = `
    <div class="grid grid-2" style="gap:20px;align-items:start">
        <div class="card chat-container" style="padding:0">
            <div style="padding:14px 20px;border-bottom:1px solid var(--border);display:flex;align-items:center;justify-content:space-between">
                <div style="font-size:14px;font-weight:600;display:flex;align-items:center;gap:8px"><i data-lucide="bot"></i> LegalMind AI Chat</div>
                <div style="display:flex;gap:6px">
                    <select id="chatLevel" class="select-input" style="font-size:11px">
                        <option value="low">Low — Simple</option>
                        <option value="mid" selected>Mid — Normal</option>
                        <option value="high">High — Complex</option>
                    </select>
                    <button class="btn btn-sm btn-secondary" onclick="chatHistory=[];saveChatHistory();renderChatMessages()"><i data-lucide="trash-2"></i></button>
                </div>
            </div>
            <div class="chat-messages" id="chatMessages">
                <div class="chat-message assistant">
                    <div class="chat-avatar"><i data-lucide="scale"></i></div>
                    <div>
                        <div class="chat-bubble">Namaste! I'm LegalMind AI. I can help with case management, billing, compliance, legal research, and more. Try a sample query or type your own.</div>
                    </div>
                </div>
            </div>
            <div class="chat-input-area">
                <input type="text" class="chat-input" id="chatInput" placeholder="Ask anything about cases, billing, compliance..." onkeydown="if(event.key==='Enter')sendChat()">
                <button class="btn btn-primary" onclick="sendChat()" id="chatSendBtn"><i data-lucide="send"></i></button>
            </div>
        </div>

        <div>
            <!-- Sample Queries -->
            <div class="card" style="margin-bottom:16px">
                <div class="card-header">
                    <div class="card-title"><i data-lucide="sparkles"></i> Sample Queries</div>
                </div>
                <div class="tabs" id="queryTabs">
                    ${categories.map((c, i) => `<button class="tab ${i===0?'active':''}" onclick="filterQueries('${c}',this)">${c}</button>`).join("")}
                </div>
                <div id="queryList" style="display:flex;flex-direction:column;gap:6px">
                    ${sampleQueries.filter(q=>q.category===categories[0]).map(q => `
                    <div class="query-pill" style="display:block;text-align:left" onclick="useQuery('${escHtml(q.query)}','${q.level}')">
                        <div style="font-size:12px;color:var(--text-primary)">${q.query}</div>
                        <div style="font-size:10px;color:var(--text-muted);margin-top:2px">Agent: ${q.agent} · Level: ${q.level}</div>
                    </div>`).join("")}
                </div>
            </div>

            <!-- Last Response Details -->
            <div class="card" id="lastResponseCard" style="display:none">
                <div class="card-header">
                    <div class="card-title"><i data-lucide="info"></i> Last Response Details</div>
                </div>
                <div id="lastResponseBody"></div>
            </div>
        </div>
    </div>`;

    // Restore chat history if navigating back
    if (chatHistory.length > 0) {
        setTimeout(() => {
            renderChatMessages();
            // Restore scroll position
            const scroll = sessionStorage.getItem("lm_chatScroll");
            if (scroll) {
                const msgs = document.getElementById("chatMessages");
                if (msgs) msgs.scrollTop = parseInt(scroll);
            }
        }, 0);
    }
}

window.filterQueries = function(category, tabEl) {
    document.querySelectorAll("#queryTabs .tab").forEach(t => t.classList.remove("active"));
    tabEl.classList.add("active");
    const list = document.getElementById("queryList");
    list.innerHTML = sampleQueries.filter(q => q.category === category).map(q => `
        <div class="query-pill" style="display:block;text-align:left" onclick="useQuery('${escHtml(q.query)}','${q.level}')">
            <div style="font-size:12px;color:var(--text-primary)">${q.query}</div>
            <div style="font-size:10px;color:var(--text-muted);margin-top:2px">Agent: ${q.agent} · Level: ${q.level}</div>
        </div>`).join("");
};

window.useQuery = function(query, level) {
    document.getElementById("chatInput").value = query;
    document.getElementById("chatLevel").value = level;
    sendChat();
};

window.sendChat = async function() {
    const input = document.getElementById("chatInput");
    const query = input.value.trim();
    if (!query) return;
    input.value = "";

    const level = document.getElementById("chatLevel").value;
    const tenant = document.getElementById("tenantSelect").value;

    chatHistory.push({ role: "user", content: query });
    saveChatHistory();
    renderChatMessages();

    // Show typing indicator
    const msgs = document.getElementById("chatMessages");
    const typing = document.createElement("div");
    typing.className = "chat-message assistant";
    typing.id = "typingIndicator";
    typing.innerHTML = `<div class="chat-avatar"><i data-lucide="scale"></i></div><div class="chat-bubble"><div class="spinner"></div></div>`;
    msgs.appendChild(typing);
    lucide.createIcons();
    msgs.scrollTop = msgs.scrollHeight;

    document.getElementById("chatSendBtn").disabled = true;

    try {
        const data = await api("/chat", {
            method: "POST",
            body: JSON.stringify({ query, tenant_id: tenant, user_id: "USER-001", level, session_id: SESSION_ID }),
        });

        document.getElementById("typingIndicator")?.remove();

        chatHistory.push({
            role: "assistant",
            content: data.final_output || data.error || "No response",
            meta: data,
        });
        saveChatHistory();
        renderChatMessages();

        // Show response details
        showResponseDetails(data);
    } catch (e) {
        document.getElementById("typingIndicator")?.remove();
        const friendlyMessages = {
            'budget_exceeded': 'Daily usage limit reached. Please try again tomorrow.',
            'all_models_failed': 'AI service temporarily unavailable. Please retry.',
        };
        const errorType = e.message?.includes('budget') ? 'budget_exceeded'
            : e.message?.includes('models failed') ? 'all_models_failed' : null;
        const friendlyMsg = friendlyMessages[errorType] || 'Something went wrong. Please rephrase and try again.';
        chatHistory.push({ role: "assistant", content: friendlyMsg });
        saveChatHistory();
        renderChatMessages();
        toast("Chat request failed", "error");
    }

    document.getElementById("chatSendBtn").disabled = false;
};

function renderChatMessages() {
    const msgs = document.getElementById("chatMessages");
    if (!msgs) return;
    msgs.innerHTML = `
        <div class="chat-message assistant">
            <div class="chat-avatar"><i data-lucide="scale"></i></div>
            <div><div class="chat-bubble">Namaste! I'm LegalMind AI. Try a sample query or type your own.</div></div>
        </div>
        ${chatHistory.map((m, idx) => m.role === "user" ? `
        <div class="chat-message user">
            <div class="chat-avatar">U</div>
            <div class="chat-bubble">${escHtml(m.content)}</div>
        </div>` : `
        <div class="chat-message assistant">
            <div class="chat-avatar"><i data-lucide="scale"></i></div>
            <div style="flex:1;min-width:0">
                <div class="chat-bubble" style="position:relative">
                    ${formatResponse(m.content)}
                    <button onclick="copyMsg(${idx})" style="position:absolute;top:6px;right:6px;background:var(--bg-hover);border:none;border-radius:4px;padding:2px 6px;cursor:pointer;font-size:10px;color:var(--text-muted)" title="Copy">⎘</button>
                </div>
                ${m.meta ? `<div class="chat-meta">
                    <span class="chat-meta-item"><i data-lucide="bot"></i> ${m.meta.agent_used || '—'}</span>
                    <span class="chat-meta-item"><i data-lucide="layers"></i> ${m.meta.module || '—'}</span>
                    <span class="chat-meta-item"><i data-lucide="gauge"></i> ${(m.meta.confidence_score * 100).toFixed(0)}%</span>
                    ${m.meta.metadata?.processing_time_seconds ? `<span class="chat-meta-item"><i data-lucide="clock"></i> ${m.meta.metadata.processing_time_seconds}s</span>` : ''}
                    ${m.meta.metadata?.tokens ? `<span class="chat-meta-item" title="Input: ${m.meta.metadata.tokens.input_tokens} | Output: ${m.meta.metadata.tokens.output_tokens} | LLM calls: ${m.meta.metadata.tokens.llm_calls}"><i data-lucide="activity"></i> ${m.meta.metadata.tokens.input_tokens || 0}→${m.meta.metadata.tokens.output_tokens || 0} tok${m.meta.metadata.tokens.cost_usd > 0 ? ' · $'+m.meta.metadata.tokens.cost_usd.toFixed(4) : ''}</span>` : ''}
                    ${m.meta.metadata?.pipeline ? `<span class="chat-meta-item" style="color:var(--text-muted);font-size:9px">${m.meta.metadata.pipeline.join(' → ')}</span>` : ''}
                </div>` : ''}
            </div>
        </div>`).join("")}
    `;
    lucide.createIcons();
    msgs.scrollTo({ top: msgs.scrollHeight, behavior: 'smooth' });

    // Fade-in animation on the latest message
    const lastMsg = msgs.lastElementChild;
    if (lastMsg) {
        lastMsg.style.opacity = '0';
        requestAnimationFrame(() => {
            lastMsg.style.transition = 'opacity 0.2s ease';
            lastMsg.style.opacity = '1';
        });
    }
}

window.copyMsg = function(idx) {
    const m = chatHistory[idx];
    if (m) navigator.clipboard.writeText(m.content).then(() => toast("Copied!", "success"));
};

function showResponseDetails(data) {
    const card = document.getElementById("lastResponseCard");
    const body = document.getElementById("lastResponseBody");
    if (!card || !body) return;
    card.style.display = "block";

    const conf = data.confidence_score || 0;
    const confColor = conf >= 0.8 ? "var(--success)" : conf >= 0.5 ? "var(--warning)" : "var(--danger)";

    body.innerHTML = `
    <div style="display:flex;flex-direction:column;gap:10px;font-size:12px">
        <div style="display:flex;justify-content:space-between;align-items:center">
            <span style="color:var(--text-muted)">Success</span>
            <span class="badge ${data.success ? 'badge-success' : 'badge-danger'}">${data.success ? 'Yes' : 'No'}</span>
        </div>
        <div style="display:flex;justify-content:space-between;align-items:center">
            <span style="color:var(--text-muted)">Agent Used</span>
            <span class="badge badge-info">${data.agent_used}</span>
        </div>
        <div style="display:flex;justify-content:space-between;align-items:center">
            <span style="color:var(--text-muted)">Module</span>
            <span class="badge badge-purple">${data.module}</span>
        </div>
        <div style="display:flex;justify-content:space-between;align-items:center">
            <span style="color:var(--text-muted)">Confidence</span>
            <div style="display:flex;align-items:center;gap:6px">
                <div class="progress-bar" style="width:80px"><div class="progress-fill" style="width:${conf*100}%;background:${confColor}"></div></div>
                <span style="font-weight:700;color:${confColor}">${(conf*100).toFixed(0)}%</span>
            </div>
        </div>
        ${data.intent ? `<div><span style="color:var(--text-muted)">Intent:</span> ${data.intent}</div>` : ''}
        ${data.actions?.length ? `<div><span style="color:var(--text-muted)">Actions:</span><div style="margin-top:4px">${data.actions.map(a => `<span class="badge badge-muted" style="margin:2px">${a}</span>`).join('')}</div></div>` : ''}
        ${data.execution_plan?.length ? `<div><span style="color:var(--text-muted)">Execution Plan:</span><ol style="margin:4px 0 0 16px;color:var(--text-secondary)">${data.execution_plan.map(s => `<li>${s}</li>`).join('')}</ol></div>` : ''}
        ${data.metadata?.processing_time_seconds ? `<div><span style="color:var(--text-muted)">Time:</span> ${data.metadata.processing_time_seconds}s</div>` : ''}
        ${data.metadata?.tokens ? `
        <div style="margin-top:8px;padding-top:8px;border-top:1px solid var(--border)">
            <div style="font-weight:600;font-size:11px;color:var(--text-muted);margin-bottom:6px">Token Usage</div>
            <div style="display:flex;justify-content:space-between"><span style="color:var(--text-muted)">LLM Calls</span><span style="font-weight:600">${data.metadata.tokens.llm_calls}</span></div>
            <div style="display:flex;justify-content:space-between"><span style="color:var(--text-muted)">Input Tokens</span><span>${data.metadata.tokens.input_tokens}</span></div>
            <div style="display:flex;justify-content:space-between"><span style="color:var(--text-muted)">Output Tokens</span><span>${data.metadata.tokens.output_tokens}</span></div>
            <div style="display:flex;justify-content:space-between"><span style="color:var(--text-muted)">Total Tokens</span><span style="font-weight:700">${data.metadata.tokens.total_tokens}</span></div>
            ${data.metadata.tokens.cost_usd > 0 ? `<div style="display:flex;justify-content:space-between"><span style="color:var(--text-muted)">Cost</span><span style="font-weight:600;color:var(--warning)">$${data.metadata.tokens.cost_usd.toFixed(4)}</span></div>` : ''}
        </div>` : ''}
    </div>`;
    lucide.createIcons();
}


// ═══════════════════════════════════════════════════
// PAGE: Cases
// ═══════════════════════════════════════════════════
function renderCases(el) {
    el.innerHTML = `
    <div class="section-header" style="margin-bottom:16px">
        <div style="display:flex;gap:8px">
            <button class="btn btn-sm ${!window._caseFilter?'btn-primary':'btn-secondary'}" onclick="window._caseFilter=null;navigateTo('cases')">All (${cases.length})</button>
            <button class="btn btn-sm ${window._caseFilter==='active'?'btn-primary':'btn-secondary'}" onclick="window._caseFilter='active';navigateTo('cases')">Active</button>
            <button class="btn btn-sm ${window._caseFilter==='pending'?'btn-primary':'btn-secondary'}" onclick="window._caseFilter='pending';navigateTo('cases')">Pending</button>
            <button class="btn btn-sm ${window._caseFilter==='closed'?'btn-primary':'btn-secondary'}" onclick="window._caseFilter='closed';navigateTo('cases')">Closed</button>
        </div>
    </div>
    <div class="card">
        <div class="table-wrapper"><table>
            <thead><tr><th>Case ID</th><th>Title</th><th>Client</th><th>Type</th><th>Status</th><th>Next Hearing</th><th>Advocate</th><th>Court</th></tr></thead>
            <tbody>
                ${cases.filter(c => !window._caseFilter || c.status === window._caseFilter).map(c => `<tr>
                    <td style="font-weight:600;color:var(--accent)">${c.case_id}</td>
                    <td style="color:var(--text-primary);max-width:200px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">${c.title}</td>
                    <td>${c.client_name}</td>
                    <td><span class="badge badge-muted">${c.case_type}</span></td>
                    <td>${statusBadge(c.status)}</td>
                    <td>${c.next_hearing || '—'}</td>
                    <td style="font-size:11px">${c.assigned_advocate}</td>
                    <td style="font-size:11px;max-width:150px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">${c.court}</td>
                </tr>`).join("")}
            </tbody>
        </table></div>
    </div>
    ${createModuleAIBar('cases')}`;
    lucide.createIcons();
}


// ═══════════════════════════════════════════════════
// PAGE: Clients
// ═══════════════════════════════════════════════════
function renderClients(el) {
    el.innerHTML = `
    <div class="section-header" style="margin-bottom:16px">
        <div class="section-title"><i data-lucide="users"></i> All Clients (${clients.length})</div>
        <button class="btn btn-primary btn-sm" onclick="navigateTo('documents')"><i data-lucide="file-scan"></i> Auto-fill Client Form</button>
    </div>
    <div class="card">
        <div class="table-wrapper"><table>
            <thead><tr><th>Client ID</th><th>Name</th><th>Type</th><th>PAN</th><th>GSTIN</th><th>Email</th><th>Status</th></tr></thead>
            <tbody>
                ${clients.map(c => `<tr>
                    <td style="font-weight:600;color:var(--accent)">${c.client_id}</td>
                    <td style="color:var(--text-primary)">${c.name}</td>
                    <td><span class="badge badge-muted">${c.type}</span></td>
                    <td style="font-family:monospace;font-size:11px">${c.pan}</td>
                    <td style="font-family:monospace;font-size:11px">${c.gstin || '—'}</td>
                    <td>${c.email}</td>
                    <td>${c.status === 'Active' ? '<span class="badge badge-success">Active</span>' : '<span class="badge badge-muted">Inactive</span>'}</td>
                </tr>`).join("")}
            </tbody>
        </table></div>
    </div>`;
}


// ═══════════════════════════════════════════════════
// PAGE: Billing
// ═══════════════════════════════════════════════════
function renderBilling(el) {
    const paid = invoices.filter(i => i.status === "paid");
    const pending = invoices.filter(i => i.status === "pending");
    const overdue = invoices.filter(i => i.status === "overdue");
    const totalPaid = paid.reduce((s, i) => s + i.total_amount, 0);
    const totalPending = pending.reduce((s, i) => s + i.total_amount, 0);
    const totalOverdue = overdue.reduce((s, i) => s + i.total_amount, 0);

    el.innerHTML = `
    <div class="grid grid-3" style="margin-bottom:20px">
        <div class="stat-card">
            <div class="stat-icon" style="background:var(--success-bg);color:var(--success)"><i data-lucide="check-circle"></i></div>
            <div class="stat-info"><div class="stat-label">Paid</div><div class="stat-value">₹${formatNum(totalPaid)}</div><div class="stat-change" style="color:var(--text-muted)">${paid.length} invoices</div></div>
        </div>
        <div class="stat-card">
            <div class="stat-icon" style="background:var(--warning-bg);color:var(--warning)"><i data-lucide="clock"></i></div>
            <div class="stat-info"><div class="stat-label">Pending</div><div class="stat-value">₹${formatNum(totalPending)}</div><div class="stat-change" style="color:var(--text-muted)">${pending.length} invoices</div></div>
        </div>
        <div class="stat-card">
            <div class="stat-icon" style="background:var(--danger-bg);color:var(--danger)"><i data-lucide="alert-circle"></i></div>
            <div class="stat-info"><div class="stat-label">Overdue</div><div class="stat-value">₹${formatNum(totalOverdue)}</div><div class="stat-change" style="color:var(--danger)">${overdue.length} invoices</div></div>
        </div>
    </div>

    <div class="card" style="margin-bottom:20px">
        <div class="card-header">
            <div class="card-title"><i data-lucide="receipt"></i> All Invoices</div>
            <button class="btn btn-primary btn-sm" onclick="navigateTo('chat');setTimeout(()=>{document.getElementById('chatInput').value='Create an invoice for CLIENT-001 for ₹50,000 for tax consultation';document.getElementById('chatLevel').value='mid';sendChat();},200)">
                <i data-lucide="plus"></i> Create Invoice via AI
            </button>
        </div>
        <div class="table-wrapper"><table>
            <thead><tr><th>Invoice</th><th>Client</th><th>Description</th><th>Amount</th><th>GST</th><th>Total</th><th>Status</th><th>Due Date</th></tr></thead>
            <tbody>
                ${invoices.map(i => `<tr>
                    <td style="font-weight:600;color:var(--accent)">${i.invoice_id}</td>
                    <td>${i.client_name}</td>
                    <td style="max-width:180px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">${i.description}</td>
                    <td>₹${formatNum(i.base_amount)}</td>
                    <td style="font-size:11px">₹${formatNum(i.gst_amount)} (${i.gst_rate}%)</td>
                    <td style="font-weight:600">₹${formatNum(i.total_amount)}</td>
                    <td>${statusBadge(i.status)}</td>
                    <td>${i.due_date}</td>
                </tr>`).join("")}
            </tbody>
        </table></div>
    </div>
    ${createModuleAIBar('billing')}`;
}


// ═══════════════════════════════════════════════════
// PAGE: Compliance
// ═══════════════════════════════════════════════════
function renderCompliance(el) {
    const records = compliance.records || [];
    const deadlines = compliance.deadlines || [];

    el.innerHTML = `
    <div class="grid grid-2" style="gap:20px;margin-bottom:24px">
        <!-- Compliance Calendar -->
        <div class="card">
            <div class="card-header">
                <div class="card-title"><i data-lucide="calendar"></i> Upcoming Deadlines</div>
                <button class="btn btn-sm btn-outline" onclick="navigateTo('chat');setTimeout(()=>{document.getElementById('chatInput').value='Show compliance calendar for next 60 days';document.getElementById('chatLevel').value='mid';sendChat();},200)"><i data-lucide="bot"></i> Ask AI</button>
            </div>
            ${deadlines.map(d => {
                const dt = new Date(d.date);
                const colors = {TDS:'var(--info)',GSTR1:'var(--warning)',GSTR3B:'var(--warning)',ITR:'var(--success)',Audit:'var(--danger)',PF:'var(--purple)'};
                return `<div class="deadline-item">
                    <div class="deadline-date"><div class="deadline-day">${dt.getDate()}</div><div class="deadline-month">${dt.toLocaleDateString('en',{month:'short'})}</div></div>
                    <div class="deadline-info"><div class="deadline-type" style="color:${colors[d.type]||'var(--info)'}">${d.type}</div><div class="deadline-desc">${d.description}</div></div>
                    <span class="badge badge-info">${d.status}</span>
                </div>`;
            }).join("")}
        </div>

        <!-- GST Compliance Records -->
        <div class="card">
            <div class="card-header">
                <div class="card-title"><i data-lucide="shield-check"></i> GST Compliance Status</div>
            </div>
            ${records.map(r => `
            <div style="margin-bottom:16px;padding-bottom:16px;border-bottom:1px solid var(--border)">
                <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px">
                    <div>
                        <div style="font-size:13px;font-weight:600">${r.gstin}</div>
                        <div style="font-size:11px;color:var(--text-muted)">FY ${r.financial_year}</div>
                    </div>
                    ${statusBadge(r.overall_status === 'compliant' ? 'active' : 'overdue')}
                </div>
                <div style="display:flex;flex-wrap:wrap;gap:4px">
                    ${r.gst_returns.map(g => `<span class="badge ${g.status==='filed'?'badge-success':g.status==='pending'?'badge-warning':'badge-danger'}" style="font-size:10px">${g.type} ${g.month.split(' ')[0]}: ${g.status}</span>`).join('')}
                </div>
                ${r.late_fees > 0 ? `<div style="margin-top:6px;font-size:11px;color:var(--danger)">Late fees: ₹${formatNum(r.late_fees)}</div>` : ''}
            </div>`).join("")}
        </div>
    </div>

    <!-- Audit Risk -->
    <div class="card">
        <div class="card-header">
            <div class="card-title"><i data-lucide="alert-triangle"></i> Tax Audit Risk Assessment</div>
            <button class="btn btn-sm btn-primary" onclick="navigateTo('chat');setTimeout(()=>{document.getElementById('chatInput').value='Calculate tax audit risk for CLIENT-001 for FY 2024-25';document.getElementById('chatLevel').value='mid';sendChat();},200)">
                <i data-lucide="bot"></i> Run Risk Assessment
            </button>
        </div>
        <div class="grid grid-2" style="gap:20px">
            ${auditRisk.map(ar => `
            <div style="padding:16px;background:var(--bg-hover);border-radius:var(--radius)">
                <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px">
                    <div><div style="font-size:14px;font-weight:600">${ar.client_name}</div><div style="font-size:11px;color:var(--text-muted)">FY ${ar.financial_year}</div></div>
                    <div class="risk-score" style="color:${ar.risk_score>=60?'var(--danger)':ar.risk_score>=40?'var(--warning)':'var(--success)'}">${ar.risk_score}</div>
                </div>
                <div class="risk-meter" style="margin-bottom:12px">
                    <div class="risk-bar"><div class="risk-fill" style="width:${ar.risk_score}%;background:${ar.risk_score>=60?'var(--danger)':ar.risk_score>=40?'var(--warning)':'var(--success)'}"></div></div>
                    <span class="badge ${ar.risk_level==='high'?'badge-danger':ar.risk_level==='medium'?'badge-warning':'badge-success'}">${ar.risk_level}</span>
                </div>
                <div style="display:flex;flex-direction:column;gap:6px">
                    ${ar.factors.map(f => `
                    <div style="display:flex;align-items:center;gap:8px;font-size:11px">
                        <div style="min-width:140px;color:var(--text-muted)">${f.parameter}</div>
                        <div class="progress-bar" style="flex:1"><div class="progress-fill" style="width:${f.score/f.max*100}%;background:${f.score>=7?'var(--danger)':f.score>=4?'var(--warning)':'var(--success)'}"></div></div>
                        <span style="min-width:30px;text-align:right;font-weight:600">${f.score}/${f.max}</span>
                    </div>`).join("")}
                </div>
            </div>`).join("")}
        </div>
    </div>
    ${createModuleAIBar('compliance')}`;
}


// ═══════════════════════════════════════════════════
// PAGE: Research
// ═══════════════════════════════════════════════════
function renderResearch(el) {
    el.innerHTML = `
    <div class="grid grid-2" style="gap:20px">
        <!-- Legal Query -->
        <div class="card">
            <div class="card-header"><div class="card-title"><i data-lucide="search"></i> Legal Research Query</div></div>
            <div class="form-group">
                <label class="form-label">Your Legal Question</label>
                <textarea class="form-textarea" id="researchQuery" rows="3" placeholder="e.g., Find Supreme Court precedents on Section 148 reassessment notice validity"></textarea>
            </div>
            <div class="form-group">
                <label class="form-label">Jurisdiction</label>
                <select class="form-select" id="researchJurisdiction">
                    <option value="all">All Courts</option>
                    <option value="supreme_court">Supreme Court</option>
                    <option value="high_court">High Courts</option>
                    <option value="itat">ITAT</option>
                    <option value="cestat">CESTAT</option>
                </select>
            </div>
            <button class="btn btn-primary" onclick="submitResearch()"><i data-lucide="search"></i> Search Legal Database</button>
        </div>

        <!-- Statute Lookup -->
        <div class="card">
            <div class="card-header"><div class="card-title"><i data-lucide="book-open"></i> Statute Section Lookup</div></div>
            <div class="form-group">
                <label class="form-label">Act</label>
                <select class="form-select" id="statuteAct">
                    <option value="income_tax_act">Income Tax Act, 1961</option>
                    <option value="gst_act">GST Act, 2017</option>
                    <option value="companies_act">Companies Act, 2013</option>
                    <option value="fema">FEMA, 1999</option>
                </select>
            </div>
            <div class="form-group">
                <label class="form-label">Section Number</label>
                <input class="form-input" id="statuteSection" placeholder="e.g., 148, 80C, 194A">
            </div>
            <button class="btn btn-primary" onclick="lookupStatute()"><i data-lucide="book-open"></i> Lookup Section</button>
        </div>
    </div>

    <!-- Quick Research Queries -->
    <div class="card" style="margin-top:20px">
        <div class="card-header"><div class="card-title"><i data-lucide="sparkles"></i> Quick Research Queries</div></div>
        <div style="display:flex;flex-wrap:wrap;gap:8px">
            ${sampleQueries.filter(q=>q.category==='Research').map(q => `
            <button class="btn btn-outline btn-sm" onclick="document.getElementById('researchQuery').value='${escHtml(q.query)}';submitResearch()">
                ${q.query.substring(0,50)}...
            </button>`).join("")}
        </div>
    </div>
    ${createModuleAIBar('research')}`;
}

window.submitResearch = function() {
    const query = document.getElementById("researchQuery")?.value;
    if (!query) return toast("Enter a research query", "error");
    navigateTo("chat");
    setTimeout(() => {
        document.getElementById("chatInput").value = query;
        document.getElementById("chatLevel").value = "high";
        sendChat();
    }, 200);
};

window.lookupStatute = function() {
    const act = document.getElementById("statuteAct")?.value;
    const section = document.getElementById("statuteSection")?.value;
    if (!section) return toast("Enter a section number", "error");
    navigateTo("chat");
    setTimeout(() => {
        document.getElementById("chatInput").value = `What does Section ${section} of ${act.replace(/_/g,' ')} say?`;
        document.getElementById("chatLevel").value = "high";
        sendChat();
    }, 200);
};


// ═══════════════════════════════════════════════════
// PAGE: Document Processor
// ═══════════════════════════════════════════════════
function renderDocuments(el) {
    const docTypes = systemInfo?.document_types || [];

    el.innerHTML = `
    <!-- Tab Switcher -->
    <div style="display:flex;gap:8px;margin-bottom:20px">
        <button class="btn btn-sm ${!window._docTab || window._docTab==='upload' ? 'btn-primary' : 'btn-secondary'}" onclick="window._docTab='upload';navigateTo('documents')"><i data-lucide="upload"></i> Upload & Auto-Fill</button>
        <button class="btn btn-sm ${window._docTab==='camera' ? 'btn-primary' : 'btn-secondary'}" onclick="window._docTab='camera';navigateTo('documents')"><i data-lucide="camera"></i> Camera Capture</button>
        <button class="btn btn-sm ${window._docTab==='saved' ? 'btn-primary' : 'btn-secondary'}" onclick="window._docTab='saved';navigateTo('documents')"><i data-lucide="save"></i> Saved Documents</button>
    </div>

    ${!window._docTab || window._docTab === 'upload' ? `
    <div class="grid grid-2" style="gap:20px;margin-bottom:24px">
        <!-- Upload Area -->
        <div class="card">
            <div class="card-header"><div class="card-title"><i data-lucide="upload"></i> Upload Documents</div></div>
            <div class="upload-area" id="uploadArea" onclick="document.getElementById('fileInput').click()">
                <i data-lucide="cloud-upload"></i>
                <p style="font-weight:600;color:var(--text-primary)">Click to upload or drag & drop</p>
                <p style="font-size:11px;margin-top:4px">Supported: JPG, PNG, WEBP, PDF</p>
            </div>
            <input type="file" id="fileInput" multiple accept=".jpg,.jpeg,.png,.webp,.pdf" style="display:none" onchange="handleFileSelect(this.files)">
            <div id="fileList" style="margin-top:12px"></div>
            <div class="form-group" style="margin-top:12px">
                <label class="form-label">Form Template</label>
                <select class="form-select" id="formTemplate">
                    <option value="client_form">Client Registration Form</option>
                </select>
            </div>
            <button class="btn btn-primary" onclick="processDocuments()" id="processBtn" disabled>
                <i data-lucide="file-scan"></i> Process & Auto-Fill
            </button>
        </div>

        <!-- Filled Form Preview -->
        <div class="card" id="formPreviewCard" style="display:none">
            <div class="card-header">
                <div class="card-title"><i data-lucide="file-check"></i> Auto-Filled Form</div>
                <div id="formConfidence"></div>
            </div>
            <div id="formPreview"></div>
        </div>

        <div class="card" id="noFormCard">
            <div class="empty-state">
                <i data-lucide="file-scan"></i>
                <h3>Upload Documents to Auto-Fill</h3>
                <p>Upload Aadhar, PAN, Passport, GST certificate etc. and the form will be auto-filled using AI.</p>
            </div>
        </div>
    </div>` : `
    <!-- Camera Capture Tab -->
    <div class="grid grid-2" style="gap:20px;margin-bottom:24px">
        <div class="card">
            <div class="card-header"><div class="card-title"><i data-lucide="camera"></i> Capture Document</div></div>
            <div style="position:relative;background:#000;border-radius:var(--radius);overflow:hidden;margin-bottom:12px">
                <video id="cameraFeed" autoplay playsinline style="width:100%;display:none;border-radius:var(--radius)"></video>
                <canvas id="cameraCanvas" style="display:none"></canvas>
                <div id="cameraPlaceholder" style="padding:60px;text-align:center;color:var(--text-muted)">
                    <i data-lucide="camera" style="width:48px;height:48px;margin-bottom:12px"></i>
                    <p>Click "Start Camera" to begin</p>
                </div>
                <img id="capturedImage" style="width:100%;display:none;border-radius:var(--radius)">
            </div>
            <div style="display:flex;gap:8px">
                <button class="btn btn-primary btn-sm" id="startCameraBtn" onclick="startCamera()"><i data-lucide="video"></i> Start Camera</button>
                <button class="btn btn-sm btn-outline" id="captureBtn" onclick="capturePhoto()" disabled><i data-lucide="camera"></i> Capture</button>
                <button class="btn btn-sm btn-outline" id="stopCameraBtn" onclick="stopCamera()" disabled><i data-lucide="video-off"></i> Stop</button>
            </div>
            <div style="margin-top:12px;padding-top:12px;border-top:1px solid var(--border)">
                <p style="font-size:12px;color:var(--text-muted);margin-bottom:8px">Or upload an image:</p>
                <input type="file" id="cameraFileInput" accept=".jpg,.jpeg,.png,.webp" onchange="handleCameraFile(this.files[0])" style="font-size:12px">
            </div>
        </div>

        <div class="card" id="cameraResultCard">
            <div class="card-header"><div class="card-title"><i data-lucide="file-check"></i> Classification Result</div></div>
            <div id="cameraResult" class="empty-state">
                <i data-lucide="scan-line"></i>
                <h3>No Document Captured</h3>
                <p>Capture or upload a document to classify and extract data.</p>
            </div>
        </div>
    </div>`}

    ${window._docTab === 'saved' ? `
    <!-- Saved Documents Tab -->
    <div class="card" style="margin-bottom:24px">
        <div class="card-header">
            <div class="card-title"><i data-lucide="save"></i> Auto-Saved Documents</div>
            <button class="btn btn-sm btn-outline" onclick="loadSavedDocs()"><i data-lucide="refresh-cw"></i> Refresh</button>
        </div>
        <div id="savedDocsList" class="empty-state">
            <i data-lucide="loader"></i>
            <p>Loading saved documents...</p>
        </div>
    </div>` : ''}

    <!-- Supported Document Types -->
    <div class="card">
        <div class="card-header"><div class="card-title"><i data-lucide="file-text"></i> Supported Document Types</div></div>
        <div class="grid grid-4">
            ${docTypes.map(d => `
            <div class="doc-type-card">
                <div class="doc-type-icon"><i data-lucide="${d.icon || 'file-text'}"></i></div>
                <div class="doc-type-name">${d.label}</div>
                <div class="doc-type-extracts">${d.extracts.join(', ')}</div>
            </div>`).join("")}
        </div>
    </div>`;

    // Auto-load saved docs when Saved tab is active
    if (window._docTab === 'saved') {
        setTimeout(() => loadSavedDocs(), 0);
    }
}

let selectedFiles = [];
window.handleFileSelect = function(files) {
    selectedFiles = Array.from(files);
    const list = document.getElementById("fileList");
    list.innerHTML = selectedFiles.map((f, i) => `
        <div style="display:flex;align-items:center;justify-content:space-between;padding:6px 10px;background:var(--bg-hover);border-radius:6px;margin-bottom:4px;font-size:12px">
            <div style="display:flex;align-items:center;gap:6px"><i data-lucide="file"></i> ${f.name}</div>
            <span style="color:var(--text-muted)">${(f.size/1024).toFixed(1)} KB</span>
        </div>
    `).join("");
    document.getElementById("processBtn").disabled = selectedFiles.length === 0;
    lucide.createIcons();
};

window.processDocuments = async function() {
    if (selectedFiles.length === 0) return;
    const btn = document.getElementById("processBtn");
    btn.disabled = true;
    btn.innerHTML = '<div class="spinner"></div> Processing...';

    const formData = new FormData();
    selectedFiles.forEach(f => formData.append("files", f));
    formData.append("form_template", document.getElementById("formTemplate").value);

    try {
        const res = await fetch("/process-documents", {
            method: "POST",
            headers: { "X-API-Key": API_KEY },
            body: formData,
        });
        const data = await res.json();
        showFilledForm(data);
    } catch (e) {
        toast("Document processing failed: " + e.message, "error");
    }
    btn.disabled = false;
    btn.innerHTML = '<i data-lucide="file-scan"></i> Process & Auto-Fill';
    lucide.createIcons();
};

function showFilledForm(data) {
    const preview = document.getElementById("formPreviewCard");
    const noForm = document.getElementById("noFormCard");
    if (!data.success) {
        toast(data.error || "Processing failed", "error");
        return;
    }
    noForm.style.display = "none";
    preview.style.display = "block";

    document.getElementById("formConfidence").innerHTML = `<span class="confidence" style="color:${data.overall_confidence>=.8?'var(--success)':data.overall_confidence>=.5?'var(--warning)':'var(--danger)'}"><i data-lucide="gauge"></i> ${(data.overall_confidence*100).toFixed(0)}%</span>`;

    const form = data.filled_form || {};
    const conf = data.confidence || {};
    document.getElementById("formPreview").innerHTML = `
        <div style="font-size:13px;margin-bottom:12px;display:flex;justify-content:space-between;align-items:center">
            <span style="color:var(--text-muted)">${data.form_name} · ${data.documents_processed} documents processed</span>
            ${data.doc_id ? `<span class="badge badge-success" style="font-size:10px"><i data-lucide="save"></i> Auto-saved: ${data.doc_id}</span>` : ''}
        </div>
        ${Object.entries(form).map(([k, v]) => `
        <div style="display:flex;align-items:center;padding:8px 0;border-bottom:1px solid var(--border)">
            <div style="min-width:120px;font-size:12px;color:var(--text-muted)">${k}</div>
            <div style="flex:1;font-size:13px;font-weight:500">${v || '<span style="color:var(--text-muted)">—</span>'}</div>
            <div style="font-size:11px;color:${(conf[k]||0)>=.8?'var(--success)':(conf[k]||0)>=.5?'var(--warning)':'var(--text-muted)'}">${conf[k] ? (conf[k]*100).toFixed(0)+'%' : ''}</div>
        </div>`).join("")}
        ${data.conflicts?.length ? `<div style="margin-top:12px"><div style="font-size:12px;font-weight:600;color:var(--danger);margin-bottom:6px">⚠ Conflicts Detected</div>${data.conflicts.map(c => `<div style="font-size:12px;padding:6px;background:var(--danger-bg);border-radius:4px;margin-bottom:4px">${c.message}</div>`).join('')}</div>` : ''}
        ${data.missing?.length ? `<div style="margin-top:12px"><div style="font-size:12px;font-weight:600;color:var(--warning);margin-bottom:6px">Missing Fields</div>${data.missing.map(m => `<span class="badge badge-warning" style="margin:2px">${m.label}</span>`).join('')}</div>` : ''}
    `;
    if (data.doc_id) {
        toast("Document auto-saved: " + data.doc_id, "success");
    }
    lucide.createIcons();

    // Auto-load saved docs when on saved tab
    if (window._docTab === 'saved') {
        setTimeout(() => loadSavedDocs(), 0);
    }
}

window.loadSavedDocs = async function() {
    const container = document.getElementById("savedDocsList");
    if (!container) return;
    try {
        const data = await api("/saved-documents");
        const docs = data.documents || [];
        if (docs.length === 0) {
            container.innerHTML = `<div class="empty-state"><i data-lucide="file-x"></i><h3>No Saved Documents</h3><p>Process some documents and they'll be auto-saved here.</p></div>`;
            lucide.createIcons();
            return;
        }
        container.innerHTML = `
            <div class="table-wrapper"><table>
                <thead><tr><th>Doc ID</th><th>Template</th><th>Files</th><th>Confidence</th><th>Saved At</th><th>Actions</th></tr></thead>
                <tbody>
                    ${docs.map(d => `<tr>
                        <td style="font-weight:600;color:var(--accent)">${d.doc_id}</td>
                        <td>${d.form_template || '—'}</td>
                        <td style="font-size:11px">${(d.files_processed || []).join(', ') || '—'}</td>
                        <td>${d.overall_confidence ? `<span style="color:${d.overall_confidence>=.8?'var(--success)':d.overall_confidence>=.5?'var(--warning)':'var(--danger)'}">${(d.overall_confidence*100).toFixed(0)}%</span>` : '—'}</td>
                        <td style="font-size:11px;color:var(--text-muted)">${d.saved_at || '—'}</td>
                        <td>
                            <button class="btn btn-sm btn-outline" onclick="viewSavedDoc('${d.doc_id}')" title="View"><i data-lucide="eye"></i></button>
                            <button class="btn btn-sm btn-outline" style="color:var(--danger)" onclick="deleteSavedDoc('${d.doc_id}')" title="Delete"><i data-lucide="trash-2"></i></button>
                        </td>
                    </tr>`).join('')}
                </tbody>
            </table></div>`;
        container.className = '';
        lucide.createIcons();
    } catch (e) {
        container.innerHTML = `<p style="color:var(--danger);font-size:12px">Failed to load: ${e.message}</p>`;
    }
};

window.viewSavedDoc = async function(docId) {
    // Find the view button for loading state
    const viewBtn = document.querySelector(`[onclick="viewSavedDoc('${docId}')"]`);
    if (viewBtn) { viewBtn.textContent = 'Loading…'; viewBtn.disabled = true; }

    try {
        const data = await api(`/saved-documents/${docId}`);
        if (!data || data.detail) throw new Error(data?.detail || "Not found");
        showDocumentModal(data);
    } catch (e) {
        // Show error in-place — NEVER redirect away
        toast("Could not load document: " + e.message, "error");
    } finally {
        if (viewBtn) { viewBtn.innerHTML = '<i data-lucide="eye"></i>'; viewBtn.disabled = false; lucide.createIcons(); }
    }
};

window.deleteSavedDoc = async function(docId) {
    if (!confirm(`Delete saved document ${docId}?`)) return;
    try {
        await api(`/saved-documents/${docId}`, { method: "DELETE" });
        toast("Document deleted", "success");
        loadSavedDocs();
    } catch (e) {
        toast("Delete failed: " + e.message, "error");
    }
};


// ═══════════════════════════════════════════════════
// PAGE: All Tools
// ═══════════════════════════════════════════════════
function renderTools(el) {
    const agentTools = systemInfo?.tools || {};
    const agents = systemInfo?.agents || {};

    el.innerHTML = `
    <div class="section-header" style="margin-bottom:16px">
        <div class="section-title"><i data-lucide="wrench"></i> Registered Tools (${systemInfo?.tool_summary?.total_tools || 0})</div>
    </div>
    ${Object.entries(agentTools).map(([agentKey, tools]) => `
    <div class="section" style="margin-bottom:24px">
        <div style="display:flex;align-items:center;gap:8px;margin-bottom:12px">
            <div style="width:24px;height:24px;border-radius:6px;background:${agents[agentKey]?.color || 'var(--accent)'}22;color:${agents[agentKey]?.color || 'var(--accent)'};display:flex;align-items:center;justify-content:center"><i data-lucide="${agents[agentKey]?.icon || 'wrench'}"></i></div>
            <span style="font-size:14px;font-weight:600">${agents[agentKey]?.name || agentKey}</span>
            <span class="badge badge-muted">${tools.length} tools</span>
        </div>
        <div class="grid grid-2">
            ${tools.map(t => `
            <div class="tool-card">
                <div class="tool-name">${t.name}</div>
                <div class="tool-desc">${t.description || t.type || 'Built-in tool'}</div>
                <div class="tool-params">
                    ${t.required_params.map(p => `<span class="tool-param required">${p}*</span>`).join('')}
                    ${t.params.filter(p=>!t.required_params.includes(p)).map(p => `<span class="tool-param">${p}</span>`).join('')}
                </div>
            </div>`).join("")}
        </div>
    </div>`).join("")}`;
}


// ═══════════════════════════════════════════════════
// PAGE: Pipeline View
// ═══════════════════════════════════════════════════
function renderPipeline(el) {
    const agents = systemInfo?.agents || {};

    el.innerHTML = `
    <div class="card" style="margin-bottom:24px">
        <div class="card-header"><div class="card-title"><i data-lucide="workflow"></i> Agent Pipeline Flow</div></div>
        <div class="pipeline-flow">
            <div class="pipeline-step">
                <div style="font-size:11px;color:var(--text-muted);margin-bottom:4px">INPUT</div>
                <div class="pipeline-node" style="background:var(--bg-hover)"><i data-lucide="message-square"></i></div>
                <div class="pipeline-label">User Query</div>
                <div class="pipeline-sublabel">PHP → /chat</div>
            </div>
            <div class="pipeline-arrow"><i data-lucide="chevron-right"></i></div>
            <div class="pipeline-step">
                <div style="font-size:11px;color:${agents.planner?.color}">STEP 1</div>
                <div class="pipeline-node" style="border-color:${agents.planner?.color};background:${agents.planner?.color}11"><i data-lucide="brain" style="color:${agents.planner?.color}"></i></div>
                <div class="pipeline-label">Planner</div>
                <div class="pipeline-sublabel">Intent → Route</div>
            </div>
            <div class="pipeline-arrow"><i data-lucide="chevron-right"></i></div>
            <div class="pipeline-step">
                <div style="font-size:11px;color:var(--info)">STEP 2</div>
                <div style="display:flex;gap:8px;flex-wrap:wrap">
                    <div class="pipeline-node" style="border-color:${agents.data?.color};background:${agents.data?.color}11;width:50px;height:50px;border-radius:12px"><i data-lucide="database" style="color:${agents.data?.color};width:20px;height:20px"></i></div>
                    <div class="pipeline-node" style="border-color:${agents.research?.color};background:${agents.research?.color}11;width:50px;height:50px;border-radius:12px"><i data-lucide="search" style="color:${agents.research?.color};width:20px;height:20px"></i></div>
                    <div class="pipeline-node" style="border-color:${agents.automation?.color};background:${agents.automation?.color}11;width:50px;height:50px;border-radius:12px"><i data-lucide="zap" style="color:${agents.automation?.color};width:20px;height:20px"></i></div>
                    <div class="pipeline-node" style="border-color:${agents.ca?.color};background:${agents.ca?.color}11;width:50px;height:50px;border-radius:12px"><i data-lucide="calculator" style="color:${agents.ca?.color};width:20px;height:20px"></i></div>
                    <div class="pipeline-node" style="border-color:${agents.advocate?.color};background:${agents.advocate?.color}11;width:50px;height:50px;border-radius:12px"><i data-lucide="gavel" style="color:${agents.advocate?.color};width:20px;height:20px"></i></div>
                </div>
                <div class="pipeline-label">Specialist Agent</div>
                <div class="pipeline-sublabel">Data / Research / Automation / CA / Advocate</div>
            </div>
            <div class="pipeline-arrow"><i data-lucide="chevron-right"></i></div>
            <div class="pipeline-step">
                <div style="font-size:11px;color:${agents.validator?.color}">STEP 3</div>
                <div class="pipeline-node" style="border-color:${agents.validator?.color};background:${agents.validator?.color}11"><i data-lucide="shield-check" style="color:${agents.validator?.color}"></i></div>
                <div class="pipeline-label">Validator</div>
                <div class="pipeline-sublabel">Verify → JSON</div>
            </div>
            <div class="pipeline-arrow"><i data-lucide="chevron-right"></i></div>
            <div class="pipeline-step">
                <div style="font-size:11px;color:var(--text-muted)">OUTPUT</div>
                <div class="pipeline-node" style="background:var(--bg-hover)"><i data-lucide="check-circle"></i></div>
                <div class="pipeline-label">Response</div>
                <div class="pipeline-sublabel">→ PHP Backend</div>
            </div>
        </div>
    </div>

    <!-- Model Tiers -->
    <div class="card" style="margin-bottom:24px">
        <div class="card-header">
            <div class="card-title"><i data-lucide="layers"></i> LLM Model Tiers (Dynamic)</div>
            <button class="btn btn-sm btn-primary" onclick="navigateTo('llmconfig')"><i data-lucide="settings"></i> Configure Models</button>
        </div>
        <div class="grid grid-3">
            ${Object.entries(systemInfo?.tiers || {}).map(([name, tier]) => `
            <div style="padding:16px;background:var(--bg-hover);border-radius:var(--radius)">
                <div style="display:flex;align-items:center;gap:8px;margin-bottom:10px">
                    <span class="badge ${name==='small'?'badge-info':name==='medium'?'badge-warning':'badge-purple'}" style="font-size:12px;padding:4px 12px">${name.toUpperCase()}</span>
                </div>
                <div style="font-size:13px;font-weight:600;margin-bottom:6px;font-family:monospace">${tier.primary}</div>
                <div style="font-size:11px;color:var(--text-muted);margin-bottom:8px">
                    Max tokens: ${tier.max_tokens} · Temp: ${tier.temperature}
                </div>
                <div style="font-size:11px;color:var(--text-muted)">Fallbacks:</div>
                <div style="display:flex;flex-direction:column;gap:2px;margin-top:4px">
                    ${tier.fallbacks.map(f => `<span style="font-size:11px;font-family:monospace;color:var(--text-secondary)">→ ${f}</span>`).join("")}
                </div>
                <div style="margin-top:10px;display:flex;flex-wrap:wrap;gap:4px">
                    ${tier.use_cases.map(u => `<span class="badge badge-muted" style="font-size:9px">${u}</span>`).join("")}
                </div>
            </div>`).join("")}
        </div>
    </div>

    <!-- Agent → Tier Mapping -->
    <div class="card">
        <div class="card-header"><div class="card-title"><i data-lucide="git-branch"></i> Agent → Tier Mapping</div></div>
        <div class="table-wrapper"><table>
            <thead><tr><th>Agent</th><th>Tier</th><th>Primary Model</th><th>Max Tokens</th><th>Use Cases</th></tr></thead>
            <tbody>
                ${Object.entries(systemInfo?.agent_tier_map || {}).map(([agent, tier]) => `<tr>
                    <td style="font-weight:600;color:${agents[agent]?.color || 'var(--text-primary)'}">${agents[agent]?.name || agent}</td>
                    <td><span class="badge ${tier==='small'?'badge-info':tier==='medium'?'badge-warning':'badge-purple'}">${tier}</span></td>
                    <td style="font-family:monospace;font-size:11px">${systemInfo.tiers[tier]?.primary}</td>
                    <td>${systemInfo.tiers[tier]?.max_tokens}</td>
                    <td style="font-size:11px">${systemInfo.tiers[tier]?.use_cases?.join(', ')}</td>
                </tr>`).join("")}
            </tbody>
        </table></div>
    </div>`;
}


// ═══════════════════════════════════════════════════
// PAGE: Configuration
// ═══════════════════════════════════════════════════
function renderConfig(el) {
    const cfg = systemInfo?.config || {};
    const modules = systemInfo?.modules || [];

    el.innerHTML = `
    <div class="grid grid-2" style="gap:20px;margin-bottom:24px">
        <div class="card">
            <div class="card-header"><div class="card-title"><i data-lucide="settings"></i> System Configuration</div></div>
            <div style="display:flex;flex-direction:column;gap:10px;font-size:13px">
                <div style="display:flex;justify-content:space-between;padding:8px 0;border-bottom:1px solid var(--border)">
                    <span style="color:var(--text-muted)">App Name</span><span style="font-weight:600">${systemInfo?.app_name}</span>
                </div>
                <div style="display:flex;justify-content:space-between;padding:8px 0;border-bottom:1px solid var(--border)">
                    <span style="color:var(--text-muted)">Version</span><span>${systemInfo?.version}</span>
                </div>
                <div style="display:flex;justify-content:space-between;padding:8px 0;border-bottom:1px solid var(--border)">
                    <span style="color:var(--text-muted)">Environment</span><span class="badge badge-warning">${systemInfo?.environment}</span>
                </div>
                <div style="display:flex;justify-content:space-between;padding:8px 0;border-bottom:1px solid var(--border)">
                    <span style="color:var(--text-muted)">Max Tokens</span><span>${cfg.max_tokens}</span>
                </div>
                <div style="display:flex;justify-content:space-between;padding:8px 0;border-bottom:1px solid var(--border)">
                    <span style="color:var(--text-muted)">Max Tool Iterations</span><span>${cfg.max_tool_iterations}</span>
                </div>
                <div style="display:flex;justify-content:space-between;padding:8px 0;border-bottom:1px solid var(--border)">
                    <span style="color:var(--text-muted)">Prompt Caching</span><span class="badge ${cfg.prompt_caching?'badge-success':'badge-danger'}">${cfg.prompt_caching?'Enabled':'Disabled'}</span>
                </div>
                <div style="display:flex;justify-content:space-between;padding:8px 0;border-bottom:1px solid var(--border)">
                    <span style="color:var(--text-muted)">Web Search</span><span class="badge ${cfg.web_search?'badge-success':'badge-danger'}">${cfg.web_search?'Enabled':'Disabled'}</span>
                </div>
            </div>
        </div>

        <div class="card">
            <div class="card-header"><div class="card-title"><i data-lucide="indian-rupee"></i> Budget Limits</div></div>
            <div style="display:flex;flex-direction:column;gap:16px;padding-top:8px">
                <div>
                    <div style="display:flex;justify-content:space-between;font-size:12px;margin-bottom:6px">
                        <span style="color:var(--text-muted)">Daily Budget</span>
                        <span style="font-weight:600">$${cfg.budget?.daily_usd} / day</span>
                    </div>
                    <div class="progress-bar" style="height:8px"><div class="progress-fill" style="width:10%;background:var(--success)"></div></div>
                </div>
                <div>
                    <div style="display:flex;justify-content:space-between;font-size:12px;margin-bottom:6px">
                        <span style="color:var(--text-muted)">Monthly Budget</span>
                        <span style="font-weight:600">$${cfg.budget?.monthly_usd} / month</span>
                    </div>
                    <div class="progress-bar" style="height:8px"><div class="progress-fill" style="width:5%;background:var(--info)"></div></div>
                </div>
            </div>
        </div>
    </div>

    <!-- Modules -->
    <div class="card">
        <div class="card-header"><div class="card-title"><i data-lucide="grid-3x3"></i> SaaS Modules (${modules.length})</div></div>
        <div class="grid grid-5">
            ${modules.map(m => `
            <div style="padding:14px;text-align:center;background:var(--bg-hover);border-radius:var(--radius)">
                <div style="width:36px;height:36px;margin:0 auto 8px;border-radius:8px;background:var(--accent-bg);display:flex;align-items:center;justify-content:center"><i data-lucide="${m.icon}" style="color:var(--accent);width:18px;height:18px"></i></div>
                <div style="font-size:12px;font-weight:600">${m.name}</div>
                <div style="font-size:10px;color:var(--text-muted);font-family:monospace">${m.id}</div>
            </div>`).join("")}
        </div>
    </div>`;
}


// ═══════════════════════════════════════════════════
// Camera Capture Helpers (used by Documents page)
// ═══════════════════════════════════════════════════
let cameraStream = null;

window.startCamera = async function() {
    try {
        cameraStream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: "environment" } });
        const video = document.getElementById("cameraFeed");
        video.srcObject = cameraStream;
        video.style.display = "block";
        document.getElementById("cameraPlaceholder").style.display = "none";
        document.getElementById("capturedImage").style.display = "none";
        document.getElementById("captureBtn").disabled = false;
        document.getElementById("stopCameraBtn").disabled = false;
        document.getElementById("startCameraBtn").disabled = true;
    } catch (e) {
        toast("Camera access denied: " + e.message, "error");
    }
};

window.stopCamera = function() {
    if (cameraStream) {
        cameraStream.getTracks().forEach(t => t.stop());
        cameraStream = null;
    }
    const video = document.getElementById("cameraFeed");
    if (video) video.style.display = "none";
    document.getElementById("cameraPlaceholder").style.display = "block";
    document.getElementById("captureBtn").disabled = true;
    document.getElementById("stopCameraBtn").disabled = true;
    document.getElementById("startCameraBtn").disabled = false;
};

window.capturePhoto = function() {
    const video = document.getElementById("cameraFeed");
    const canvas = document.getElementById("cameraCanvas");
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    canvas.getContext("2d").drawImage(video, 0, 0);
    const dataUrl = canvas.toDataURL("image/jpeg", 0.9);
    document.getElementById("capturedImage").src = dataUrl;
    document.getElementById("capturedImage").style.display = "block";
    video.style.display = "none";
    stopCamera();
    // Convert to file and send
    canvas.toBlob(blob => {
        const file = new File([blob], "capture.jpg", { type: "image/jpeg" });
        sendCapturedDocument(file);
    }, "image/jpeg", 0.9);
};

window.handleCameraFile = function(file) {
    if (!file) return;
    const reader = new FileReader();
    reader.onload = (e) => {
        document.getElementById("capturedImage").src = e.target.result;
        document.getElementById("capturedImage").style.display = "block";
        document.getElementById("cameraPlaceholder").style.display = "none";
        document.getElementById("cameraFeed").style.display = "none";
    };
    reader.readAsDataURL(file);
    sendCapturedDocument(file);
};

async function sendCapturedDocument(file) {
    const resultEl = document.getElementById("cameraResult");
    resultEl.innerHTML = '<div style="text-align:center;padding:40px"><div class="spinner"></div><p style="margin-top:12px;color:var(--text-muted)">Classifying document...</p></div>';
    try {
        const formData = new FormData();
        formData.append("file", file);
        const res = await fetch("/capture-document", {
            method: "POST",
            headers: { "X-API-Key": API_KEY },
            body: formData,
        });
        const data = await res.json();
        if (data.success) {
            resultEl.innerHTML = `
            <div style="display:flex;flex-direction:column;gap:12px">
                <div style="display:flex;justify-content:space-between;align-items:center">
                    <span class="badge badge-success" style="font-size:13px;padding:6px 16px">${data.doc_type || 'Unknown'}</span>
                    <span style="font-size:13px;font-weight:700;color:${(data.confidence||0)>=.8?'var(--success)':(data.confidence||0)>=.5?'var(--warning)':'var(--danger)'}">${((data.confidence||0)*100).toFixed(0)}% confidence</span>
                </div>
                ${data.doc_id ? `<div style="font-size:11px;padding:4px 10px;background:var(--success-bg);border-radius:4px;color:var(--success)">✓ Auto-saved: <strong>${data.doc_id}</strong></div>` : ''}
                ${data.extracted_data ? `
                <div style="font-size:12px;font-weight:600;color:var(--text-muted);margin-top:8px">Extracted Fields</div>
                ${Object.entries(data.extracted_data).map(([k,v]) => `
                <div style="display:flex;justify-content:space-between;padding:6px 0;border-bottom:1px solid var(--border);font-size:13px">
                    <span style="color:var(--text-muted)">${k}</span>
                    <span style="font-weight:500">${v || '—'}</span>
                </div>`).join('')}` : ''}
            </div>`;
        } else {
            resultEl.innerHTML = `<div style="text-align:center;padding:40px;color:var(--danger)"><i data-lucide="x-circle"></i><p style="margin-top:8px">${data.error || 'Classification failed'}</p></div>`;
        }
    } catch (e) {
        resultEl.innerHTML = `<div style="text-align:center;padding:40px;color:var(--danger)"><i data-lucide="x-circle"></i><p style="margin-top:8px">${e.message}</p></div>`;
    }
    lucide.createIcons();
}


// ═══════════════════════════════════════════════════
// PAGE: LLM Configuration
// ═══════════════════════════════════════════════════
// Provider → env var mapping for inline API key input in tier cards
const PROVIDER_KEY_MAP = {
    'gemini':     { env: 'GOOGLE_API_KEY',      label: 'Google API Key',      placeholder: 'AIzaSy...' },
    'anthropic':  { env: 'ANTHROPIC_API_KEY',   label: 'Anthropic API Key',   placeholder: 'sk-ant-...' },
    'openai':     { env: 'OPENAI_API_KEY',       label: 'OpenAI API Key',      placeholder: 'sk-...' },
    'openrouter': { env: 'OPENROUTER_API_KEY',   label: 'OpenRouter API Key',  placeholder: 'sk-or-...' },
    'groq':       { env: 'GROQ_API_KEY',         label: 'Groq API Key',        placeholder: 'gsk_...' },
    'deepseek':   { env: 'DEEPSEEK_API_KEY',     label: 'DeepSeek API Key',    placeholder: 'sk-...' },
    'mistral':    { env: 'MISTRAL_API_KEY',       label: 'Mistral API Key',     placeholder: 'mis...' },
};

function renderLLMConfig(el) {
    const cfg = llmConfig || {};
    const providers = cfg.providers || {};
    const tiers = cfg.tiers || {};
    const models = cfg.available_models || {};
    const catalog = cfg.full_catalog || models;

    // Build flat model list for tier dropdowns
    const allModels = [];
    Object.entries(catalog).forEach(([prov, mList]) => {
        (mList||[]).forEach(m => allModels.push({ model: m, provider: prov }));
    });

    el.innerHTML = `
    <!-- Model Tier Configuration (API key inline per tier) -->
    <div class="card" style="margin-bottom:24px">
        <div class="card-header">
            <div class="card-title"><i data-lucide="layers"></i> Model Tier Configuration</div>
            <div style="display:flex;align-items:center;gap:8px">
                <span style="font-size:11px;color:var(--text-muted)">Choose Provider → enter API key → Apply</span>
                <button class="btn btn-sm btn-outline" onclick="refreshLLMData().then(()=>navigateTo('llmconfig'))"><i data-lucide="refresh-cw"></i> Refresh</button>
            </div>
        </div>
        <div class="grid grid-3" style="gap:16px">
            ${Object.entries(tiers).map(([name, tier]) => {
                let currentProv = '';
                Object.entries(catalog).forEach(([pk, ml]) => {
                    if ((ml||[]).includes(tier.primary)) currentProv = pk;
                });
                const keyInfo = PROVIDER_KEY_MAP[currentProv];
                const providerEnabled = currentProv && providers[currentProv]?.enabled;
                return `
            <div style="padding:16px;background:var(--bg-hover);border-radius:var(--radius)">
                <div style="display:flex;align-items:center;gap:8px;margin-bottom:12px">
                    <span class="badge ${name==='small'?'badge-info':name==='medium'?'badge-warning':'badge-purple'}" style="font-size:13px;padding:4px 14px">${name.toUpperCase()}</span>
                    <span style="font-size:11px;color:var(--text-muted)">${tier.max_tokens} tokens</span>
                </div>

                <!-- Step 1: Choose Provider -->
                <div style="margin-bottom:8px">
                    <label style="font-size:11px;color:var(--text-muted)">① Choose Provider</label>
                    <select class="form-select" id="tier_provider_${name}" style="font-size:11px;margin-top:3px" onchange="updateTierModelOptions('${name}')">
                        <option value="">-- All Providers --</option>
                        ${Object.entries(providers).map(([pk, pp]) => `<option value="${pk}" ${pk===currentProv?'selected':''}>${pp.display_name} (${(catalog[pk]||[]).length})</option>`).join("")}
                    </select>
                </div>

                <!-- Step 2: Choose Model -->
                <div style="margin-bottom:8px">
                    <label style="font-size:11px;color:var(--text-muted)">② Choose Model</label>
                    <select class="form-select" id="tier_primary_${name}" style="font-size:10px;margin-top:3px;font-family:monospace">
                        ${(currentProv ? (catalog[currentProv]||[]) : allModels.map(m=>m.model)).map(m => `<option value="${m}" ${m === tier.primary ? 'selected' : ''}>${m}</option>`).join("")}
                    </select>
                </div>

                <!-- Step 3: API Key (inline, provider-specific) -->
                <div id="api_key_section_${name}" style="margin-bottom:8px">
                    ${keyInfo ? `
                    <label style="font-size:11px;color:var(--text-muted)">③ ${keyInfo.label}</label>
                    <div style="display:flex;gap:6px;margin-top:3px">
                        <input type="password" id="tier_apikey_${name}" placeholder="${keyInfo.placeholder}"
                            style="flex:1;padding:5px 8px;background:var(--bg-card);border:1px solid var(--border);border-radius:6px;color:var(--text-primary);font-size:11px;font-family:monospace">
                        <span style="font-size:10px;color:${providerEnabled ? 'var(--success)' : 'var(--text-muted)'};align-self:center;white-space:nowrap">${providerEnabled ? '✓ Active' : 'No Key'}</span>
                    </div>` : `<div style="font-size:10px;color:var(--text-muted)">③ Select a provider to enter API key</div>`}
                </div>

                <!-- Current -->
                <div style="font-size:10px;color:var(--text-muted);margin-bottom:6px">
                    Current: <span style="font-family:monospace;color:var(--accent)">${tier.primary}</span>
                </div>
                <div style="margin-bottom:8px">
                    <label style="font-size:11px;color:var(--text-muted)">Fallbacks</label>
                    <div style="display:flex;flex-direction:column;gap:2px;margin-top:2px">
                        ${(tier.fallbacks||[]).map(f => `<span style="font-size:10px;font-family:monospace;color:var(--text-secondary)">→ ${f}</span>`).join("") || '<span style="font-size:10px;color:var(--text-muted)">Auto-fallback via OpenRouter</span>'}
                    </div>
                </div>
                <div style="display:flex;flex-wrap:wrap;gap:3px;margin-bottom:8px">
                    ${(tier.use_cases||[]).map(u => `<span class="badge badge-muted" style="font-size:8px">${u}</span>`).join("")}
                </div>
                <button class="btn btn-sm btn-primary" style="width:100%" onclick="updateTierModel('${name}')"><i data-lucide="save"></i> Apply Model</button>
            </div>`;
            }).join("")}
        </div>
    </div>

    <!-- Agent→Tier Mapping -->
    <div class="card">
        <div class="card-header"><div class="card-title"><i data-lucide="git-branch"></i> Agent → Tier → Model Mapping</div></div>
        <div class="table-wrapper"><table>
            <thead><tr><th>Agent</th><th>Tier</th><th>Primary Model</th><th>Fallbacks</th><th>Max Tokens</th></tr></thead>
            <tbody>
                ${Object.entries(cfg.agent_tier_map || {}).map(([agent, tier]) => {
                    const ai = (systemInfo?.agents||{})[agent] || {};
                    const t = tiers[tier] || {};
                    return `<tr>
                        <td><span style="font-weight:600;color:${ai.color || 'var(--text-primary)'}">${ai.name || agent}</span></td>
                        <td><span class="badge ${tier==='small'?'badge-info':tier==='medium'?'badge-warning':'badge-purple'}">${tier}</span></td>
                        <td style="font-family:monospace;font-size:11px">${t.primary || '—'}</td>
                        <td style="font-size:10px;font-family:monospace;color:var(--text-muted)">${(t.fallbacks||[]).slice(0,2).join(' → ') || '—'}${(t.fallbacks||[]).length>2?' ...':''}</td>
                        <td>${t.max_tokens || '—'}</td>
                    </tr>`;
                }).join("")}
            </tbody>
        </table></div>
    </div>`;
}

// Update model dropdown + API key section when provider changes in tier config
window.updateTierModelOptions = function(tier) {
    const provSelect = document.getElementById(`tier_provider_${tier}`);
    const modelSelect = document.getElementById(`tier_primary_${tier}`);
    const keySection = document.getElementById(`api_key_section_${tier}`);
    const cfg = llmConfig || {};
    const catalog = cfg.full_catalog || cfg.available_models || {};
    const providers = cfg.providers || {};
    const selectedProv = provSelect?.value;

    // Update model list
    let modelList = [];
    if (selectedProv && catalog[selectedProv]) {
        modelList = catalog[selectedProv];
    } else {
        Object.values(catalog).forEach(ml => modelList.push(...(ml||[])));
    }
    modelSelect.innerHTML = modelList.map(m => `<option value="${m}">${m}</option>`).join('');

    // Update inline API key section
    if (keySection) {
        const keyInfo = PROVIDER_KEY_MAP[selectedProv];
        const providerEnabled = selectedProv && providers[selectedProv]?.enabled;
        if (keyInfo) {
            keySection.innerHTML = `
                <label style="font-size:11px;color:var(--text-muted)">③ ${keyInfo.label}</label>
                <div style="display:flex;gap:6px;margin-top:3px">
                    <input type="password" id="tier_apikey_${tier}" placeholder="${keyInfo.placeholder}"
                        style="flex:1;padding:5px 8px;background:var(--bg-card);border:1px solid var(--border);border-radius:6px;color:var(--text-primary);font-size:11px;font-family:monospace">
                    <span style="font-size:10px;color:${providerEnabled ? 'var(--success)' : 'var(--text-muted)'};align-self:center;white-space:nowrap">${providerEnabled ? '✓ Active' : 'No Key'}</span>
                </div>`;
        } else {
            keySection.innerHTML = `<div style="font-size:10px;color:var(--text-muted)">③ Select a provider to enter API key</div>`;
        }
    }
};

window.setProviderKey = async function(provider) {
    const input = document.getElementById(`apikey_${provider}`);
    const key = input?.value?.trim();
    if (!key || key.length < 10) return toast("Enter a valid API key (min 10 chars)", "error");
    try {
        const res = await fetch("/dashboard/llm-config/api-key", {
            method: "POST",
            headers: { "Content-Type": "application/json", "X-API-Key": API_KEY },
            body: JSON.stringify({ provider, api_key: key }),
        });
        const data = await res.json();
        if (data.success) {
            toast(`${provider} API key set — provider enabled!`, "success");
            await refreshLLMData();
            navigateTo("llmconfig");
        } else {
            toast(data.detail || "Failed to set key", "error");
        }
    } catch (e) {
        toast("Error: " + e.message, "error");
    }
};

window.updateTierModel = async function(tier) {
    const select = document.getElementById(`tier_primary_${tier}`);
    const primary = select?.value;
    if (!primary) return toast("Select a model", "error");

    const provSelect = document.getElementById(`tier_provider_${tier}`);
    const selectedProv = provSelect?.value;
    const keyInfo = PROVIDER_KEY_MAP[selectedProv];
    const apiKeyInput = document.getElementById(`tier_apikey_${tier}`);
    const apiKeyValue = apiKeyInput?.value?.trim();

    try {
        // Save API key first if provided
        if (keyInfo && apiKeyValue && apiKeyValue.length >= 10) {
            const keyRes = await fetch("/dashboard/llm-config/api-key", {
                method: "POST",
                headers: { "Content-Type": "application/json", "X-API-Key": API_KEY },
                body: JSON.stringify({ provider: selectedProv, api_key: apiKeyValue }),
            });
            const keyData = await keyRes.json();
            if (!keyData.success) {
                toast(keyData.detail || "Failed to save API key", "error");
                return;
            }
        }

        // Apply model tier
        const res = await fetch("/dashboard/llm-config/tier", {
            method: "POST",
            headers: { "Content-Type": "application/json", "X-API-Key": API_KEY },
            body: JSON.stringify({ tier, primary, fallbacks: [] }),
        });
        const data = await res.json();
        if (data.success) {
            toast(`${tier.toUpperCase()} tier → ${primary.split('/').pop()}`, "success");
            await refreshLLMData();
            navigateTo("llmconfig");
        } else {
            toast(data.detail || "Failed to update tier", "error");
        }
    } catch (e) {
        toast("Error: " + e.message, "error");
    }
};

window.refreshLLMData = async function() {
    try {
        const [llm, ts, ph] = await Promise.all([
            api("/dashboard/llm-config"),
            api("/dashboard/token-stats"),
            api("/dashboard/provider-health"),
        ]);
        llmConfig = llm;
        tokenStats = ts;
        providerHealth = ph;
    } catch (e) {
        toast("Refresh failed", "error");
    }
};


// ═══════════════════════════════════════════════════
// PAGE: Token Usage
// ═══════════════════════════════════════════════════
function renderTokens(el) {
    const stats = tokenStats || {};
    const requests = stats.recent_requests || [];
    const byAgent = stats.by_agent || {};
    const byModel = stats.by_model || {};

    el.innerHTML = `
    <!-- Summary Stats -->
    <div class="grid grid-4" style="margin-bottom:24px">
        <div class="stat-card">
            <div class="stat-icon" style="background:var(--accent-bg);color:var(--accent)"><i data-lucide="activity"></i></div>
            <div class="stat-info"><div class="stat-label">Total Requests</div><div class="stat-value">${stats.total_requests || 0}</div></div>
        </div>
        <div class="stat-card">
            <div class="stat-icon" style="background:var(--info-bg);color:var(--info)"><i data-lucide="arrow-up"></i></div>
            <div class="stat-info"><div class="stat-label">Input Tokens</div><div class="stat-value">${formatNum(stats.total_input_tokens || 0)}</div></div>
        </div>
        <div class="stat-card">
            <div class="stat-icon" style="background:var(--success-bg);color:var(--success)"><i data-lucide="arrow-down"></i></div>
            <div class="stat-info"><div class="stat-label">Output Tokens</div><div class="stat-value">${formatNum(stats.total_output_tokens || 0)}</div></div>
        </div>
        <div class="stat-card">
            <div class="stat-icon" style="background:var(--warning-bg);color:var(--warning)"><i data-lucide="indian-rupee"></i></div>
            <div class="stat-info"><div class="stat-label">Total Cost</div><div class="stat-value">$${(stats.total_cost || 0).toFixed(4)}</div></div>
        </div>
    </div>

    <div class="grid grid-2" style="gap:20px;margin-bottom:24px">
        <!-- Usage by Agent -->
        <div class="card">
            <div class="card-header"><div class="card-title"><i data-lucide="bot"></i> Usage by Agent</div></div>
            ${Object.keys(byAgent).length === 0 ? '<div style="padding:20px;text-align:center;color:var(--text-muted)">No agent usage data yet</div>' :
            Object.entries(byAgent).map(([agent, data]) => {
                const ai = (systemInfo?.agents||{})[agent] || {};
                return `
                <div style="display:flex;align-items:center;gap:12px;padding:10px 0;border-bottom:1px solid var(--border)">
                    <div style="width:28px;height:28px;border-radius:6px;background:${ai.color || 'var(--accent)'}22;color:${ai.color || 'var(--accent)'};display:flex;align-items:center;justify-content:center"><i data-lucide="${ai.icon || 'bot'}"></i></div>
                    <div style="flex:1">
                        <div style="font-size:13px;font-weight:600">${ai.name || agent}</div>
                        <div style="font-size:11px;color:var(--text-muted)">${data.requests} requests · ${formatNum(data.total_tokens || 0)} tokens</div>
                    </div>
                    <span style="font-size:12px;font-weight:600;color:var(--warning)">$${(data.cost || 0).toFixed(4)}</span>
                </div>`;
            }).join("")}
        </div>

        <!-- Usage by Model -->
        <div class="card">
            <div class="card-header"><div class="card-title"><i data-lucide="cpu"></i> Usage by Model</div></div>
            ${Object.keys(byModel).length === 0 ? '<div style="padding:20px;text-align:center;color:var(--text-muted)">No model usage data yet</div>' :
            Object.entries(byModel).map(([model, data]) => `
                <div style="display:flex;align-items:center;gap:12px;padding:10px 0;border-bottom:1px solid var(--border)">
                    <div style="flex:1">
                        <div style="font-size:12px;font-weight:600;font-family:monospace">${model}</div>
                        <div style="font-size:11px;color:var(--text-muted)">${data.requests} requests</div>
                    </div>
                    <span style="font-size:12px;font-weight:600;color:var(--warning)">$${(data.cost || 0).toFixed(4)}</span>
                </div>`).join("")}
        </div>
    </div>

    <!-- Recent Requests Table -->
    <div class="card">
        <div class="card-header">
            <div class="card-title"><i data-lucide="list"></i> Recent Requests (${requests.length})</div>
            <button class="btn btn-sm btn-outline" onclick="refreshLLMData().then(()=>navigateTo('tokens'))"><i data-lucide="refresh-cw"></i> Refresh</button>
        </div>
        ${requests.length === 0 ? '<div style="padding:30px;text-align:center;color:var(--text-muted)">No requests recorded yet. Send a chat message to see token usage.</div>' : `
        <div class="table-wrapper"><table>
            <thead><tr><th>Time</th><th>Agent</th><th>Model</th><th>Input</th><th>Output</th><th>Cost</th></tr></thead>
            <tbody>
                ${requests.slice().reverse().map(r => `<tr>
                    <td style="font-size:11px;white-space:nowrap">${new Date(r.timestamp).toLocaleTimeString()}</td>
                    <td><span class="badge badge-muted">${r.agent || '—'}</span></td>
                    <td style="font-family:monospace;font-size:10px;max-width:150px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">${r.model}</td>
                    <td style="text-align:right">${formatNum(r.input_tokens)}</td>
                    <td style="text-align:right">${formatNum(r.output_tokens)}</td>
                    <td style="text-align:right;font-weight:600;color:var(--warning)">$${(r.cost||0).toFixed(4)}</td>
                </tr>`).join("")}
            </tbody>
        </table></div>`}
    </div>`;
}


// ═══════════════════════════════════════════════════
// PAGE: A2A Bus
// ═══════════════════════════════════════════════════
function renderA2A(el) {
    const log = a2aLog || {};
    const agents = log.registered_agents || [];
    const messages = log.messages || [];
    const byAgent = log.by_agent || {};

    el.innerHTML = `
    <!-- Stats Bar -->
    <div class="grid grid-4" style="margin-bottom:24px">
        <div class="stat-card">
            <div class="stat-icon" style="background:var(--accent-bg);color:var(--accent)"><i data-lucide="radio"></i></div>
            <div class="stat-info"><div class="stat-label">Registered Agents</div><div class="stat-value">${agents.length}</div></div>
        </div>
        <div class="stat-card">
            <div class="stat-icon" style="background:var(--info-bg);color:var(--info)"><i data-lucide="message-square"></i></div>
            <div class="stat-info"><div class="stat-label">Total Messages</div><div class="stat-value">${log.total_messages || 0}</div></div>
        </div>
        <div class="stat-card">
            <div class="stat-icon" style="background:var(--warning-bg);color:var(--warning)"><i data-lucide="broadcast"></i></div>
            <div class="stat-info"><div class="stat-label">Broadcasts</div><div class="stat-value">${log.total_broadcasts || 0}</div></div>
        </div>
        <div class="stat-card">
            <div class="stat-icon" style="background:var(--success-bg);color:var(--success)"><i data-lucide="activity"></i></div>
            <div class="stat-info"><div class="stat-label">Log Entries</div><div class="stat-value">${messages.length}</div></div>
        </div>
    </div>

    <!-- Registered Agents + Per-Agent Stats -->
    <div class="card" style="margin-bottom:24px">
        <div class="card-header">
            <div class="card-title"><i data-lucide="radio"></i> Agent Communication Stats</div>
            <button class="btn btn-sm btn-outline" onclick="refreshA2ALog()"><i data-lucide="refresh-cw"></i> Refresh</button>
        </div>
        <div style="display:flex;flex-wrap:wrap;gap:8px;margin-bottom:16px">
            ${agents.map(a => {
                const ai = (systemInfo?.agents||{})[a] || {};
                return `<div style="display:flex;align-items:center;gap:6px;padding:6px 12px;background:var(--bg-hover);border-radius:8px;border:1px solid var(--border)">
                    <div style="width:8px;height:8px;border-radius:50%;background:var(--success)"></div>
                    <span style="font-size:12px;font-weight:600;color:${ai.color || 'var(--text-primary)'}">${ai.name || a}</span>
                </div>`;
            }).join("")}
            ${agents.length === 0 ? '<span style="color:var(--text-muted)">No agents registered yet</span>' : ''}
        </div>
        ${Object.keys(byAgent).length > 0 ? `
        <div class="table-wrapper"><table>
            <thead><tr><th>Agent</th><th>Sent</th><th>Received</th><th>Errors</th></tr></thead>
            <tbody>
                ${Object.entries(byAgent).map(([agent, stats]) => {
                    const ai = (systemInfo?.agents||{})[agent] || {};
                    return `<tr>
                        <td><span style="font-weight:600;color:${ai.color || 'var(--text-primary)'}">${ai.name || agent}</span></td>
                        <td>${stats.sent || 0}</td>
                        <td>${stats.received || 0}</td>
                        <td><span style="color:${(stats.errors||0)>0?'var(--danger)':'var(--text-muted)'}">${stats.errors || 0}</span></td>
                    </tr>`;
                }).join("")}
            </tbody>
        </table></div>` : '<div style="padding:12px;text-align:center;color:var(--text-muted);font-size:12px">No inter-agent communication yet. Stats appear after agents exchange messages.</div>'}
    </div>

    <!-- Message Log -->
    <div class="card">
        <div class="card-header"><div class="card-title"><i data-lucide="message-square"></i> Message Log (${messages.length})</div></div>
        ${messages.length === 0 ? '<div style="padding:40px;text-align:center;color:var(--text-muted)"><i data-lucide="radio"></i><p style="margin-top:12px">No inter-agent messages yet. Messages appear when agents communicate during query processing.</p></div>' : `
        <div style="display:flex;flex-direction:column;gap:8px;max-height:600px;overflow-y:auto">
            ${messages.slice().reverse().map(m => `
            <div style="padding:12px;background:var(--bg-hover);border-radius:var(--radius);border-left:3px solid ${
                m.msg_type==='request'?'var(--info)':m.msg_type==='response'?'var(--success)':m.msg_type==='broadcast'?'var(--warning)':'var(--text-muted)'}">
                <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px">
                    <div style="display:flex;align-items:center;gap:8px">
                        <span class="badge ${m.msg_type==='request'?'badge-info':m.msg_type==='response'?'badge-success':m.msg_type==='broadcast'?'badge-warning':'badge-muted'}">${m.msg_type}</span>
                        <span style="font-size:12px;font-weight:600">${m.from_agent}</span>
                        <span style="color:var(--text-muted)">→</span>
                        <span style="font-size:12px;font-weight:600">${m.to_agent || 'all'}</span>
                    </div>
                    <span style="font-size:10px;color:var(--text-muted)">${new Date(m.timestamp).toLocaleTimeString()}</span>
                </div>
                <div style="font-size:12px;color:var(--text-secondary);word-break:break-word">${typeof m.content === 'string' ? m.content : JSON.stringify(m.content).substring(0, 200)}</div>
            </div>`).join("")}
        </div>`}
    </div>`;
}

window.refreshA2ALog = async function() {
    try {
        a2aLog = await api("/dashboard/a2a-log");
        toast("A2A log refreshed", "success");
        navigateTo("a2a");
    } catch (e) {
        toast("Refresh failed", "error");
    }
};


// ═══════════════════════════════════════════════════
// Utility Functions
// ═══════════════════════════════════════════════════
function formatNum(n) {
    if (n >= 100000) return (n / 100000).toFixed(1) + 'L';
    if (n >= 1000) return n.toLocaleString('en-IN');
    return n;
}

function statusBadge(status) {
    const map = {
        active: 'badge-success', paid: 'badge-success', filed: 'badge-success', compliant: 'badge-success',
        pending: 'badge-warning', upcoming: 'badge-info',
        closed: 'badge-muted', inactive: 'badge-muted',
        overdue: 'badge-danger', at_risk: 'badge-danger', late: 'badge-danger',
    };
    return `<span class="badge ${map[status] || 'badge-muted'}">${status}</span>`;
}

function escHtml(s) { return s.replace(/'/g, "\\'").replace(/"/g, "&quot;"); }

// ── Enhanced response formatter with legal highlighting ──────────────────
function formatResponse(text) {
    let html = text;

    // Bold **text**
    html = html.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
    // Italic *text*
    html = html.replace(/\*(.*?)\*/g, '<em>$1</em>');
    // Inline code
    html = html.replace(/`(.*?)`/g, '<code style="background:var(--bg-hover);padding:1px 4px;border-radius:3px;font-size:0.9em">$1</code>');

    // Legal citations — e.g. (2019) 4 ITR 210, 2021 ITR 450
    html = html.replace(
        /\(\d{4}\)\s+\d+\s+(?:ITR|SCC|SCR|AIR|GSTR|GST)\s+\d+/g,
        '<span class="citation">$&</span>'
    );
    // Section references — "Section 148", "Sec. 80C", "s.44AB"
    html = html.replace(
        /\b(?:Section|Sec\.|s\.)\s*\d+[A-Z]*/gi,
        '<span class="section-ref">$&</span>'
    );
    // ₹ / INR amounts
    html = html.replace(
        /₹[\d,]+(?:\.\d{1,2})?/g,
        '<span class="amount">$&</span>'
    );
    html = html.replace(
        /INR\s+[\d,]+(?:\.\d{1,2})?/gi,
        '<span class="amount">$&</span>'
    );
    // Dates YYYY-MM-DD
    html = html.replace(
        /\b\d{4}-\d{2}-\d{2}\b/g,
        '<span class="date-ref">$&</span>'
    );

    // Bullet / numbered lists
    html = html.replace(/^(\s*[-•]\s+.+(\n|$))+/gm, match => {
        const items = match.trim().split('\n').map(l => `<li>${l.replace(/^\s*[-•]\s+/, '')}</li>`).join('');
        return `<ul style="margin:4px 0 4px 16px;padding:0">${items}</ul>`;
    });
    html = html.replace(/^(\s*\d+\.\s+.+(\n|$))+/gm, match => {
        const items = match.trim().split('\n').map(l => `<li>${l.replace(/^\s*\d+\.\s+/, '')}</li>`).join('');
        return `<ol style="margin:4px 0 4px 16px;padding:0">${items}</ol>`;
    });

    // Line breaks
    html = html.replace(/\n/g, '<br>');

    return html;
}

// ── Document Detail Modal (for viewSavedDoc) ─────────────────────────────
function showDocumentModal(doc) {
    // Remove any existing modal
    document.querySelector('.doc-modal-overlay')?.remove();

    const fields = doc.filled_form || doc.extracted_fields || {};
    const fieldsHtml = Object.entries(fields).length
        ? Object.entries(fields).map(([k, v]) => `
            <div style="display:flex;padding:7px 0;border-bottom:1px solid var(--border);font-size:13px">
                <span style="min-width:140px;color:var(--text-muted)">${k}</span>
                <span style="font-weight:500">${v || '<em style="color:var(--text-muted)">—</em>'}</span>
            </div>`).join('')
        : '<p style="color:var(--text-muted);font-size:13px">No extracted fields available.</p>';

    const modal = document.createElement('div');
    modal.className = 'doc-modal-overlay';
    modal.style.cssText = 'position:fixed;inset:0;background:rgba(0,0,0,0.6);z-index:1000;display:flex;align-items:center;justify-content:center;padding:20px';
    modal.innerHTML = `
        <div style="background:var(--bg-card);border-radius:var(--radius);border:1px solid var(--border);width:100%;max-width:560px;max-height:80vh;overflow:hidden;display:flex;flex-direction:column">
            <div style="padding:16px 20px;border-bottom:1px solid var(--border);display:flex;align-items:center;justify-content:space-between">
                <div>
                    <div style="font-size:15px;font-weight:700">${doc.doc_id}</div>
                    <div style="font-size:11px;color:var(--text-muted);margin-top:2px">
                        Source: ${doc.source || 'upload'} · Saved: ${doc.saved_at || '—'}
                    </div>
                </div>
                <button onclick="document.querySelector('.doc-modal-overlay')?.remove()" 
                        style="background:var(--bg-hover);border:none;border-radius:6px;padding:4px 10px;cursor:pointer;color:var(--text-muted);font-size:16px">✕</button>
            </div>
            <div style="padding:16px 20px;overflow-y:auto;flex:1">
                <div style="display:flex;gap:16px;margin-bottom:16px;font-size:12px">
                    <span><strong>Template:</strong> ${doc.form_template || '—'}</span>
                    <span><strong>Files:</strong> ${(doc.files_processed || []).join(', ') || '—'}</span>
                    <span><strong>Confidence:</strong> ${doc.overall_confidence ? Math.round(doc.overall_confidence * 100) + '%' : '—'}</span>
                </div>
                ${fieldsHtml}
            </div>
        </div>`;
    document.body.appendChild(modal);
    modal.addEventListener('click', e => { if (e.target === modal) modal.remove(); });
}

// ── Module AI Bar ─────────────────────────────────────────────────────────
const MODULE_PLACEHOLDERS = {
    cases:          'Ask about a case, next hearing, or case strategy…',
    billing:        'Create invoice, check payment status, list pending…',
    compliance:     'Check GST status, ITR filing, upcoming deadlines…',
    research:       'Search precedents, get statute sections…',
};

const MODULE_QUICK_ACTIONS = {
    cases: [
        { label: 'Active Cases',      query: 'Show me all active cases' },
        { label: 'Upcoming Hearings', query: 'List all hearings in next 30 days' },
        { label: 'Pending Cases',     query: 'Show all pending cases' },
    ],
    billing: [
        { label: 'Pending Invoices', query: 'List all pending invoices' },
        { label: 'Create Invoice',   query: 'Create a new invoice' },
        { label: 'Overdue',          query: 'Show overdue invoices' },
    ],
    compliance: [
        { label: 'GST Status',  query: 'Check GST compliance status' },
        { label: 'Deadlines',   query: 'Show compliance deadlines for next 30 days' },
        { label: 'ITR Status',  query: 'Check ITR filing status' },
    ],
    research: [
        { label: 'Section 80C',    query: 'Explain Section 80C deductions' },
        { label: 'GST ITC',        query: 'Search precedents on GST input tax credit' },
        { label: 'Reassessment',   query: 'Section 148 reassessment notice validity' },
    ],
};

function createModuleAIBar(moduleName) {
    const placeholder = MODULE_PLACEHOLDERS[moduleName] || 'Ask anything…';
    const quickActions = MODULE_QUICK_ACTIONS[moduleName] || [];
    return `
    <div class="module-ai-bar" id="ai-bar-${moduleName}" style="margin-top:24px">
        <div style="background:var(--bg-card);border:1px solid var(--border);border-radius:var(--radius);overflow:hidden">
            <div style="padding:10px 16px;border-bottom:1px solid var(--border);display:flex;align-items:center;justify-content:space-between;background:var(--accent-bg)">
                <div style="display:flex;align-items:center;gap:8px;font-size:13px;font-weight:600">
                    <i data-lucide="bot" style="width:16px;height:16px;color:var(--accent)"></i>
                    <span style="color:var(--accent)">AI Assistant</span>
                </div>
                <button onclick="toggleAIBar('${moduleName}')" id="ai-bar-toggle-${moduleName}"
                        style="background:none;border:none;cursor:pointer;color:var(--text-muted);font-size:14px">▲</button>
            </div>
            <div id="ai-bar-body-${moduleName}">
                ${quickActions.length ? `
                <div style="padding:8px 16px;display:flex;gap:6px;flex-wrap:wrap;border-bottom:1px solid var(--border)">
                    ${quickActions.map(a => `
                    <button class="btn btn-sm btn-outline" style="font-size:11px"
                            onclick="sendModuleQuery('${moduleName}','${escHtml(a.query)}')">${a.label}</button>
                    `).join('')}
                </div>` : ''}
                <div id="ai-messages-${moduleName}" style="max-height:200px;overflow-y:auto;padding:0 16px"></div>
                <div style="padding:10px 16px;border-top:1px solid var(--border);display:flex;gap:8px">
                    <input type="text" id="ai-input-${moduleName}"
                           style="flex:1;background:var(--bg-hover);border:1px solid var(--border);border-radius:6px;padding:7px 12px;font-size:13px;color:var(--text-primary);outline:none"
                           placeholder="${placeholder}"
                           onkeydown="if(event.key==='Enter')sendModuleQuery('${moduleName}')">
                    <button class="btn btn-primary btn-sm" onclick="sendModuleQuery('${moduleName}')">Ask</button>
                </div>
            </div>
        </div>
    </div>`;
}

window.toggleAIBar = function(moduleName) {
    const body = document.getElementById(`ai-bar-body-${moduleName}`);
    const btn  = document.getElementById(`ai-bar-toggle-${moduleName}`);
    if (!body) return;
    const hidden = body.style.display === 'none';
    body.style.display = hidden ? '' : 'none';
    if (btn) btn.textContent = hidden ? '▲' : '▼';
};

window.sendModuleQuery = async function(moduleName, presetQuery) {
    const input = document.getElementById(`ai-input-${moduleName}`);
    const query = presetQuery || (input ? input.value.trim() : '');
    if (!query) return;
    if (input) input.value = '';

    const messagesEl = document.getElementById(`ai-messages-${moduleName}`);
    if (!messagesEl) return;

    // Show user message
    messagesEl.insertAdjacentHTML('beforeend', `
        <div style="padding:6px 0;border-bottom:1px solid var(--border)">
            <div style="font-size:11px;color:var(--text-muted);margin-bottom:2px">You</div>
            <div style="font-size:13px">${escHtml(query)}</div>
        </div>`);

    // Typing indicator
    const typingId = 'ai-typing-' + moduleName;
    messagesEl.insertAdjacentHTML('beforeend', `
        <div id="${typingId}" style="padding:6px 0">
            <div class="spinner" style="width:16px;height:16px"></div>
        </div>`);
    messagesEl.scrollTop = messagesEl.scrollHeight;

    try {
        const tenant = document.getElementById("tenantSelect")?.value || "TENANT-001";
        const data = await api("/chat", {
            method: "POST",
            body: JSON.stringify({ query, tenant_id: tenant, user_id: "USER-001", level: "mid", session_id: SESSION_ID }),
        });
        document.getElementById(typingId)?.remove();
        const output = data.final_output || data.error || "No response";
        messagesEl.insertAdjacentHTML('beforeend', `
            <div style="padding:6px 0;border-bottom:1px solid var(--border)">
                <div style="font-size:11px;color:var(--accent);margin-bottom:2px">AI</div>
                <div style="font-size:13px;color:var(--text-primary)">${formatResponse(output)}</div>
            </div>`);

        // Also add to global chat history so AI Chat tab shows it
        chatHistory.push({ role: "user", content: query });
        chatHistory.push({ role: "assistant", content: output, meta: data });
        saveChatHistory();
    } catch (e) {
        document.getElementById(typingId)?.remove();
        messagesEl.insertAdjacentHTML('beforeend', `
            <div style="padding:6px 0;color:var(--danger);font-size:12px">Error: ${e.message}</div>`);
    }
    lucide.createIcons();
    messagesEl.scrollTop = messagesEl.scrollHeight;
};

function toast(message, type = "info") {
    const container = document.getElementById("toastContainer");
    const t = document.createElement("div");
    const icons = { success: "check-circle", error: "x-circle", info: "info" };
    t.className = `toast toast-${type}`;
    t.innerHTML = `<i data-lucide="${icons[type] || 'info'}"></i> ${message}`;
    container.appendChild(t);
    lucide.createIcons();
    setTimeout(() => { t.style.opacity = "0"; setTimeout(() => t.remove(), 300); }, 4000);
}
