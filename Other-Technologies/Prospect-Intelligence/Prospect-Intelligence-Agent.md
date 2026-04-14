# Prospect Intelligence Agent
### From hours of manual research to a 60-second intelligence brief

**Author:** Rahul Sahay  
**Version:** 1.0  
**Last Updated:** April 2026  
**Live Demo:** [rahulsahay123-prospect-intelligence.streamlit.app](https://rahulsahay123-prospect-intelligence.streamlit.app)  
**Code:** [github.com/rahulsahay123/rahulsahay_repo → Other-Technologies/Prospect-Intelligence](https://github.com/rahulsahay123/rahulsahay_repo/tree/main/Other-Technologies/Prospect-Intelligence)

---

## The Complete Picture — Before You Read Anything Else

Before diving into the story, here is the full solution on one page.

```
╔══════════════════════════════════════════════════════════════════╗
║              PROSPECT INTELLIGENCE AGENT — SYSTEM DESIGN         ║
╚══════════════════════════════════════════════════════════════════╝

  USER                    APP LAYER                    DATA LAYER
  ────                    ─────────                    ──────────

  Types company     ──►  app.py                        
  name + clicks           │                            
  Generate                │  CALL 1 — Brief Generation 
                          │  ┌─────────────────────┐   
                          │  │ BRIEF_PROMPT         │   
                          │  │ + company name       │   
                          │  │ → Claude API         │   
                          │  │   └─ web search      │   
                          │  │   └─ synthesise      │   
                          │  │   └─ stream output   │   
                          │  └─────────────────────┘   
                          │         │                   
                          ▼         ▼                   
                    7-section brief                     
                    streamed live                       
                    to browser                          
                          │                             
  Clicks                  │  CALL 2 — Entity Extraction 
  "Save to Graph"   ──►   │  ┌─────────────────────┐   
                          │  │ EXTRACTION_PROMPT    │   
                          │  │ + brief text         │   
                          │  │ → Claude API         │   
                          │  │   └─ returns JSON    │   
                          │  └─────────────────────┘   
                          │         │                   
                          ▼         ▼                   
                    entities dict                       
                    {company, tools,          ┌─────────────────┐
                     pain_points,       ──►   │   Neo4j Aura    │
                     use_cases,               │   (graph DB)    │
                     competitors,             │                 │
                     stakeholders,            │ MERGE nodes     │
                     industry}                │ MERGE edges     │
                                              │ persists across │
                                              │ all sessions    │
                                              └────────┬────────┘
                                                       │
  Types question    ──►  CALL 3 — Cypher Generation    │
  in Territory Chat       │  CYPHER_PROMPT             │
                          │  + question                │
                          │  → Claude API              │
                          │  → Cypher query            │
                          │        │                   │
                          │        └──────────────────►┤
                          │                            │ runs query
                          │        ┌───────────────────┤
                          │        │   query results   │
                          │        ▼                   │
                          │  CALL 4 — Answer           │
                          │  ANSWER_PROMPT             │
                          │  + results JSON            │
                          │  → plain English answer    │
                          │        │                   │
                          ▼        ▼                   │
                    Answer displayed                   │
                    in chat interface                  │
                                                       │
  Opens Account     ──►  read_graph()  ───────────────►┤
  Graph tab               │            fetch all nodes │
                          │            and edges       │
                          ▼                            │
                    pyvis Network                      │
                    builds HTML                        │
                    interactive graph                  │
                    rendered in browser                │
                                                       └─ persistent
```

---

## Table of Contents

1. [The Problem — A Story from the Field](#1-the-problem--a-story-from-the-field)
2. [The ROI Case — What This Actually Saves](#2-the-roi-case--what-this-actually-saves)
3. [Why This Gap Exists — The Two-Sided View](#3-why-this-gap-exists--the-two-sided-view)
4. [What Makes This "Agentic" — Not Just AI-Assisted](#4-what-makes-this-agentic--not-just-ai-assisted)
5. [Tool Selection — Every Decision Explained](#5-tool-selection--every-decision-explained)
6. [High Level Design — Three Capabilities, One App](#6-high-level-design--three-capabilities-one-app)
7. [Neo4j — Why a Graph Database Changes Everything](#7-neo4j--why-a-graph-database-changes-everything)
8. [Neo4j Setup — From Zero to Running Database](#8-neo4j-setup--from-zero-to-running-database)
9. [Local Setup — Step by Step](#9-local-setup--step-by-step)
10. [Streamlit Cloud Deployment](#10-streamlit-cloud-deployment)
11. [graph.py Deep Dive — The Technical Heart](#11-graphpy-deep-dive--the-technical-heart)
12. [prompts.py — The Intelligence Layer](#12-promptspy--the-intelligence-layer)
13. [Lessons Learned — What Broke and Why](#13-lessons-learned--what-broke-and-why)
14. [What's Next — v2 Roadmap](#14-whats-next--v2-roadmap)

---

## 1. The Problem — A Story from the Field

It is 9 PM the night before a discovery call with a fintech company you have never worked with. You open a browser tab.

You search for their latest annual report. You find a press release about a funding round. You check LinkedIn for who leads their data team. You look at their job postings to infer their tech stack. You read three analyst pieces about their competitive position. You try to remember what their main product actually does. You check if they have been in the news recently.

Ninety minutes later you have six browser tabs open, a half-filled notes document, and a vague sense that you should have started earlier. The call is tomorrow at 9 AM.

This is the pre-sales research problem. It is not dramatic. It is not unusual. It happens before every discovery call, for every solutions engineer, at every company. And it is almost entirely manual.

**The Prospect Intelligence Agent solves this.** You type a company name. In under 60 seconds, you get a structured, source-grounded intelligence brief — company snapshot, data maturity signals, pain points, competitive landscape, discovery strategy, and key stakeholders. The research is done. You read it in 5 minutes. You walk into the call prepared.

---

## 2. The ROI Case — What This Actually Saves

Before building anything, the value case needs to be clear. If it cannot be expressed in numbers, it is an idea, not a solution.

### Time saved per call

| Activity | Manual research | With this tool |
|---|---|---|
| Company background | 20 min | 0 min |
| Tech stack signals | 15 min | 0 min |
| Pain point hypothesis | 10 min | 0 min |
| Stakeholder identification | 10 min | 0 min |
| Competitive positioning | 15 min | 0 min |
| Discovery question prep | 10 min | 0 min |
| **Total** | **~80 minutes** | **~5 minutes (read brief)** |

**Time saved per call: ~75 minutes**

### At scale

A solutions engineer who runs 3 discovery calls per week saves:
- **75 minutes × 3 = 225 minutes per week**
- **225 × 48 working weeks = ~180 hours per year**
- That is more than **4 full working weeks** of research time recovered annually

### Quality uplift

Time saving is only half the story. The other half is quality. Manual research produces inconsistent outputs — what you find depends on which search queries you run, how much time you have, and how familiar you are with the industry. The agent produces a consistent, structured brief every time, grounded in live data, with sources cited. The floor of preparation quality rises significantly.

### The territory intelligence multiplier

The third ROI element is the one most people miss. Every brief saved to the knowledge graph makes the entire territory more queryable. After 10 accounts, you can ask: "Which of my prospects use Redshift?" After 20, "What is the most common pain point across my fintech accounts?" These cross-account insights are impossible from reading briefs one at a time. They become the basis of territory planning, executive conversations, and competitive strategy — work that previously did not happen because the data did not exist in a usable form.

---

## 3. Why This Gap Exists — The Two-Sided View

I have worked on both sides of the enterprise technology sale — the technical side that builds and architects solutions, and the commercial side that positions and sells them. That dual perspective is what made this gap visible to me.

**From the technical side**, the capability to do this has existed for years. Search APIs, language models, structured data extraction, graph databases — none of these are new. The engineering required to wire them together is not especially complex. The gap is not technical.

**From the commercial side**, the problem is real and daily. Pre-sales professionals are smart, domain-expert people who spend a disproportionate amount of time on low-value research tasks that a machine could do better and faster. The gap is not awareness of the problem.

**The gap is in the middle.** Technical people build tools for technical people. Commercial people identify problems but cannot build solutions. The intersection — someone who understands the commercial pain point *and* can build an AI-powered solution to address it — is almost empty.

This project lives in that intersection. It is not a toy demo. It is a working tool built by someone who has felt the problem firsthand and had the technical solutioning capability to frame and build the answer.

---

## 4. What Makes This "Agentic" — Not Just AI-Assisted

The word "agentic" is overused. It is worth being precise about what it means in this context, because the distinction matters for understanding why this approach is different from simply asking an AI a question.

A standard AI interaction looks like this:
```
User question → AI generates text from training data → Response
```

An agentic workflow looks like this:
```
User goal → AI plans steps → Uses tools → Evaluates results → 
Synthesises across sources → Produces structured deliverable
```

**In this project, three things make it genuinely agentic:**

### Tool use — the AI acts, not just responds
Claude does not draw on training data alone. It is given a web search tool and decides when and how to use it. For a company name like "Zomato", it forms multiple search queries — earnings reports, job postings, technology news, competitive landscape — evaluates the results, and synthesises across them. The user provides a goal. The agent determines the method.

### Multi-step reasoning — the AI plans before executing
A single company name triggers an internal sequence the user never sees: decide what information is needed → form search queries → evaluate relevance of results → synthesise across sources → structure into 7 sections → extract entities → write to graph. The user sees one input and one output. The agent handles everything in between.

### Structured, goal-oriented output — a deliverable, not a conversation
The output is not a chat reply. It is a formatted, section-structured document engineered to be read in 5 minutes before a call. This distinction matters because the prompt engineers the output *format*, not just the content — and the format is what makes the output immediately usable without further processing.

---

## 5. Tool Selection — Every Decision Explained

Every tool in this stack was chosen deliberately. Here is the reasoning behind each choice.

### Python
Python is the universal language of data, AI, and automation. Every library needed for this project — the Anthropic SDK, Neo4j driver, Streamlit, pyvis — has a mature, well-documented Python package. For a domain expert building an AI-powered tool without a software engineering background, Python's readable syntax and massive community make it the only sensible choice.

**Alternatives considered:** JavaScript/Node.js (steeper learning curve, less AI/data tooling), R (strong in data analysis, weak in web applications).

### Streamlit
Streamlit turns a Python script into a deployed web application with almost no frontend code. A working, interactive UI requires roughly 5 lines of Streamlit code. For demonstrating a working tool to a professional audience — not building a polished product — Streamlit is exactly right. It removes the entire frontend engineering problem.

**Alternatives considered:** Flask + React (requires frontend knowledge), Django (overkill for a demo), Gradio (less flexible UI).

### Anthropic Claude API
Claude was chosen over alternatives for three specific reasons:

**Structured output reliability.** Claude consistently follows complex prompt formatting instructions. When the brief prompt specifies `## COMPANY SNAPSHOT` as a section header, Claude produces exactly that — every time. Reliable section headers are what allows `app.py` to parse the brief programmatically and display each section in a separate expander. Other models were less consistent on this.

**Web search integration.** Claude's built-in web search tool means no external search API is needed. One API call handles both research and synthesis. With OpenAI, you would need to integrate a separate search API and manage the orchestration yourself.

**Cost at this scale.** At approximately $0.05 per brief, Claude Opus delivers enterprise-quality research output at a cost that makes demonstration and sharing viable.

### Neo4j Aura Free
A relational database could store brief data as rows. Neo4j stores it as a network of connected entities. The choice is not arbitrary — it is the difference between answering "what do I know about this one company?" and "what patterns exist across my entire territory?"

Cross-account pattern detection — shared tools, overlapping pain points, common competitors — is a graph traversal problem. It maps naturally to Neo4j. It does not map naturally to SQL JOINs.

Neo4j Aura Free provides cloud hosting with no installation, no credit card, and 200MB storage — enough for hundreds of accounts.

**Alternatives considered:** PostgreSQL (wrong data model for relationship traversal), MongoDB (document store, not graph), SQLite (local only, no persistence across deployments).

### pyvis
pyvis renders interactive network visualisations as HTML — with physics simulation, zoom, pan, drag, hover tooltips — in roughly 20 lines of Python. The resulting HTML can be embedded directly in Streamlit. Building the same visualisation in D3.js or Cytoscape would require writing JavaScript. pyvis removes that entirely.

### Cost Summary

| Tool | Cost |
|---|---|
| Python, Streamlit, pyvis, python-dotenv | Free |
| Neo4j Aura Free | Free (200MB storage) |
| GitHub + Streamlit Cloud | Free |
| Anthropic Claude API | ~$0.05 per brief |
| **Total monthly (10 briefs)** | **~$0.50** |

---

## 6. High Level Design — Three Capabilities, One App

The application has three tabs, each addressing a different dimension of the pre-sales intelligence problem.

### Tab 1 — Brief Generator
**The problem it solves:** Pre-call research takes 60–90 minutes manually.  
**How it works:** One input (company name) → Claude researches live web sources → 7-section structured brief streamed to the screen in under 60 seconds.  
**The output:** A document you can read in 5 minutes that covers everything you need for a first discovery call.

### Tab 2 — Territory Chat
**The problem it solves:** Individual briefs are siloed — you cannot query across them.  
**How it works:** Natural language question → Claude generates a Cypher database query → query runs against Neo4j → results returned as plain English.  
**The output:** Answers to questions like "which of my prospects use Redshift?" or "what is the most common pain point across my fintech accounts?" — questions that are impossible to answer from individual briefs.

### Tab 3 — Account Universe Graph
**The problem it solves:** Territory patterns are invisible in flat text.  
**How it works:** Every brief saved to the knowledge graph populates an interactive network visualisation. Nodes are entities (companies, tools, pain points, use cases, stakeholders). Edges are relationships between them.  
**The output:** A visual map of your entire territory where shared nodes — a tool used by three companies, a pain point common to five accounts — become immediately visible.

### The Brief Output — 7 Sections

| Section | What it covers |
|---|---|
| Company Snapshot | Revenue, scale, business model, recent news, strategic priorities |
| Data Maturity Signals | Current tools, hiring patterns, estimated maturity level |
| Pain Points & Business Challenges | Top 3–5 data pain points with urgency indicators |
| Platform Use Case Fit | Top 3 use cases tied to specific pain points |
| Competitive Landscape | Incumbent tools, competitor signals, objections to prepare for |
| Discovery Call Strategy | Opening question, 3 tailored discovery questions, demo angle |
| Key People to Know | Relevant stakeholder roles and their likely priorities |

---

## 7. Neo4j — Why a Graph Database Changes Everything

To understand why Neo4j was chosen, it helps to see what the same data looks like in a traditional database versus a graph.

### Traditional database view

```
┌──────────────┬──────────────┬──────────────────────────┐
│ Company      │ Tool         │ Relationship             │
├──────────────┼──────────────┼──────────────────────────┤
│ Zomato       │ Kafka        │ USES_TOOL                │
│ Zomato       │ Spark        │ USES_TOOL                │
│ Zomato       │ Redshift     │ USES_TOOL                │
│ PhonePe      │ Kafka        │ USES_TOOL                │
│ PhonePe      │ Flink        │ USES_TOOL                │
│ HDFC Bank    │ Kafka        │ USES_TOOL                │
└──────────────┴──────────────┴──────────────────────────┘

Question: "Which companies share Kafka?"
Answer requires: SELECT + GROUP BY + HAVING — multiple operations
```

### Graph database view

```
                    (Zomato)
                       │
                  USES_TOOL
                       │
(HDFC Bank)──USES_TOOL──►(Kafka)◄──USES_TOOL──(PhonePe)
                       │
                  USES_TOOL
                       │
                    (Spark)

Question: "Which companies share Kafka?"
Answer: Follow the edges — immediate traversal, one operation
```

The shared node (Kafka) with multiple inbound edges is instantly visible. In a flat table, it is hidden inside rows. In a graph, it is a visual fact.

### The data model

**Nodes (the entities):**

| Label | What it represents | Example |
|---|---|---|
| `Company` | A researched prospect | Zomato, PhonePe, HDFC Bank |
| `Tool` | A data/analytics technology | Kafka, Redshift, dbt |
| `Stakeholder` | A role at the company | Head of Data Science, VP Engineering |
| `PainPoint` | A business/data challenge | Fragmented pipelines, real-time latency |
| `UseCase` | A platform use case | Unified data platform, Real-time analytics |
| `Competitor` | A competing vendor | Databricks, BigQuery, Azure Synapse |
| `Industry` | The sector | Fintech, E-commerce, Logistics |

**Relationships (the connections):**

| Relationship | Direction | Meaning |
|---|---|---|
| `USES_TOOL` | Company → Tool | This company uses this tool |
| `HAS_STAKEHOLDER` | Company → Stakeholder | This role exists at this company |
| `HAS_PAIN` | Company → PainPoint | This company has this pain point |
| `FITS_USECASE` | Company → UseCase | This use case applies here |
| `COMPETES_WITH` | Company → Competitor | This vendor is active at this account |
| `BELONGS_TO` | Company → Industry | This company operates in this sector |

### What the graph looks like after 5 accounts

```
                           (Fragmented pipelines)
                          ↗ HAS_PAIN    ↑ HAS_PAIN
               (Zomato)                  (Swiggy)
              ↗ USES_TOOL ↘           ↗ USES_TOOL ↘
           (Kafka)      (Spark)    (Kafka)      (dbt)
              ↑ USES_TOOL                ↑ USES_TOOL
           (PhonePe)──────USES_TOOL──────(HDFC Bank)
              ↘ HAS_PAIN                ↗ HAS_PAIN
               (Real-time latency) ─────
```

Kafka appearing as a hub with four inbound edges immediately tells you: this is a priority technology in your territory. That insight does not exist anywhere in the four individual briefs.

---

## 8. Neo4j Setup — From Zero to Running Database

This section is written for someone who has never used Neo4j before.

### Step 1 — Create an account
Go to [neo4j.com/cloud/aura-free](https://neo4j.com/cloud/aura-free) → click **Start Free** → sign up with Google or email. No credit card required.

### Step 2 — Create a free database instance
After logging in → click **New Instance** → select **AuraDB Free** (not AuraDB Professional) → choose the region closest to you → click **Create Instance**.

### Step 3 — Save your credentials immediately
⚠️ **Critical:** A popup appears with your credentials. **The password is shown only once.** Copy all three values immediately before closing the popup:

```
Connection URI:  neo4j+s://xxxxxxxx.databases.neo4j.io
Username:        neo4j  ← always this, regardless of instance ID
Password:        auto-generated password ← copy this NOW
```

Save these to your `.env` file:
```
NEO4J_URI=neo4j+s://xxxxxxxx.databases.neo4j.io
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=your-password-here
```

### Step 4 — Wait for the instance
Status changes from **Creating** → **Running** (green dot) in about 90 seconds.

### Step 5 — Test the connection
With your virtual environment active:
```bash
python src/graph.py
```
Expected: `✅ Connected to Neo4j successfully!`

### Step 6 — Explore your data with Neo4j Query
In the Aura console, click **Query** in the left sidebar. Run these to explore your data after generating briefs:

```cypher
-- See everything in your graph
MATCH (n) RETURN n LIMIT 50

-- See all companies and their tools
MATCH (c:Company)-[:USES_TOOL]->(t:Tool)
RETURN c.name, t.name

-- Find the most common tools across accounts
MATCH (c:Company)-[:USES_TOOL]->(t:Tool)
RETURN t.name, count(c) as company_count
ORDER BY company_count DESC

-- Find the most common pain points
MATCH (c:Company)-[:HAS_PAIN]->(p:PainPoint)
RETURN p.name, count(c) as company_count
ORDER BY company_count DESC
```

### Important operational notes

| Behaviour | What to do |
|---|---|
| Instance auto-pauses after ~3 days | Resume in Aura console |
| Authentication failure after resume | Go to `...` → Recover credentials → update `.env` and Streamlit secrets |
| Username field shows instance ID | Always use `neo4j` as the username — the instance ID belongs in the URI only |
| Data disappears after pause/resume | Regenerate and re-save your briefs |

---

## 9. Local Setup — Step by Step

### Prerequisites
- VS Code installed ([code.visualstudio.com](https://code.visualstudio.com))
- Python 3.11+ installed — on Windows, tick **"Add Python to PATH"** during install
- Neo4j Aura Free account and credentials (Section 8)
- Anthropic API key ([console.anthropic.com](https://console.anthropic.com))

### Step 1 — Get the code
```bash
git clone https://github.com/rahulsahay123/rahulsahay_repo.git
cd rahulsahay_repo/Other-Technologies/Prospect-Intelligence
```

### Step 2 — Create a virtual environment
```bash
python -m venv venv
```

### Step 3 — Activate it
**Windows:**
```bash
# If you get a security error, run this first:
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser

venv\Scripts\activate
```
**Mac/Linux:**
```bash
source venv/bin/activate
```
You should see `(venv)` at the start of your terminal prompt. Always check for this before running anything.

### Step 4 — Install dependencies
```bash
pip install -r requirements.txt
```

### Step 5 — Create your `.env` file
Create a file named `.env` in the `Prospect-Intelligence/` folder:
```
ANTHROPIC_API_KEY=sk-ant-your-key-here
NEO4J_URI=neo4j+s://your-instance.databases.neo4j.io
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=your-password-here
```

### Step 6 — Test Neo4j connection
```bash
python src/graph.py
```
Expected: `✅ Connected to Neo4j successfully!`

### Step 7 — Run the app
```bash
streamlit run app.py
```
Opens automatically at `http://localhost:8501`

### File structure
```
Prospect-Intelligence/
├── app.py              ← Main Streamlit app (3 tabs)
├── requirements.txt    ← Python dependencies
├── README.md           ← This document
├── .streamlit/
│   └── config.toml    ← Theme settings
└── src/
    ├── graph.py        ← All Neo4j operations
    └── prompts.py      ← All AI prompts
```

---

## 10. Streamlit Cloud Deployment

Streamlit Cloud gives you a free public URL. Every GitHub push automatically redeploys.

### Step 1 — Grant Streamlit access to your private repo
1. Go to `github.com/settings/installations`
2. Find **Streamlit** → click **Configure**
3. Under **Repository access** → add your repo → Save

### Step 2 — Create a new app
1. Go to [share.streamlit.io](https://share.streamlit.io) → **New app**
2. Fill in:

| Field | Value |
|---|---|
| Repository | `rahulsahay123/rahulsahay_repo` |
| Branch | `main` |
| Main file path | `Other-Technologies/Prospect-Intelligence/app.py` |
| App URL | `rahulsahay123-prospect-intelligence` |

### Step 3 — Add secrets
Click **Advanced settings** → paste:
```toml
ANTHROPIC_API_KEY = "sk-ant-..."
NEO4J_URI = "neo4j+s://124034ce.databases.neo4j.io"
NEO4J_USERNAME = "neo4j"
NEO4J_PASSWORD = "your-password"
```

### Step 4 — Deploy
Click **Deploy**. First deployment takes 2–3 minutes.

### Troubleshooting

| Error | Cause | Fix |
|---|---|---|
| `ModuleNotFoundError: graph` | Missing `sys.path` for `src/` folder | First two lines of `app.py` must be the `sys.path.insert` lines |
| `Neo4j authentication failure` | Wrong password in secrets | Reset in Aura console → update secrets |
| `Username` auth error | Username set to instance ID | Username must always be `neo4j` |
| `Failed to fetch dynamically imported module` | Browser has cached stale JS | Hard refresh: `Ctrl+Shift+R` |
| Nodes show 0 after working before | Instance was paused and reset | Recover credentials, re-save briefs |

---

## 11. graph.py Deep Dive — The Technical Heart

`graph.py` is the database layer. `app.py` handles UI and API calls. `graph.py` handles everything Neo4j — connecting, writing, reading, querying. This section explains every function from the inside out.

### 11.1 The Connection

```python
NEO4J_URI      = os.getenv("NEO4J_URI")
NEO4J_USERNAME = os.getenv("NEO4J_USERNAME", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD")

def get_driver():
    return GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USERNAME, NEO4J_PASSWORD))
```

**What this does:**
Reads credentials from environment variables and returns a Neo4j Driver — the object that represents an open connection to the database. Every function that needs the database calls `get_driver()` first, then closes the driver with `driver.close()` when finished. Opening and closing per function (rather than keeping one persistent connection) avoids connection leaks, which are a common source of hard-to-debug failures.

**Why environment variables, not hardcoded values?**
Any code committed to GitHub with hardcoded credentials is a security risk. Environment variables keep secrets out of the codebase entirely. Locally they come from `.env`. In production they come from Streamlit Cloud secrets. The code never changes between environments — only the secrets file does.

### 11.2 Writing Data — `write_to_graph(entities)`

This function is the bridge between the AI output and the database. It takes a Python dictionary (the JSON Claude extracted from the brief) and writes it to Neo4j as a network of nodes and relationships.

**Input — what it receives:**
```python
{
  "company":      "Zomato Limited",
  "industry":     "Food Technology",
  "tools":        ["Apache Kafka", "Apache Spark", "Amazon Redshift"],
  "stakeholders": ["Head of Data Science", "VP Engineering"],
  "pain_points":  ["Fragmented data pipelines", "Real-time latency"],
  "use_cases":    ["Unified data platform", "Real-time analytics"],
  "competitors":  ["Databricks", "Google BigQuery"]
}
```

**Processing — what happens to each field:**

**Company node — always first:**
```python
session.run("MERGE (c:Company {name: $name})", name=company)
```
`MERGE` = "find this node if it exists, create it if it doesn't." This is critical. If you run the same company twice, you still get one node, not two. Without `MERGE`, every run would create duplicate nodes and the graph would become meaningless.

**Industry + relationship:**
```python
session.run("""
    MERGE (i:Industry {name: $industry})
    MERGE (c:Company {name: $company})
    MERGE (c)-[:BELONGS_TO]->(i)
""", industry=industry, company=company)
```
Three MERGEs in one query: create/find the Industry node, find the Company node, create/find the relationship between them.

**Tools — looping through the list:**
```python
for tool in entities.get("tools", []):
    session.run("""
        MERGE (t:Tool {name: $tool})
        MERGE (c:Company {name: $company})
        MERGE (c)-[:USES_TOOL]->(t)
    """, tool=tool, company=company)
```
Each tool becomes one Tool node. If Kafka already exists from a previous company, `MERGE` finds it rather than creating a duplicate. The new company's `USES_TOOL` edge is added to the existing Kafka node. This is how shared nodes accumulate multiple edges — which is exactly what makes the graph valuable.

**What gets written for one company:**
```
Before:  (empty graph)

After:   (Zomato Limited)──BELONGS_TO──►(Food Technology)
                 │──USES_TOOL──►(Kafka)
                 │──USES_TOOL──►(Spark)
                 │──USES_TOOL──►(Redshift)
                 │──HAS_STAKEHOLDER──►(Head of Data Science)
                 │──HAS_PAIN──►(Fragmented data pipelines)
                 │──FITS_USECASE──►(Unified data platform)
                 └──COMPETES_WITH──►(Databricks)
```

**After adding a second company that also uses Kafka:**
```
(Zomato Limited)──USES_TOOL──►(Kafka)◄──USES_TOOL──(PhonePe)
                                  ↑
                           SHARED NODE
                     one node, two inbound edges
                     = cross-account pattern
```

### 11.3 Reading the Graph — `read_graph()`

```python
def read_graph():
    # Query 1: all nodes
    result = session.run("MATCH (n) RETURN n, labels(n) as labels")
    for record in result:
        node  = record["n"]
        label = record["labels"][0]
        nodes.append({
            "id":    node.element_id,  # internal unique ID
            "name":  node.get("name"), # display label
            "label": label             # Company / Tool / PainPoint / etc.
        })

    # Query 2: all relationships
    result = session.run(
        "MATCH (a)-[r]->(b) RETURN a, b, type(r) as rel_type"
    )
    for record in result:
        edges.append({
            "source": record["a"].element_id,
            "target": record["b"].element_id,
            "type":   record["rel_type"]
        })

    return nodes, edges
```

**What pyvis does with this:**
`app.py` loops through the nodes list → calls `net.add_node()` for each (colour determined by label) → loops through edges → calls `net.add_edge()` for each → saves as HTML → renders in Streamlit via `st.components.v1.html()`. The physics simulation (node repulsion, spring forces) is handled entirely by pyvis and the vis.js library it wraps.

### 11.4 Territory Chat — `run_cypher(query)`

```python
def run_cypher(query: str) -> list:
    driver  = get_driver()
    results = []
    try:
        with driver.session() as session:
            result = session.run(query)
            for record in result:
                results.append(dict(record))
    except Exception as e:
        results = [{"error": str(e)}]  # never crash, always return something
    finally:
        driver.close()
    return results
```

**The full Territory Chat flow:**
```
User:    "Which companies use Kafka?"
            │
            ▼
CYPHER_PROMPT + question → Claude API
            │
            ▼
Claude returns Cypher:
MATCH (c:Company)-[:USES_TOOL]->(t:Tool)
WHERE toLower(t.name) CONTAINS 'kafka'
RETURN c.name
            │
            ▼
run_cypher() executes against Neo4j
            │
            ▼
Returns: [{"c.name": "Zomato Limited"}, {"c.name": "PhonePe"}]
            │
            ▼
ANSWER_PROMPT + question + results → Claude API
            │
            ▼
"Two of your accounts use Kafka: Zomato Limited and PhonePe."
```

The error handling is important: `except Exception as e: results = [{"error": str(e)}]` ensures that a malformed Cypher query (which Claude occasionally generates) does not crash the application — it returns an error dictionary that Claude can interpret and report gracefully.

### 11.5 Sidebar Stats — `get_graph_stats()`

```python
def get_graph_stats() -> dict:
    for label in ["Company", "Tool", "PainPoint", "UseCase",
                  "Stakeholder", "Industry", "Competitor"]:
        count = session.run(
            f"MATCH (n:{label}) RETURN count(n) as count"
        ).single()["count"]
        stats[label] = count
    return stats
# Returns: {"Company": 5, "Tool": 47, "PainPoint": 23, ...}
```

This runs on every page load and powers the Territory Overview metric cards in the sidebar — giving you a live count of everything in your knowledge base. Seven simple COUNT queries, one per node type.

### 11.6 Complete Function Reference

| Function | Input | Output | Called by |
|---|---|---|---|
| `get_driver()` | None | Neo4j Driver object | All other functions |
| `test_connection()` | None | True/False + print | Terminal test only |
| `write_to_graph(entities)` | Dict from Claude | None (writes to DB) | app.py save button |
| `read_graph()` | None | (nodes list, edges list) | app.py graph tab |
| `run_cypher(query)` | Cypher string | List of dicts | app.py chat tab |
| `get_graph_stats()` | None | Dict of label counts | app.py sidebar |

---

## 12. prompts.py — The Intelligence Layer

Four prompts power the entire application. Each is engineered for a specific task.

### BRIEF_PROMPT
Instructs Claude to use web search and produce a 7-section brief with exact `## SECTION NAME` headers. The consistent headers are what allow `app.py` to parse the brief programmatically using `brief_text.split(f"## {section}")`. If headers were inconsistent, parsing would fail. The prompt also includes a `## METRICS SUMMARY` block with key-value pairs that map directly to the four metric cards.

### EXTRACTION_PROMPT
Returns **only** a valid JSON object. The instruction `Return ONLY the JSON. Nothing else.` is explicit because Claude occasionally adds explanatory text before or after JSON — which breaks `json.loads()`. The prompt also specifies field-level constraints (pain points max 8 words, stakeholders as role titles not names) to keep the graph data clean and queryable.

### CYPHER_PROMPT
Converts natural language questions to Cypher database queries. It includes the full schema (all node labels and relationship types) so Claude generates valid queries. The instruction to use `toLower()` for case-insensitive matching means "Which companies use kafka?" and "Which companies use Kafka?" produce the same results.

### ANSWER_PROMPT
Converts raw query results (a list of dictionaries) to plain English. The instruction `never mention Cypher, Neo4j, or databases` is deliberate — users are pre-sales professionals, not database engineers. The answer should read like a colleague responding to a question, not a database console returning rows.

---

## 13. Lessons Learned — What Broke and Why

Every non-trivial project generates unexpected failures. These are the ones worth documenting.

### `sys.path` is not optional when using subdirectories
When `graph.py` and `prompts.py` live in `src/`, `app.py` cannot import them without adding `src/` to the Python module search path. The fix is two lines at the very top of `app.py` — before any other imports:
```python
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))
```
Forgetting this causes a `ModuleNotFoundError` that only surfaces on deployment, not locally, because the local working directory happens to resolve the import.

### Neo4j Aura Free resets on pause
The free tier pauses automatically after ~3 days of inactivity. When it resumes, it sometimes generates a new password. The symptom is an authentication failure with correct-looking credentials. The fix: Aura console → `...` → Recover database credentials → new password → update Streamlit secrets.

### Username ≠ Instance ID
The NEO4J_URI contains the instance ID (`124034ce.databases.neo4j.io`). The NEO4J_USERNAME is always `neo4j`. These are two different things. Putting the instance ID in the username field produces an authentication error that looks identical to a wrong password error.

### MERGE beats CREATE for graph integrity
Using `CREATE` instead of `MERGE` in write operations causes duplicate nodes — a second brief about Zomato creates a second Zomato node instead of adding edges to the existing one. The entire value of the graph (shared nodes between accounts) depends on `MERGE` being used correctly everywhere.

### Streaming makes long waits acceptable
Without streaming, a 60-second API call means a 60-second spinner. With streaming (`client.messages.stream()`), text appears from the first second. The perceived wait time drops dramatically even though the actual time is identical. For user experience, this is the single highest-value change in the codebase.

### Security changes break working deployments
When credentials were moved from pre-filled inputs to server-side-only variables, the app broke on cloud deployment while continuing to work locally. The lesson: make one change at a time, test on cloud after each change, and always have a rollback version committed to GitHub before making security-related changes.

---

## 14. What's Next — v2 Roadmap

The foundation is working. These are the enhancements that would make the most meaningful difference.

| Feature | Why it matters | Complexity |
|---|---|---|
| Stakeholder → UseCase direct linkage | Answer "who should I talk to about real-time analytics at Zomato?" | Low |
| `PAIN_MAPS_TO` relationship | Show the full chain: pain point → use case → business outcome | Low |
| Token audit + spend cap | Track API usage, protect shared demo from abuse | Medium |
| Demo Customisation Agent | Rewrite standard demo scripts for specific prospect priorities | Medium |
| Competitive Battle Card Agent | Live battle cards with objection handlers per account | Medium |
| Natural language graph queries | Ask the graph questions without predefined Cypher templates | Medium |
| PDF export | Download the brief as a formatted document | Low |
| CRM integration | Push brief data directly to Salesforce or HubSpot | High |

---

*Built by Rahul Sahay*  
*Pre-Sales Professional with hands-on solutioning experience across both technical and commercial dimensions of enterprise technology*  
*April 2026*
