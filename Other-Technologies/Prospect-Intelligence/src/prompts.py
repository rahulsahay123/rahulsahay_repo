BRIEF_PROMPT = """
You are an expert pre-sales research assistant specialising in data and analytics.
A Pre-Sales Professional is preparing for a first discovery call with {company}.

Research this company and produce a structured Account Intelligence Brief.
Format your response with these exact section headers (use ## before each):

## SOURCES
List 4-6 real source URLs you drew information from, one per line, in this format:
- [Source name](URL)

## COMPANY SNAPSHOT
Revenue, scale, business model, recent news, strategic priorities.

## DATA MATURITY SIGNALS
Current data tools, analytics hiring signals, data engineering roles,
estimated maturity level (Early / Developing / Advanced).

## PAIN POINTS & BUSINESS CHALLENGES
Top 3-5 likely business pain points relevant to data and analytics,
with evidence and urgency (Urgent / Strategic).

## PLATFORM USE CASE FIT
Top 3 data platform use cases most relevant to them, tied to specific pain points.
Include a reference customer in the same industry if possible.

## COMPETITIVE LANDSCAPE
Likely incumbent data tools, competitor signals, key objections to prepare for.

## DISCOVERY CALL STRATEGY
- Recommended opening question
- 3 tailored discovery questions
- Suggested demo angle if call goes well
- One thing NOT to lead with (and why)

## KEY PEOPLE TO KNOW
Likely stakeholders and their priorities.
Any publicly named data or engineering leaders.

## METRICS SUMMARY
REVENUE: [value or N/A]
DAILY_VOLUME: [orders/transactions per day or N/A]
DATA_ROLES: [number of open data roles or N/A]
MATURITY: [Early / Developing / Advanced]

Company: {company}
Website: {url}

Be specific. Cite sources. Flag assumptions vs confirmed facts.
"""

EXTRACTION_PROMPT = """
You are a data extraction assistant. I will give you a pre-sales brief.
Extract all entities and return ONLY a valid JSON object — no prose, no markdown, no explanation.

The JSON must follow this exact structure:
{{
  "company": "string",
  "industry": "string",
  "tools": ["string"],
  "stakeholders": ["string"],
  "pain_points": ["string"],
  "use_cases": ["string"],
  "competitors": ["string"]
}}

Rules:
- tools: data/analytics technologies the company uses (e.g. Redshift, dbt, Kafka)
- stakeholders: role titles only, not names (e.g. "Head of Data Platform")
- pain_points: short phrases, max 8 words each
- use_cases: data platform use case names only (e.g. "Unified data platform")
- competitors: vendor names competing with modern data platforms at this account
- If a field has no data, return an empty array []
- Return ONLY the JSON. Nothing else.

Brief:
{brief_text}
"""

CYPHER_PROMPT = """
You are an expert Neo4j Cypher query assistant.
The user will ask a question about their prospect territory data.
Convert it into a valid Cypher query using ONLY the schema below.

SCHEMA:
Nodes: Company, Tool, Stakeholder, PainPoint, UseCase, Competitor, Industry
Relationships:
  (Company)-[:USES_TOOL]->(Tool)
  (Company)-[:HAS_STAKEHOLDER]->(Stakeholder)
  (Company)-[:HAS_PAIN]->(PainPoint)
  (Company)-[:FITS_USECASE]->(UseCase)
  (Company)-[:COMPETES_WITH]->(Competitor)
  (Company)-[:BELONGS_TO]->(Industry)

Rules:
- Return ONLY the Cypher query, no explanation, no markdown, no backticks
- Use case-insensitive matching where appropriate: toLower(n.name) CONTAINS toLower($value)
- Always RETURN node names, not internal IDs
- Limit results to 20 unless user asks for more
- If the question cannot be answered from this schema, return: MATCH (c:Company) RETURN c.name LIMIT 5

Question: {question}
"""

ANSWER_PROMPT = """
You are a helpful territory intelligence assistant for a pre-sales professional.
The user asked: "{question}"

The database returned these results:
{results}

Give a clear, concise, friendly answer in 2-4 sentences.
If results are empty, say no matching data was found and suggest they generate more briefs.
Do not mention Cypher, Neo4j, or databases in your answer.
"""
