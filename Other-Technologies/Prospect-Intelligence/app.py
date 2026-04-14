import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

import streamlit as st
import anthropic
import json
from dotenv import load_dotenv
from prompts import BRIEF_PROMPT, EXTRACTION_PROMPT, CYPHER_PROMPT, ANSWER_PROMPT
from graph import write_to_graph, read_graph, run_cypher, get_graph_stats
from pyvis.network import Network
import tempfile

load_dotenv()

st.set_page_config(
    page_title="Prospect Intelligence Agent",
    page_icon="🔍",
    layout="wide"
)

st.markdown("""
<style>
    .stApp { background-color: #eef2f7; }
    .stApp, .stApp p, .stApp li, .stApp span { color: #1a2340; }
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #1e3a5f 0%, #162d4e 100%);
        border-right: 1px solid #2d5a8e;
    }
    [data-testid="stSidebar"] * { color: #c8d8f0 !important; }
    [data-testid="stSidebar"] h4 { color: #ffffff !important; }
    .info-card {
        background: #ffffff; border: 1px solid #c2d4e8;
        border-radius: 12px; padding: 20px 24px;
        margin-bottom: 16px; box-shadow: 0 2px 8px rgba(0,0,0,0.06);
    }
    [data-testid="stMetric"] {
        background: #ffffff; border: 1px solid #c2d4e8;
        border-radius: 10px; padding: 12px 16px;
        box-shadow: 0 1px 4px rgba(0,0,0,0.05);
    }
    [data-testid="stMetricLabel"] { color: #4a6080 !important; }
    [data-testid="stMetricValue"] { color: #1a2340 !important; }
    .page-desc {
        background: #dce8f5; border: 1px solid #a8c4e0;
        border-radius: 10px; padding: 14px 20px;
        color: #2a4060; font-size: 0.88em;
        margin-bottom: 24px; line-height: 1.6;
    }
    .chat-user {
        background: #dce8f5; border: 1px solid #a8c4e0;
        border-radius: 12px 12px 4px 12px;
        padding: 12px 16px; margin: 8px 0; color: #1a2340;
    }
    .chat-bot {
        background: #d6f0d6; border: 1px solid #90c890;
        border-radius: 12px 12px 12px 4px;
        padding: 12px 16px; margin: 8px 0; color: #1a3a1a;
    }
    .stTabs [data-baseweb="tab-list"] {
        background: #d4e2f0; border-radius: 10px; padding: 4px; gap: 4px;
    }
    .stTabs [data-baseweb="tab"] {
        border-radius: 8px; color: #3a5070; font-weight: 500;
    }
    .stTabs [aria-selected="true"] {
        background: #1e3a5f !important; color: #ffffff !important;
    }
    .stButton > button[kind="primary"] {
        background: linear-gradient(135deg, #1e5bb5, #3a7de0);
        border: none; border-radius: 8px;
        font-weight: 600; padding: 10px 24px; color: white;
    }
    .stButton > button {
        border-radius: 8px; border: 1px solid #a8c4e0;
        background: #ffffff; color: #1e3a5f; font-size: 0.85em;
    }
    .stButton > button:hover {
        background: #dce8f5; border-color: #1e5bb5; color: #1e3a5f;
    }
    [data-testid="stExpander"] {
        background: #ffffff; border: 1px solid #c2d4e8;
        border-radius: 10px; margin-bottom: 8px;
    }
    .stCheckbox label { color: #1a2340 !important; font-size: 0.9em; }
    .stTextInput input {
        background: #ffffff; border: 1px solid #a8c4e0;
        border-radius: 8px; color: #1a2340;
    }
    hr { border-color: #c2d4e8; }
    h1 { color: #0e2240 !important; }
    h2 { color: #1a3460 !important; }
    h3 { color: #1e3a5f !important; }
    [data-testid="stAlert"] { border-radius: 8px; }
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div style='text-align:center; padding: 12px 0 6px 0;'>
    <h1 style='font-size:2.2em; margin-bottom:4px; color:#0e2240;'>
        🔍 Prospect Intelligence Agent
    </h1>
    <p style='color:#4a6080; font-size:0.95em; margin:0;'>
        AI-powered account research &nbsp;·&nbsp; Territory intelligence
        &nbsp;·&nbsp; Discovery preparation
    </p>
</div>
""", unsafe_allow_html=True)
st.markdown("---")

with st.sidebar:
    st.markdown("""
    <div style='text-align:center; padding:12px 0 8px 0;'>
        <span style='font-size:2em;'>⚙️</span>
        <p style='font-size:0.8em; margin:4px 0 0 0;'>Configuration</p>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("#### 🔑 AI API Key")
    anthropic_key = st.text_input(
        "Anthropic API Key",
        type="password",
        placeholder="sk-ant-...",
        value=os.getenv("ANTHROPIC_API_KEY", ""),
        label_visibility="collapsed"
    )

    st.markdown("#### 🗄️ Database")
    neo4j_uri = st.text_input(
        "Neo4j URI",
        placeholder="neo4j+s://...",
        value=os.getenv("NEO4J_URI", ""),
        label_visibility="collapsed"
    )
    neo4j_password = st.text_input(
        "Neo4j Password",
        type="password",
        value=os.getenv("NEO4J_PASSWORD", ""),
        label_visibility="collapsed"
    )

    st.markdown("---")

    try:
        stats = get_graph_stats()
        st.markdown("#### 📊 Territory Overview")
        col1, col2 = st.columns(2)
        col1.metric("Companies",   stats.get("Company", 0))
        col2.metric("Tools",       stats.get("Tool", 0))
        col1.metric("Pain Points", stats.get("PainPoint", 0))
        col2.metric("Use Cases",   stats.get("UseCase", 0))
    except Exception:
        st.caption("Connect to Neo4j to see stats")

    st.markdown("---")
    st.markdown("""
    <p style='font-size:0.75em; text-align:center; opacity:0.6;'>
        All research is based on publicly available information.
        Always verify before use in customer engagements.
    </p>
    """, unsafe_allow_html=True)

tab1, tab2, tab3 = st.tabs([
    "📋  Brief Generator",
    "💬  Territory Chat",
    "🕸️  Account Graph"
])

# ── TAB 1 ──────────────────────────────────────────────
with tab1:
    st.markdown("""
    <div class='page-desc'>
    <strong>How this works:</strong> Enter a company name and the research engine
    queries multiple public sources to assemble a structured Account Intelligence Brief.
    Sources are listed at the top. Response streams live as it is generated.
    </div>
    """, unsafe_allow_html=True)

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
            st.error("⚠️ Please enter your API key in the sidebar.")
        elif not company_name:
            st.error("⚠️ Please enter a company name.")
        else:
            st.markdown(f"""
            <div class='info-card'>
                <span style='color:#1e5bb5; font-size:0.85em;'>
                ⏳ Researching <strong>{company_name}</strong> — streaming live...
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
                stream_placeholder.empty()
                st.session_state["brief_text"]   = brief_text
                st.session_state["company_name"] = company_name
                st.success(f"✅ Brief ready for {company_name}!")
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
                    raw = ext_resp.content[0].text.strip()
                    if raw.startswith("```"):
                        raw = raw.split("```")[1]
                        if raw.startswith("json"):
                            raw = raw[4:]
                    entities = json.loads(raw.strip())
                    write_to_graph(entities)
                    st.success("✅ Saved to knowledge graph!")
                    st.rerun()
                except json.JSONDecodeError as e:
                    st.error(f"Could not parse entity data: {str(e)}")
                except Exception as e:
                    st.error(f"Graph write failed: {str(e)}")

# ── TAB 2 ──────────────────────────────────────────────
with tab2:
    st.markdown("""
    <div class='page-desc'>
    <strong>How this works:</strong> Ask natural language questions about your entire
    research territory. The engine translates your question into a database query,
    retrieves matching data, and returns a plain English answer.
    </div>
    """, unsafe_allow_html=True)

    if "chat_history" not in st.session_state:
        st.session_state["chat_history"] = []

    def run_chat_question(question, api_key):
        try:
            client       = anthropic.Anthropic(api_key=api_key)
            cypher_resp  = client.messages.create(
                model="claude-opus-4-5", max_tokens=300,
                messages=[{"role": "user",
                           "content": CYPHER_PROMPT.format(question=question)}]
            )
            cypher_query = cypher_resp.content[0].text.strip()
            results      = run_cypher(cypher_query)
            answer_resp  = client.messages.create(
                model="claude-opus-4-5", max_tokens=400,
                messages=[{"role": "user",
                           "content": ANSWER_PROMPT.format(
                               question=question,
                               results=json.dumps(results, indent=2)
                           )}]
            )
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
                    st.error("⚠️ Please enter your API key in the sidebar.")
                else:
                    with st.spinner("Searching your territory data..."):
                        run_chat_question(suggestion, anthropic_key)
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
        "Ask a question about your territory",
        placeholder="e.g. Which companies use Redshift?",
        key="chat_input", label_visibility="collapsed"
    )
    if st.button("🔍 Ask", type="primary", use_container_width=True):
        if not anthropic_key:
            st.error("⚠️ Please enter your API key in the sidebar.")
        elif user_question.strip():
            with st.spinner("Searching your territory data..."):
                run_chat_question(user_question.strip(), anthropic_key)
            st.rerun()

    if st.session_state.get("chat_history"):
        st.markdown("---")
        if st.button("🗑️ Clear chat history", use_container_width=True):
            st.session_state["chat_history"] = []
            st.rerun()

# ── TAB 3 ──────────────────────────────────────────────
with tab3:
    st.markdown("""
    <div class='page-desc'>
    <strong>How this works:</strong> Every brief saved to the knowledge database
    populates this graph. Use checkboxes to filter node types and the dropdown
    to focus on one account. Scroll inside the graph to zoom, drag to pan.
    </div>
    """, unsafe_allow_html=True)

    colour_map = {
        "Company":     "#1a7abf",
        "Tool":        "#7c3aad",
        "PainPoint":   "#c0392b",
        "UseCase":     "#16a085",
        "Stakeholder": "#d68910",
        "Industry":    "#1e8449",
        "Competitor":  "#ca6f1e"
    }

    try:
        nodes, edges = read_graph()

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

            st.markdown("---")
            legend_html = " &nbsp;&nbsp; ".join([
                f"<span style='color:{v}; font-size:1.1em;'>●</span>"
                f"<span style='color:#2a4060; font-size:0.82em;'> {k}</span>"
                for k, v in colour_map.items()
            ])
            st.markdown(
                f"<div style='margin:4px 0 10px 0;'>{legend_html}</div>",
                unsafe_allow_html=True
            )

            net = Network(
                height="580px", width="100%",
                bgcolor="#eef2f7", font_color="#1a2340"
            )
            net.set_options("""
            {
              "interaction": {
                "navigationButtons": true, "keyboard": true,
                "zoomView": true, "dragView": true,
                "hover": true, "tooltipDelay": 100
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
                "smooth": { "type": "continuous" },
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
                size = 32 if label == "Company" else 18
                net.add_node(
                    nid, label=name, color=colour,
                    title=f"<b style='color:#1a2340'>{label}</b><br>"
                          f"<span style='color:#2a4060'>{name}</span>",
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
                        color={"color": "#90a8c0", "highlight": "#1e5bb5"},
                        width=1.5
                    )

            with tempfile.NamedTemporaryFile(delete=False, suffix=".html") as f:
                net.save_graph(f.name)
                html_content = open(f.name, "r", encoding="utf-8").read()

            st.components.v1.html(html_content, height=600, scrolling=True)

    except Exception as e:
        st.error(f"Could not load graph: {str(e)}")
