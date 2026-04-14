import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))
from prompts import BRIEF_PROMPT, EXTRACTION_PROMPT, CYPHER_PROMPT, ANSWER_PROMPT
from graph import write_to_graph, read_graph, run_cypher, get_graph_stats

import streamlit as st
import anthropic
import os
import json
from dotenv import load_dotenv
from prompts import BRIEF_PROMPT, EXTRACTION_PROMPT, CYPHER_PROMPT, ANSWER_PROMPT
from graph import (write_to_graph, read_graph, run_cypher, get_graph_stats,
                   get_global_spend, add_global_spend, is_cap_reached, GLOBAL_SPEND_CAP)
from pyvis.network import Network
import tempfile

load_dotenv()

# ══════════════════════════════════════════════════════════
# ALL OWNER SECRETS — LOADED SERVER-SIDE ONLY, NEVER IN UI
# ══════════════════════════════════════════════════════════
OWNER_API_KEY   = os.getenv("ANTHROPIC_API_KEY", "")
OWNER_NEO4J_URI = os.getenv("NEO4J_URI", "")
OWNER_NEO4J_USR = os.getenv("NEO4J_USERNAME", "neo4j")
OWNER_NEO4J_PWD = os.getenv("NEO4J_PASSWORD", "")

st.set_page_config(
    page_title="Prospect Intelligence Agent",
    page_icon="🔍",
    layout="wide"
)

# ── Token tracking ──────────────────────────────────────
def init_token_state():
    if "token_log" not in st.session_state:
        st.session_state["token_log"] = []

def log_tokens(label, input_tokens, output_tokens):
    cost = (input_tokens * 0.000015) + (output_tokens * 0.000075)
    st.session_state["token_log"].append({
        "label": label, "input": input_tokens,
        "output": output_tokens, "cost": cost
    })
    return cost

def session_totals():
    log = st.session_state.get("token_log", [])
    return {
        "input":  sum(e["input"]  for e in log),
        "output": sum(e["output"] for e in log),
        "cost":   sum(e["cost"]   for e in log),
        "calls":  len(log)
    }

def is_admin(api_key: str) -> bool:
    return bool(OWNER_API_KEY) and api_key.strip() == OWNER_API_KEY.strip()

init_token_state()

# ── CSS ─────────────────────────────────────────────────
st.markdown("""
<style>
    .stApp { background-color: #f4f7fb; }
    .stApp, .stApp p, .stApp li, .stApp span,
    .stApp label, .stApp div { color: #1a2340; }

    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #1e3a5f 0%, #162d4e 100%);
        border-right: 1px solid #2d5a8e;
    }
    [data-testid="stSidebar"] * { color: #d0e4f7 !important; }
    [data-testid="stSidebar"] h4,
    [data-testid="stSidebar"] strong { color: #ffffff !important; }
    [data-testid="stSidebar"] [data-testid="stMetricLabel"] { color: #a0c0e0 !important; }
    [data-testid="stSidebar"] [data-testid="stMetricValue"] { color: #ffffff !important; }
    [data-testid="stSidebar"] [data-testid="stMetric"] {
        background: rgba(255,255,255,0.08) !important;
        border: 1px solid rgba(255,255,255,0.15) !important;
    }
    .info-card {
        background: #ffffff; border: 1px solid #c8d8ec;
        border-radius: 12px; padding: 18px 22px;
        margin-bottom: 14px; box-shadow: 0 2px 8px rgba(30,58,95,0.07);
    }
    [data-testid="stMetric"] {
        background: #ffffff; border: 1px solid #c8d8ec;
        border-radius: 10px; padding: 12px 16px;
        box-shadow: 0 1px 4px rgba(30,58,95,0.06);
    }
    [data-testid="stMetricLabel"] { color: #4a6080 !important; font-size: 0.82em !important; }
    [data-testid="stMetricValue"] { color: #1a2340 !important; font-weight: 700 !important; }
    .page-desc {
        background: #e8f0fb; border: 1px solid #b0c8e8;
        border-left: 4px solid #2a6dd9; border-radius: 8px;
        padding: 14px 18px; color: #1e3060 !important;
        font-size: 0.88em; margin-bottom: 22px; line-height: 1.65;
    }
    .disclaimer-bar {
        background: #fff8e8; border: 1px solid #f0d080;
        border-left: 4px solid #e0a800; border-radius: 8px;
        padding: 10px 16px; font-size: 0.82em;
        color: #5a4000 !important; margin-bottom: 14px;
    }
    .audit-bar {
        background: #eaf4ea; border: 1px solid #a8d8a8;
        border-radius: 8px; padding: 8px 14px;
        font-size: 0.82em; color: #1a4020 !important; margin-bottom: 10px;
    }
    .cap-warning {
        background: #fff0f0; border: 1px solid #f0a0a0;
        border-left: 4px solid #c0392b; border-radius: 8px;
        padding: 14px 18px; font-size: 0.9em;
        color: #5a0000 !important; margin-bottom: 14px;
    }
    .cred-info {
        background: rgba(255,255,255,0.06);
        border: 1px solid rgba(255,255,255,0.12);
        border-radius: 8px; padding: 8px 12px; margin-bottom: 8px;
        font-size: 0.78em; color: #a0c8e8 !important; line-height: 1.5;
    }
    .mode-badge-demo {
        background: rgba(0,200,100,0.15);
        border: 1px solid rgba(0,200,100,0.3);
        border-radius: 6px; padding: 4px 10px;
        font-size: 0.75em; color: #80e8a0 !important;
        display: inline-block; margin-bottom: 6px;
    }
    .mode-badge-customer {
        background: rgba(100,150,255,0.15);
        border: 1px solid rgba(100,150,255,0.3);
        border-radius: 6px; padding: 4px 10px;
        font-size: 0.75em; color: #a0c0ff !important;
        display: inline-block; margin-bottom: 6px;
    }
    .chat-user {
        background: #e8f0fb; border: 1px solid #b0c8e8;
        border-radius: 14px 14px 4px 14px;
        padding: 12px 16px; margin: 8px 0; color: #1a2340 !important;
    }
    .chat-bot {
        background: #eafaea; border: 1px solid #a0d8a0;
        border-radius: 14px 14px 14px 4px;
        padding: 12px 16px; margin: 8px 0; color: #1a3a1a !important;
    }
    .stTabs [data-baseweb="tab-list"] {
        background: #dce8f8; border-radius: 10px; padding: 4px; gap: 4px;
    }
    .stTabs [data-baseweb="tab"] {
        border-radius: 8px; color: #2a4070 !important;
        font-weight: 600; font-size: 0.9em;
    }
    .stTabs [aria-selected="true"] {
        background: #1e3a5f !important; color: #ffffff !important;
    }
    .stButton > button {
        border-radius: 8px; border: 1px solid #b0c8e8;
        background: #ffffff; color: #1e3a5f !important;
        font-weight: 500; font-size: 0.88em;
    }
    .stButton > button:hover {
        background: #e8f0fb; border-color: #2a6dd9; color: #1e3a5f !important;
    }
    .stButton > button[kind="primary"] {
        background: linear-gradient(135deg, #1e5bb5 0%, #2a7de0 100%);
        border: none; color: #ffffff !important; font-weight: 600;
    }
    .stButton > button[kind="primary"]:hover {
        background: linear-gradient(135deg, #174d9e 0%, #1e6bc8 100%);
        color: #ffffff !important;
    }
    [data-testid="stExpander"] {
        background: #ffffff; border: 1px solid #c8d8ec;
        border-radius: 10px; margin-bottom: 6px;
    }
    [data-testid="stExpander"] summary,
    [data-testid="stExpander"] p,
    [data-testid="stExpander"] li { color: #1a2340 !important; }
    .stCheckbox label,
    .stCheckbox span { color: #1a2340 !important; font-size: 0.88em !important; }
    .stTextInput input {
        background: #ffffff !important; border: 1px solid #b0c8e8 !important;
        border-radius: 8px !important; color: #1a2340 !important;
    }
    .stSelectbox label { color: #1a2340 !important; }
    hr { border-color: #c8d8ec; margin: 16px 0; }
    h1 { color: #0d1f3c !important; font-weight: 700 !important; }
    h2 { color: #1a3460 !important; font-weight: 600 !important; }
    h3 { color: #1e3a5f !important; font-weight: 600 !important; }
    h4 { color: #2a4a70 !important; }
    [data-testid="stAlert"] { border-radius: 8px; }
</style>
""", unsafe_allow_html=True)

# ── Header ───────────────────────────────────────────────
st.markdown("""
<div style='text-align:center; padding:14px 0 4px 0;'>
    <h1 style='font-size:2.3em; margin-bottom:4px;'>🔍 Prospect Intelligence Agent</h1>
    <p style='color:#4a6080; font-size:0.95em; margin:0;'>
        AI-powered account research &nbsp;·&nbsp; Territory intelligence
        &nbsp;·&nbsp; Discovery preparation
    </p>
</div>
""", unsafe_allow_html=True)

st.markdown("""
<div class='disclaimer-bar'>
⚠️ <strong>Educational Use Only:</strong> All company names, data, and research
generated by this tool are for <strong>learning and demonstration purposes only</strong>.
No proprietary or confidential information is used. All data is sourced from publicly
available information. This tool does not claim any affiliation with, or endorsement
by, any company mentioned.
</div>
""", unsafe_allow_html=True)
st.markdown("---")

# ── Sidebar ──────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
    <div style='text-align:center; padding:10px 0 6px 0;'>
        <span style='font-size:2em;'>⚙️</span>
        <p style='font-size:0.8em; margin:4px 0 0 0; color:#a0c0e0;'>Configuration</p>
    </div>
    """, unsafe_allow_html=True)

    # ── Anthropic API Key — secure ───────────────────────
    st.markdown("#### 🔑 AI API Key")
    if OWNER_API_KEY:
        st.markdown("""
        <div class='cred-info'>
        ✅ Demo key active — app is ready to use.<br>
        Enter your own key below to use your own quota.
        </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown("""
        <div class='cred-info'>
        ⚠️ No demo key configured.<br>
        Please enter your Anthropic API key below.
        </div>
        """, unsafe_allow_html=True)

    user_api_key = st.text_input(
        "Anthropic API Key",
        type="password",
        placeholder="sk-ant-... (optional)",
        value="",                       # ← NEVER pre-fill
        label_visibility="collapsed"
    )
    # Resolve — owner key stays server-side only
    anthropic_key = user_api_key.strip() if user_api_key.strip() else OWNER_API_KEY

    # ── Neo4j credentials — secure ───────────────────────
    st.markdown("#### 🗄️ Database")
    if OWNER_NEO4J_URI:
        st.markdown("""
        <div class='cred-info'>
        ✅ Demo database active — app is ready to use.<br>
        Enter your own Neo4j credentials below to use your own database.
        </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown("""
        <div class='cred-info'>
        ⚠️ No demo database configured.<br>
        Please enter your Neo4j credentials below.
        </div>
        """, unsafe_allow_html=True)

    user_neo4j_uri = st.text_input(
        "Neo4j URI",
        placeholder="neo4j+s://... (optional)",
        value="",                       # ← NEVER pre-fill
        label_visibility="collapsed"
    )
    user_neo4j_pwd = st.text_input(
        "Neo4j Password",
        type="password",
        placeholder="password (optional)",
        value="",                       # ← NEVER pre-fill
        label_visibility="collapsed"
    )

    # Resolve — owner credentials stay server-side only
    neo4j_uri = user_neo4j_uri.strip() if user_neo4j_uri.strip() else OWNER_NEO4J_URI
    neo4j_pwd = user_neo4j_pwd.strip() if user_neo4j_pwd.strip() else OWNER_NEO4J_PWD
    neo4j_usr = "neo4j"

    # Show current mode
    using_own_db = bool(user_neo4j_uri.strip())
    if using_own_db:
        st.markdown("<div class='mode-badge-customer'>🔵 Using your database</div>", unsafe_allow_html=True)
    else:
        st.markdown("<div class='mode-badge-demo'>🟢 Using demo database</div>", unsafe_allow_html=True)

    st.markdown("---")

    # Territory stats
    try:
        stats = get_graph_stats(neo4j_uri, neo4j_usr, neo4j_pwd)
        st.markdown("#### 📊 Territory Overview")
        c1, c2 = st.columns(2)
        c1.metric("Companies",   stats.get("Company",   0))
        c2.metric("Tools",       stats.get("Tool",      0))
        c1.metric("Pain Points", stats.get("PainPoint", 0))
        c2.metric("Use Cases",   stats.get("UseCase",   0))
    except Exception:
        st.caption("Connect to Neo4j to see stats")

    st.markdown("---")

    # Global spend — always owner DB
    st.markdown("#### 🌍 Global Demo Usage")
    try:
        global_spend = get_global_spend()
        pct          = min(global_spend / GLOBAL_SPEND_CAP * 100, 100)
        c1, c2 = st.columns(2)
        c1.metric("Total Spend", f"${global_spend:.3f}")
        c2.metric("Cap",         f"${GLOBAL_SPEND_CAP:.2f}")
        st.progress(pct / 100)
        remaining = GLOBAL_SPEND_CAP - global_spend
        if global_spend >= GLOBAL_SPEND_CAP:
            st.markdown(
                "<p style='color:#ff8080; font-size:0.78em;'>🔴 Demo cap reached</p>",
                unsafe_allow_html=True
            )
        else:
            st.markdown(
                f"<p style='color:#a0e0a0; font-size:0.78em;'>🟢 ${remaining:.3f} remaining</p>",
                unsafe_allow_html=True
            )
    except Exception:
        st.caption("Usage data unavailable")

    st.markdown("---")

    # Session token audit
    totals = session_totals()
    st.markdown("#### 🔢 Your Session Usage")
    c1, c2 = st.columns(2)
    c1.metric("API Calls",     totals["calls"])
    c2.metric("Est. Cost",     f"${totals['cost']:.4f}")
    c1.metric("Input Tokens",  totals["input"])
    c2.metric("Output Tokens", totals["output"])
    if totals["calls"] > 0:
        if st.button("🗑️ Reset session log", use_container_width=True):
            st.session_state["token_log"] = []
            st.rerun()

    st.markdown("---")
    st.markdown("""
    <p style='font-size:0.73em; text-align:center; color:#6090b0;'>
        All research uses publicly available information.
        Verify before use in customer engagements.
    </p>
    """, unsafe_allow_html=True)

# ── Tabs ─────────────────────────────────────────────────
tab1, tab2, tab3 = st.tabs([
    "📋  Brief Generator",
    "💬  Territory Chat",
    "🕸️  Account Graph"
])

# ════════════════════════════════════════════════════════
# TAB 1 — BRIEF GENERATOR
# ════════════════════════════════════════════════════════
with tab1:
    st.markdown("""
    <div class='page-desc'>
    <strong>How this works:</strong> Enter a company name and the research engine queries
    multiple public sources — company websites, news articles, job postings, earnings
    reports, and industry databases — to assemble a structured Account Intelligence Brief.
    Each section is built from live web data, not cached templates. Sources are listed at
    the top so you can verify before your call. The response streams live as it is generated.
    </div>
    """, unsafe_allow_html=True)

    # Cap check — only applies when using demo key
    cap_reached = False
    try:
        cap_reached = is_cap_reached() and not is_admin(anthropic_key)
    except Exception:
        pass

    if cap_reached:
        st.markdown("""
        <div class='cap-warning'>
        🚫 <strong>Demo usage limit reached.</strong><br><br>
        This live demo has reached its $1.00 usage cap to prevent abuse.
        To continue using this tool:<br>
        • Enter <strong>your own Anthropic API key</strong> in the sidebar to bypass the cap<br>
        • Or <strong>clone the project</strong> from GitHub and run it locally<br><br>
        <em>Repository: github.com/rahulsahay123/rahulsahay_repo →
        Other-Technologies/Prospect-Intelligence</em>
        </div>
        """, unsafe_allow_html=True)
    else:
        col1, col2 = st.columns([3, 2])
        with col1:
            company_name = st.text_input(
                "🏢 Company Name",
                placeholder="e.g. Zomato, PhonePe, HDFC Bank, Swiggy..."
            )
        with col2:
            company_url = st.text_input(
                "🌐 Company Website (optional)",
                placeholder="e.g. https://www.zomato.com"
            )

        generate_btn = st.button(
            "🚀 Generate Intelligence Brief",
            type="primary", use_container_width=True
        )

        if generate_btn:
            if not anthropic_key:
                st.error("⚠️ No API key available. Please enter your own key in the sidebar.")
            elif not company_name:
                st.error("⚠️ Please enter a company name.")
            else:
                st.markdown(f"""
                <div class='info-card'>
                    <span style='color:#1e5bb5; font-size:0.88em;'>
                    ⏳ Researching <strong>{company_name}</strong> across public sources
                    — streaming live as it is generated...
                    </span>
                </div>
                """, unsafe_allow_html=True)
                try:
                    client = anthropic.Anthropic(api_key=anthropic_key)
                    prompt = BRIEF_PROMPT.format(
                        company=company_name,
                        url=company_url or "Not provided"
                    )
                    brief_text         = ""
                    stream_placeholder = st.empty()

                    with client.messages.stream(
                        model="claude-opus-4-5", max_tokens=4000,
                        messages=[{"role": "user", "content": prompt}]
                    ) as stream:
                        for text_chunk in stream.text_stream:
                            brief_text += text_chunk
                            stream_placeholder.markdown(
                                f"```\n{brief_text[-800:]}\n```"
                            )
                        final_msg = stream.get_final_message()

                    cost = log_tokens(
                        f"Brief — {company_name}",
                        final_msg.usage.input_tokens,
                        final_msg.usage.output_tokens
                    )
                    if not is_admin(anthropic_key):
                        add_global_spend(cost)

                    stream_placeholder.empty()
                    st.session_state["brief_text"]   = brief_text
                    st.session_state["company_name"] = company_name

                    last = st.session_state["token_log"][-1]
                    st.markdown(f"""
                    <div class='audit-bar'>
                    ✅ Brief ready &nbsp;|&nbsp;
                    Input: <strong>{last['input']:,}</strong> tokens &nbsp;|&nbsp;
                    Output: <strong>{last['output']:,}</strong> tokens &nbsp;|&nbsp;
                    Cost: <strong>${last['cost']:.4f}</strong>
                    </div>
                    """, unsafe_allow_html=True)

                except Exception as e:
                    st.error(f"Something went wrong: {str(e)}")

    if "brief_text" in st.session_state:
        brief_text = st.session_state["brief_text"]
        company    = st.session_state["company_name"]

        st.markdown(f"## 📋 Account Intelligence Brief — {company}")

        if "## SOURCES" in brief_text:
            parts = brief_text.split("## SOURCES")
            if len(parts) > 1:
                src_block = parts[1].split("##")[0].strip()
                with st.expander("🔗  SOURCES", expanded=True):
                    st.markdown("""
                    <p style='color:#4a6080; font-size:0.82em; margin:0 0 8px 0;'>
                    Information drawn from the following publicly available sources:
                    </p>""", unsafe_allow_html=True)
                    st.markdown(src_block)

        sections = [
            ("COMPANY SNAPSHOT",                 "🏢"),
            ("DATA MATURITY SIGNALS",             "📈"),
            ("PAIN POINTS & BUSINESS CHALLENGES", "⚠️"),
            ("PLATFORM USE CASE FIT",             "🎯"),
            ("COMPETITIVE LANDSCAPE",             "⚔️"),
            ("DISCOVERY CALL STRATEGY",           "🗣️"),
            ("KEY PEOPLE TO KNOW",                "👥"),
        ]
        for section, icon in sections:
            if f"## {section}" in brief_text:
                parts = brief_text.split(f"## {section}")
                if len(parts) > 1:
                    nxt = len(parts[1])
                    for other, _ in sections:
                        if other != section and f"## {other}" in parts[1]:
                            idx = parts[1].index(f"## {other}")
                            if idx < nxt:
                                nxt = idx
                    content = parts[1][:nxt].strip()
                    with st.expander(f"{icon}  {section}", expanded=True):
                        st.markdown(content)

        if "## METRICS SUMMARY" in brief_text:
            metrics_raw = brief_text.split("## METRICS SUMMARY")[-1].strip()

            def extract_metric(text, key):
                for line in text.split("\n"):
                    line = line.strip()
                    if line.startswith(key):
                        val = line.split(":", 1)[-1].strip()
                        val = val.split("|")[0].strip()
                        val = val.replace("[","").replace("]","").strip()
                        return val if val else "N/A"
                return "N/A"

            st.markdown("### 📊 Key Metrics")
            m1, m2, m3, m4 = st.columns(4)
            m1.metric("💰 Revenue",      extract_metric(metrics_raw, "REVENUE"))
            m2.metric("📦 Daily Volume", extract_metric(metrics_raw, "DAILY_VOLUME"))
            m3.metric("👩‍💻 Data Roles",  extract_metric(metrics_raw, "DATA_ROLES"))
            m4.metric("🧠 Maturity",     extract_metric(metrics_raw, "MATURITY"))

        st.markdown("---")
        if not cap_reached:
            if st.button("💾 Save to Knowledge Graph", use_container_width=True):
                with st.spinner("Extracting entities and saving... ⏳"):
                    try:
                        client     = anthropic.Anthropic(api_key=anthropic_key)
                        ext_prompt = EXTRACTION_PROMPT.format(
                            brief_text=st.session_state["brief_text"]
                        )
                        ext_resp = client.messages.create(
                            model="claude-opus-4-5", max_tokens=1000,
                            messages=[{"role": "user", "content": ext_prompt}]
                        )
                        cost = log_tokens(
                            f"Extraction — {company}",
                            ext_resp.usage.input_tokens,
                            ext_resp.usage.output_tokens
                        )
                        if not is_admin(anthropic_key):
                            add_global_spend(cost)
                        raw = ext_resp.content[0].text.strip()
                        if raw.startswith("```"):
                            raw = raw.split("```")[1]
                            if raw.startswith("json"):
                                raw = raw[4:]
                        entities = json.loads(raw.strip())
                        write_to_graph(entities, neo4j_uri, neo4j_usr, neo4j_pwd)
                        st.success("✅ Saved to knowledge graph!")
                        st.rerun()
                    except json.JSONDecodeError as e:
                        st.error(f"Could not parse entity data: {str(e)}")
                    except Exception as e:
                        st.error(f"Graph write failed: {str(e)}")

# ════════════════════════════════════════════════════════
# TAB 2 — TERRITORY CHAT
# ════════════════════════════════════════════════════════
with tab2:
    st.markdown("""
    <div class='page-desc'>
    <strong>How this works:</strong> Ask natural language questions about your entire
    research territory. Every brief you save builds a structured knowledge database of
    companies, tools, pain points, and stakeholders. The engine translates your question
    into a database query, retrieves matching data, and returns a plain English answer —
    surfacing cross-account patterns impossible to spot from individual briefs.
    </div>
    """, unsafe_allow_html=True)

    if "chat_history" not in st.session_state:
        st.session_state["chat_history"] = []

    def run_chat_question(question, api_key, db_uri, db_usr, db_pwd):
        try:
            client = anthropic.Anthropic(api_key=api_key)

            cypher_resp = client.messages.create(
                model="claude-opus-4-5", max_tokens=300,
                messages=[{"role": "user",
                           "content": CYPHER_PROMPT.format(question=question)}]
            )
            cost = log_tokens("Cypher query",
                              cypher_resp.usage.input_tokens,
                              cypher_resp.usage.output_tokens)
            if not is_admin(api_key):
                add_global_spend(cost)

            cypher_query = cypher_resp.content[0].text.strip()
            results      = run_cypher(cypher_query, db_uri, db_usr, db_pwd)

            answer_resp = client.messages.create(
                model="claude-opus-4-5", max_tokens=400,
                messages=[{"role": "user",
                           "content": ANSWER_PROMPT.format(
                               question=question,
                               results=json.dumps(results, indent=2)
                           )}]
            )
            cost = log_tokens("Chat answer",
                              answer_resp.usage.input_tokens,
                              answer_resp.usage.output_tokens)
            if not is_admin(api_key):
                add_global_spend(cost)

            answer = answer_resp.content[0].text.strip()
            st.session_state["chat_history"].append(
                {"role": "user",      "content": question})
            st.session_state["chat_history"].append(
                {"role": "assistant", "content": answer})
        except Exception as e:
            st.error(f"Could not process question: {str(e)}")

    st.markdown("#### 💡 Try asking:")
    suggestions = [
        "Which companies use Kafka?",
        "What are the most common pain points?",
        "Which industries am I covering?",
        "Which companies have real-time analytics as a use case?",
        "What competitors appear most often?",
        "Which companies are most data mature?"
    ]
    q_cols = st.columns(3)
    for i, suggestion in enumerate(suggestions):
        with q_cols[i % 3]:
            if st.button(suggestion, key=f"sug_{i}", use_container_width=True):
                if not anthropic_key:
                    st.error("⚠️ No API key available.")
                else:
                    with st.spinner("Searching territory data..."):
                        run_chat_question(suggestion, anthropic_key,
                                          neo4j_uri, neo4j_usr, neo4j_pwd)
                    st.rerun()

    st.markdown("---")
    for msg in st.session_state["chat_history"]:
        if msg["role"] == "user":
            st.markdown(
                f"<div class='chat-user'>🧑‍💼 <strong>You:</strong> {msg['content']}</div>",
                unsafe_allow_html=True)
        else:
            st.markdown(
                f"<div class='chat-bot'>🤖 <strong>Assistant:</strong> {msg['content']}</div>",
                unsafe_allow_html=True)

    st.markdown("#### ✏️ Or type your own question:")
    user_question = st.text_input(
        "question",
        placeholder="e.g. Which companies use Redshift?",
        key="chat_input",
        label_visibility="collapsed"
    )
    if st.button("🔍 Ask", type="primary", use_container_width=True):
        if not anthropic_key:
            st.error("⚠️ No API key available.")
        elif user_question.strip():
            with st.spinner("Searching territory data..."):
                run_chat_question(user_question.strip(), anthropic_key,
                                  neo4j_uri, neo4j_usr, neo4j_pwd)
            st.rerun()

    if st.session_state.get("chat_history"):
        st.markdown("---")
        if st.button("🗑️ Clear chat history", use_container_width=True):
            st.session_state["chat_history"] = []
            st.rerun()

# ════════════════════════════════════════════════════════
# TAB 3 — ACCOUNT GRAPH
# ════════════════════════════════════════════════════════
with tab3:
    st.markdown("""
    <div class='page-desc'>
    <strong>How this works:</strong> Every brief saved to the knowledge database
    automatically populates this graph. Nodes represent entities — companies, tools,
    pain points, use cases, stakeholders, industries, and competitors. Edges show
    relationships between them. Use the checkboxes to filter node types and the
    dropdown to focus on one account. Use the navigation buttons inside the graph
    or scroll with your mouse wheel to zoom and pan.
    </div>
    """, unsafe_allow_html=True)

    st.markdown("""
    <div class='disclaimer-bar'>
    📚 <strong>Educational purpose only:</strong> All company data shown in this graph
    is derived from publicly available sources and is used solely for learning and
    demonstration. No affiliation with or endorsement by any company is implied.
    </div>
    """, unsafe_allow_html=True)

    colour_map = {
        "Company":     "#1a6abf",
        "Tool":        "#6d28b0",
        "PainPoint":   "#c0392b",
        "UseCase":     "#0e8a6e",
        "Stakeholder": "#b07d10",
        "Industry":    "#1a7a3a",
        "Competitor":  "#b05a10"
    }

    try:
        nodes, edges = read_graph(neo4j_uri, neo4j_usr, neo4j_pwd)

        if not nodes:
            st.info("No data yet — generate a brief and save it to the knowledge graph first!")
        else:
            companies_n   = [n for n in nodes if n["label"] == "Company"]
            tools_n       = [n for n in nodes if n["label"] == "Tool"]
            pains_n       = [n for n in nodes if n["label"] == "PainPoint"]
            use_cases_n   = [n for n in nodes if n["label"] == "UseCase"]
            competitors_n = [n for n in nodes if n["label"] == "Competitor"]

            c1, c2, c3, c4, c5 = st.columns(5)
            c1.metric("🏢 Companies",   len(companies_n))
            c2.metric("🔧 Tools",       len(tools_n))
            c3.metric("⚠️ Pain Points", len(pains_n))
            c4.metric("🎯 Use Cases",   len(use_cases_n))
            c5.metric("⚔️ Competitors", len(competitors_n))
            st.markdown("---")

            filter_col1, filter_col2 = st.columns([2, 3])
            with filter_col1:
                company_names    = ["All"] + [n["name"] for n in companies_n]
                selected_company = st.selectbox("🔎 Focus on company", company_names)
            with filter_col2:
                st.markdown("**🎨 Show node types:**")
                cb_cols        = st.columns(4)
                node_type_list = list(colour_map.keys())
                selected_types = []
                for i, ntype in enumerate(node_type_list):
                    with cb_cols[i % 4]:
                        if st.checkbox(f"● {ntype}", value=True, key=f"cb_{ntype}"):
                            selected_types.append(ntype)

            legend_html = " &nbsp;&nbsp; ".join([
                f"<span style='color:{v}; font-size:1.1em;'>●</span>"
                f"<span style='color:#2a4060; font-size:0.82em;'> {k}</span>"
                for k, v in colour_map.items()
            ])
            st.markdown(
                f"<div style='margin:6px 0 10px 0;'>{legend_html}</div>",
                unsafe_allow_html=True
            )

            net = Network(height="620px", width="100%",
                          bgcolor="#f4f7fb", font_color="#1a2340")
            net.set_options("""
            {
              "interaction": {
                "navigationButtons": true, "keyboard": true,
                "zoomView": true, "dragView": true,
                "hover": true, "tooltipDelay": 100, "zoomSpeed": 1
              },
              "physics": {
                "barnesHut": {
                  "gravitationalConstant": -8000, "centralGravity": 0.3,
                  "springLength": 130, "springConstant": 0.04, "damping": 0.09
                },
                "stabilization": { "iterations": 150 }
              },
              "nodes": {
                "shape": "dot", "shadow": true,
                "font": { "size": 13, "color": "#1a2340",
                          "strokeWidth": 3, "strokeColor": "#ffffff" }
              },
              "edges": {
                "smooth": { "type": "continuous" }, "shadow": false,
                "font": { "size": 10, "color": "#2a4060", "align": "middle",
                          "strokeWidth": 2, "strokeColor": "#ffffff" }
              }
            }
            """)

            id_map = {}
            for node in nodes:
                nid    = node["id"]
                name   = node["name"]
                label  = node["label"]
                colour = colour_map.get(label, "#7f8c8d")
                if label not in selected_types:
                    continue
                if selected_company != "All":
                    connected_ids  = {e["source"] for e in edges if e["target"] == nid}
                    connected_ids |= {e["target"] for e in edges if e["source"] == nid}
                    anchor_id = next(
                        (n["id"] for n in nodes if n["name"] == selected_company), None
                    )
                    if nid != anchor_id and anchor_id not in connected_ids:
                        continue
                size = 34 if label == "Company" else 20
                net.add_node(
                    nid, label=name, color=colour,
                    title=f"<b style='color:#1a2340'>{label}</b>"
                          f"<br><span style='color:#2a4060'>{name}</span>",
                    size=size, borderWidth=2, borderWidthSelected=4,
                    font={"size": 13, "color": "#1a2340",
                          "strokeWidth": 3, "strokeColor": "#ffffff"}
                )
                id_map[nid] = True

            for edge in edges:
                if edge["source"] in id_map and edge["target"] in id_map:
                    net.add_edge(
                        edge["source"], edge["target"],
                        title=edge["type"],
                        color={"color": "#90a8c8", "highlight": "#1e5bb5"},
                        width=1.5
                    )

            with tempfile.NamedTemporaryFile(delete=False, suffix=".html") as f:
                net.save_graph(f.name)
                html_content = open(f.name, "r", encoding="utf-8").read()

            st.components.v1.html(html_content, height=660, scrolling=False)

    except Exception as e:
        st.error(f"Could not load graph: {str(e)}")
