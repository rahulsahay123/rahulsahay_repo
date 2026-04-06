# Quickstart: Customizing Cortex Code — AGENTS.md and Custom Skills

**Duration:** 60–90 minutes
**Skill Level:** Intermediate (assumes basic CoCo and Snowflake experience)
**What you'll build:** A fully customized CoCo workspace — persistent conventions via AGENTS.md, three production-ready custom skills (Data Quality Checklist, Deployment Preflight, Schema Audit), and a combined workflow that demonstrates how AGENTS.md and skills compose together.

---

## What You Will Learn

- How to create and configure AGENTS.md for persistent CoCo instructions
- How to verify AGENTS.md is shaping CoCo's behavior
- How to explore and trigger CoCo's built-in skills
- How to create custom skills in `.snowflake/cortex/skills/`
- How to write effective SKILL.md files (frontmatter, triggers, instructions, output format)
- How to test and iterate on custom skills
- How AGENTS.md conventions automatically flow into skill execution
- How to combine multiple skills into a single workflow

---

## Before You Start: Key Concepts

| Term | What It Means |
|---|---|
| **AGENTS.md** | A markdown file at the workspace root that CoCo reads automatically in every conversation. Contains persistent instructions — naming conventions, SQL style, environment defaults |
| **Built-in Skill** | A Snowflake-maintained knowledge module that CoCo loads on demand — cost intelligence, governance, data quality, ML, dbt, etc. |
| **Custom Skill (Personal Skill)** | A SKILL.md file you create in `.snowflake/cortex/skills/` to encode your own workflows |
| **SKILL.md** | The markdown file that defines a custom skill — contains YAML frontmatter (name, description) and instructions for CoCo |
| **Skill Composition** | When a custom skill runs, CoCo merges the skill's instructions with AGENTS.md conventions automatically |
| **Agent Loop** | CoCo's workflow: Interpret → Plan (TODO list) → Execute (tool calls) → Validate → Respond |
| **`/` Menu** | Type `/` in the CoCo message box to see and invoke available skills (built-in + personal) |

---

## Prerequisites

### 1. Snowflake Account with Cortex Code Access

Your user needs these database roles:

```sql
-- Verify your CoCo access (run as ACCOUNTADMIN if granting)
GRANT DATABASE ROLE SNOWFLAKE.COPILOT_USER TO ROLE <your_role>;
GRANT DATABASE ROLE SNOWFLAKE.CORTEX_AGENT_USER TO ROLE <your_role>;
```

### 2. A Snowsight Workspace

This entire quickstart runs inside a **Snowsight Workspace**. If you don't have one:

1. In Snowsight, go to **Projects → Workspaces**
2. Click **+ Create** to create a new workspace
3. Name it `coco-skills-lab` (or any name you prefer)

### 3. ACCOUNTADMIN Role (for setup steps)

The sample data setup requires ACCOUNTADMIN. Check yours:

```sql
SELECT CURRENT_ROLE();
-- Should return: ACCOUNTADMIN
-- If not: USE ROLE ACCOUNTADMIN;
```

### 4. A Warehouse

```sql
USE WAREHOUSE COMPUTE_WH;
-- If unavailable, substitute any warehouse you have access to
```

---

## Step 1: Create Sample Data

We need a realistic dataset to test our skills against. We'll create a small analytics environment that mimics a real data engineering team's setup.

### 1.1 Create the Database and Schemas

```sql
USE ROLE ACCOUNTADMIN;
USE WAREHOUSE COMPUTE_WH;

CREATE DATABASE IF NOT EXISTS COCO_SKILLS_DB;

CREATE SCHEMA IF NOT EXISTS COCO_SKILLS_DB.RAW;
CREATE SCHEMA IF NOT EXISTS COCO_SKILLS_DB.STAGING;
CREATE SCHEMA IF NOT EXISTS COCO_SKILLS_DB.MARTS;
```

### 1.2 Create Raw Source Tables

```sql
USE SCHEMA COCO_SKILLS_DB.RAW;

CREATE OR REPLACE TABLE COCO_SKILLS_DB.RAW.ORDERS (
    ORDER_ID NUMBER PRIMARY KEY,
    CUSTOMER_ID NUMBER,
    ORDER_DATE DATE,
    TOTAL_AMOUNT NUMBER(12,2),
    STATUS VARCHAR(20),
    CREATED_AT TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
);

CREATE OR REPLACE TABLE COCO_SKILLS_DB.RAW.CUSTOMERS (
    CUSTOMER_ID NUMBER PRIMARY KEY,
    FIRST_NAME VARCHAR(50),
    LAST_NAME VARCHAR(50),
    EMAIL VARCHAR(100),
    REGION VARCHAR(20),
    CREATED_AT TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
);

CREATE OR REPLACE TABLE COCO_SKILLS_DB.RAW.PRODUCTS (
    PRODUCT_ID NUMBER PRIMARY KEY,
    PRODUCT_NAME VARCHAR(100),
    CATEGORY VARCHAR(50),
    PRICE NUMBER(10,2),
    CREATED_AT TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
);
```

### 1.3 Insert Sample Data

```sql
INSERT INTO COCO_SKILLS_DB.RAW.ORDERS (ORDER_ID, CUSTOMER_ID, ORDER_DATE, TOTAL_AMOUNT, STATUS)
VALUES
    (1, 101, '2026-04-01', 250.00, 'COMPLETED'),
    (2, 102, '2026-04-02', 175.50, 'COMPLETED'),
    (3, 103, '2026-04-03', 320.00, 'PENDING'),
    (4, 101, '2026-04-04', 89.99, 'COMPLETED'),
    (5, 104, '2026-04-05', 450.00, 'SHIPPED'),
    (6, 102, '2026-04-05', 125.00, 'COMPLETED'),
    (7, 105, '2026-04-06', 67.50, 'PENDING'),
    (8, 103, '2026-04-06', 210.00, 'COMPLETED'),
    (9, 106, '2026-04-06', 550.00, 'COMPLETED'),
    (10, 101, '2026-04-06', 99.99, 'PENDING');

INSERT INTO COCO_SKILLS_DB.RAW.CUSTOMERS (CUSTOMER_ID, FIRST_NAME, LAST_NAME, EMAIL, REGION)
VALUES
    (101, 'Alice', 'Johnson', 'alice.j@example.com', 'US-WEST'),
    (102, 'Bob', 'Smith', 'bob.s@example.com', 'US-EAST'),
    (103, 'Carol', 'Williams', 'carol.w@example.com', 'EU-WEST'),
    (104, 'David', 'Brown', 'david.b@example.com', 'US-WEST'),
    (105, 'Eve', 'Davis', 'eve.d@example.com', 'APAC'),
    (106, 'Frank', 'Miller', 'frank.m@example.com', 'US-EAST');

INSERT INTO COCO_SKILLS_DB.RAW.PRODUCTS (PRODUCT_ID, PRODUCT_NAME, CATEGORY, PRICE)
VALUES
    (201, 'Widget Pro', 'Electronics', 49.99),
    (202, 'Gadget Plus', 'Electronics', 129.99),
    (203, 'Office Chair', 'Furniture', 299.00),
    (204, 'Desk Lamp', 'Furniture', 45.00),
    (205, 'Notebook Pack', 'Supplies', 12.99);
```

### 1.4 Create Staging Tables (Some Following Conventions, Some Not)

We intentionally create a mix — some tables follow our naming conventions and some don't. This lets us test the audit skill later.

```sql
USE SCHEMA COCO_SKILLS_DB.STAGING;

-- Follows convention: stg_ prefix + _LOADED_AT column
CREATE OR REPLACE TABLE COCO_SKILLS_DB.STAGING.STG_RAW_ORDERS (
    ORDER_ID NUMBER,
    CUSTOMER_ID NUMBER,
    ORDER_DATE DATE,
    TOTAL_AMOUNT NUMBER(12,2),
    STATUS VARCHAR(20),
    _LOADED_AT TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
);

INSERT INTO COCO_SKILLS_DB.STAGING.STG_RAW_ORDERS
SELECT ORDER_ID, CUSTOMER_ID, ORDER_DATE, TOTAL_AMOUNT, STATUS, CURRENT_TIMESTAMP()
FROM COCO_SKILLS_DB.RAW.ORDERS;

-- Follows convention: stg_ prefix + _LOADED_AT column
CREATE OR REPLACE TABLE COCO_SKILLS_DB.STAGING.STG_RAW_CUSTOMERS (
    CUSTOMER_ID NUMBER,
    FIRST_NAME VARCHAR(50),
    LAST_NAME VARCHAR(50),
    EMAIL VARCHAR(100),
    REGION VARCHAR(20),
    _LOADED_AT TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
);

INSERT INTO COCO_SKILLS_DB.STAGING.STG_RAW_CUSTOMERS
SELECT CUSTOMER_ID, FIRST_NAME, LAST_NAME, EMAIL, REGION, CURRENT_TIMESTAMP()
FROM COCO_SKILLS_DB.RAW.CUSTOMERS;

-- INTENTIONALLY WRONG: no stg_ prefix, no _LOADED_AT column
CREATE OR REPLACE TABLE COCO_SKILLS_DB.STAGING.PRODUCTS_STAGING (
    PRODUCT_ID NUMBER,
    PRODUCT_NAME VARCHAR(100),
    CATEGORY VARCHAR(50),
    PRICE NUMBER(10,2)
);

INSERT INTO COCO_SKILLS_DB.STAGING.PRODUCTS_STAGING
SELECT PRODUCT_ID, PRODUCT_NAME, CATEGORY, PRICE
FROM COCO_SKILLS_DB.RAW.PRODUCTS;

-- INTENTIONALLY STALE: table not updated in this lab (simulates stale data)
CREATE OR REPLACE TABLE COCO_SKILLS_DB.STAGING.STG_RAW_LEGACY_METRICS (
    METRIC_ID NUMBER,
    METRIC_NAME VARCHAR(50),
    METRIC_VALUE NUMBER(10,2),
    _LOADED_AT TIMESTAMP_NTZ
);

INSERT INTO COCO_SKILLS_DB.STAGING.STG_RAW_LEGACY_METRICS
VALUES (1, 'page_views', 1500.00, '2025-12-01 00:00:00');
```

### 1.5 Create a Marts Table

```sql
USE SCHEMA COCO_SKILLS_DB.MARTS;

CREATE OR REPLACE TABLE COCO_SKILLS_DB.MARTS.FCT_REVENUE (
    ORDER_ID NUMBER,
    CUSTOMER_ID NUMBER,
    ORDER_DATE DATE,
    TOTAL_AMOUNT NUMBER(12,2),
    CUSTOMER_REGION VARCHAR(20),
    _LOADED_AT TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
);

INSERT INTO COCO_SKILLS_DB.MARTS.FCT_REVENUE
SELECT
    o.ORDER_ID,
    o.CUSTOMER_ID,
    o.ORDER_DATE,
    o.TOTAL_AMOUNT,
    c.REGION AS CUSTOMER_REGION,
    CURRENT_TIMESTAMP()
FROM COCO_SKILLS_DB.STAGING.STG_RAW_ORDERS o
JOIN COCO_SKILLS_DB.STAGING.STG_RAW_CUSTOMERS c ON o.CUSTOMER_ID = c.CUSTOMER_ID;
```

### 1.6 Verify the Setup

```sql
-- Count all tables across schemas
SELECT TABLE_SCHEMA, TABLE_NAME, ROW_COUNT
FROM COCO_SKILLS_DB.INFORMATION_SCHEMA.TABLES
WHERE TABLE_TYPE = 'BASE TABLE'
ORDER BY TABLE_SCHEMA, TABLE_NAME;
```

**Expected output:** 8 tables across 3 schemas (RAW: 3, STAGING: 4, MARTS: 1).

---

## Step 2: Create AGENTS.md

This is the most impactful customization you'll make. AGENTS.md tells CoCo your team's conventions, and it applies to every conversation automatically.

### 2.1 Create the File

In your Snowsight Workspace, create a new file at the root level named `AGENTS.md`. Paste the following content:

```markdown
# Analytics Platform Conventions

## Environment
- Default database: COCO_SKILLS_DB
- Staging schema: COCO_SKILLS_DB.STAGING
- Marts schema: COCO_SKILLS_DB.MARTS
- Raw schema: COCO_SKILLS_DB.RAW
- Default warehouse: COMPUTE_WH
- Default role: ACCOUNTADMIN

## SQL Style
- NEVER use SELECT * — always list columns explicitly
- Use fully qualified table names: DATABASE.SCHEMA.TABLE
- All table and column names use UPPER_SNAKE_CASE
- Use COALESCE for null handling, never NVL
- Always include ORDER BY in final SELECT when results are for review

## Naming Conventions
- Staging models: stg_<source>_<entity> (e.g., STG_RAW_ORDERS)
- Intermediate models: int_<entity>_<verb> (e.g., INT_ORDERS_PIVOTED)
- Fact models: fct_<entity> (e.g., FCT_REVENUE)
- Dimension models: dim_<entity> (e.g., DIM_CUSTOMERS)

## Required Columns
- Every staging and marts table MUST have a _LOADED_AT TIMESTAMP_NTZ column

## Testing Standards
- Every primary key must have not_null and unique tests
- Every foreign key must have a relationship test

## Cost Awareness
- Use LIMIT 100 when exploring data
- Use SAMPLE instead of full table scans for EDA
```

### 2.2 Verify AGENTS.md Is Loaded

Open CoCo in your workspace (click the CoCo icon at bottom-right) and type:

> *"What are my team's naming conventions?"*

**Expected CoCo behavior:** CoCo should reference the conventions from your AGENTS.md — specifically the `stg_`, `int_`, `fct_`, `dim_` prefixes. It should NOT give generic advice; it should cite *your* conventions.

**What to look for:** If CoCo mentions `stg_<source>_<entity>` or references `COCO_SKILLS_DB`, your AGENTS.md is loaded.

### 2.3 Test: Convention Enforcement

> *"Write a staging model SQL for the PRODUCTS table in COCO_SKILLS_DB.RAW"*

**Expected CoCo behavior:**
1. Names the output `STG_RAW_PRODUCTS` (follows `stg_<source>_<entity>`)
2. Lists columns explicitly (no `SELECT *`)
3. Includes a `_LOADED_AT` column
4. Uses `COCO_SKILLS_DB.RAW.PRODUCTS` as the fully qualified source
5. Uses `UPPER_SNAKE_CASE` for all identifiers

**If CoCo uses SELECT \* or doesn't include _LOADED_AT:** Your AGENTS.md may not be loading. Verify the file is named exactly `AGENTS.md` (case-sensitive) and is at the workspace root.

### 2.4 Test: Cost Awareness

> *"Show me what's in the ORDERS table"*

**Expected CoCo behavior:** The generated SQL should include `LIMIT 100` or `SAMPLE` — not a full table scan. This comes from the "Cost Awareness" section of your AGENTS.md.

### 2.5 Test: SQL Style

> *"Write a query that joins orders with customers to show revenue by region"*

**Expected CoCo behavior:**
1. Uses fully qualified table names (`COCO_SKILLS_DB.STAGING.STG_RAW_ORDERS`)
2. Lists columns explicitly
3. Uses `COALESCE` if handling nulls (not `NVL`)
4. Includes `ORDER BY` in the final SELECT
5. Uses `UPPER_SNAKE_CASE` for aliases

**What this proves:** AGENTS.md is injected before CoCo plans, so every SQL decision reflects your conventions.

---

## Step 3: Explore Built-in Skills

Before building custom skills, let's see the built-in skills in action. This helps you understand what's already covered (so you don't duplicate it) and how skills activate.

### 3.1 Discover Available Skills

In the CoCo message box, type `/` (forward slash). A menu appears showing available skills — both built-in and any personal skills you've created.

**What to look for:** Built-in skills like Cost Intelligence, Data Governance, Data Quality, Lineage, etc. Browse the list to understand what's available out of the box.

### 3.2 Trigger the Cost Intelligence Skill

> *"How many credits has my account consumed in the last 7 days?"*

**Expected CoCo behavior:** CoCo automatically loads the **Cost Intelligence** skill and queries `SNOWFLAKE.ACCOUNT_USAGE` views. It presents credit consumption broken down by service type, possibly with a comparison to the prior period.

**What this demonstrates:** You didn't ask for the "cost skill" — CoCo detected your intent and loaded it automatically.

### 3.3 Trigger the Data Governance Skill

> *"Who has access to COCO_SKILLS_DB?"*

**Expected CoCo behavior:** CoCo loads the **Data Governance** skill, queries grants and roles, and presents who has what access to the database.

### 3.4 Trigger the Lineage Skill

> *"What depends on COCO_SKILLS_DB.STAGING.STG_RAW_ORDERS?"*

**Expected CoCo behavior:** CoCo loads the **Lineage** skill and traces downstream dependencies. It should find `COCO_SKILLS_DB.MARTS.FCT_REVENUE` (which we built from STG_RAW_ORDERS in Step 1.5).

**Key insight:** Built-in skills know how to query Snowflake's internal metadata views (ACCESS_HISTORY, OBJECT_DEPENDENCIES, etc.) with correct syntax and edge case handling. You don't need to build custom skills for these platform capabilities.

---

## Step 4: Create Custom Skill #1 — Data Quality Checklist

Now we build our first custom skill. This skill runs a standardized 6-point data quality check on any table — the kind of check your team runs before promoting data to production.

### 4.1 Create the Skill Directory

In your workspace, create the following directory structure. You can use the workspace UI options: **+ Create Skill** or manually create the folder.

The file path should be: `.snowflake/cortex/skills/data-quality-checklist/SKILL.md`

### 4.2 Write the SKILL.md

Create the `SKILL.md` file with this content:

```markdown
---
name: data-quality-checklist
description: Run the team's standard data quality checklist on a table before production promotion
---

# When to Use

- User asks to "check quality" or "validate" a table
- User asks to "run the DQ checklist"
- User asks "is this table healthy?"
- Before promoting a staging model to production

# Instructions

When the user asks to run the data quality checklist on a table, execute the following checks IN ORDER. Report results as a checklist with PASS/FAIL for each item.

If the user does not specify which column is the primary key, infer it from the table structure (look for columns ending in _ID, or use DESCRIBE TABLE to identify likely candidates).

## Checks to Run

1. **Row Count Check**: Verify the table has > 0 rows.
   ```sql
   SELECT COUNT(*) AS ROW_COUNT FROM <table>;
   ```

2. **Null Primary Key Check**: Verify the primary key column has zero nulls.
   ```sql
   SELECT COUNT(*) AS NULL_PK_COUNT FROM <table> WHERE <pk_column> IS NULL;
   ```

3. **Duplicate Primary Key Check**: Verify the primary key is unique.
   ```sql
   SELECT <pk_column>, COUNT(*) AS CNT
   FROM <table>
   GROUP BY <pk_column>
   HAVING CNT > 1
   LIMIT 5;
   ```

4. **Freshness Check**: If a _LOADED_AT column exists, verify it is within the last 24 hours.
   ```sql
   SELECT MAX(_LOADED_AT) AS LATEST_LOAD,
          DATEDIFF('hour', MAX(_LOADED_AT), CURRENT_TIMESTAMP()) AS HOURS_SINCE_LOAD
   FROM <table>;
   ```
   If no _LOADED_AT column exists, report as WARNING: "_LOADED_AT column missing — cannot check freshness."

5. **Null Column Scan**: Check all columns for null percentages.
   ```sql
   SELECT
       COUNT(*) AS TOTAL_ROWS,
       <for each column: SUM(CASE WHEN col IS NULL THEN 1 ELSE 0 END) AS col_NULLS>
   FROM <table>;
   ```

6. **Sample Scan**: Show 5 rows for visual inspection.
   ```sql
   SELECT * FROM <table> LIMIT 5;
   ```

## Output Format

Present results as a checklist table:

| # | Check | Status | Details |
|---|-------|--------|---------|
| 1 | Row Count | PASS/FAIL | X rows |
| 2 | Null PK | PASS/FAIL | X nulls found |
| 3 | Duplicate PK | PASS/FAIL | X duplicates |
| 4 | Freshness | PASS/FAIL/WARN | Last loaded X hours ago |
| 5 | Null Scan | INFO | Summary of null percentages |
| 6 | Sample | INFO | Displayed below |

After the checklist, provide:
- **Overall Assessment**: HEALTHY / NEEDS ATTENTION / CRITICAL
- If any check fails, recommend specific remediation steps

# Examples

## Example 1
User: "Run the DQ checklist on COCO_SKILLS_DB.STAGING.STG_RAW_ORDERS"
Assistant: Runs all 6 checks against the table, presents the checklist table, gives overall assessment.

## Example 2
User: "Is STG_RAW_CUSTOMERS healthy?"
Assistant: Infers the full table name from AGENTS.md context, runs all checks, presents results.
```

### 4.3 Verify the Skill Appears

Type `/` in the CoCo message box. You should see `data-quality-checklist` in the skill list alongside the built-in skills.

**If it doesn't appear:** Verify the directory structure is exactly `.snowflake/cortex/skills/data-quality-checklist/SKILL.md`. The directory name must match the skill name.

### 4.4 Test the Skill — Happy Path

> *"Run the DQ checklist on COCO_SKILLS_DB.STAGING.STG_RAW_ORDERS"*

**Expected CoCo behavior:**
1. CoCo recognizes the intent and loads the data-quality-checklist skill
2. Runs all 6 checks in order
3. Presents the checklist table with PASS/FAIL status
4. Row Count: PASS (10 rows)
5. Null PK: PASS (ORDER_ID has no nulls)
6. Duplicate PK: PASS (ORDER_ID is unique)
7. Freshness: PASS (_LOADED_AT is recent — we just loaded it)
8. Null Scan: INFO (shows null percentages)
9. Sample: INFO (shows 5 rows)
10. Overall: HEALTHY

### 4.5 Test the Skill — Failure Case

> *"Run the DQ checklist on COCO_SKILLS_DB.STAGING.STG_RAW_LEGACY_METRICS"*

**Expected CoCo behavior:**
1. Runs all 6 checks
2. Freshness Check: **FAIL** — `_LOADED_AT` is `2025-12-01`, which is months old (well beyond 24 hours)
3. Row Count: PASS (1 row — though very low, the check is > 0)
4. Overall: **NEEDS ATTENTION** (freshness failure)
5. Recommends refreshing the data pipeline

**What this proves:** The skill correctly identifies data quality issues and provides actionable recommendations.

### 4.6 Test the Skill — Missing _LOADED_AT

> *"Run the DQ checklist on COCO_SKILLS_DB.STAGING.PRODUCTS_STAGING"*

**Expected CoCo behavior:**
1. Runs checks
2. Freshness Check: **WARNING** — "_LOADED_AT column missing — cannot check freshness"
3. This table also violates the naming convention (no `stg_` prefix), but the DQ skill doesn't check naming — that's the Schema Audit skill's job

### 4.7 Test Natural Language Matching

Try these alternative prompts to verify the skill's `description` field is working for intent matching:

> *"Check the quality of STG_RAW_CUSTOMERS"*

> *"Is the orders staging table healthy?"*

> *"Validate COCO_SKILLS_DB.MARTS.FCT_REVENUE before we go live"*

**Expected:** All three should trigger the data-quality-checklist skill and run the 6-point check.

---

## Step 5: Create Custom Skill #2 — Deployment Preflight

This skill runs a comprehensive pre-production validation that combines naming convention checks, required column verification, data quality, and structural validation.

### 5.1 Create the Skill File

File path: `.snowflake/cortex/skills/deployment-preflight/SKILL.md`

```markdown
---
name: deployment-preflight
description: Pre-deployment validation gate for promoting models to production
---

# When to Use

- User says "deploy", "promote", or "push to prod"
- User asks "is this ready for production?"
- User asks for a "preflight check"
- User asks "can we go live with this?"

# Instructions

When the user requests a deployment preflight, perform ALL the following checks in order. This is a validation gate — all checks must pass for a GO recommendation.

## Step 1: Identify the Target
Ask which table or view is being promoted if not specified. Get the fully qualified name (DATABASE.SCHEMA.TABLE).

## Step 2: Verify Naming Convention
Check that the object name follows our team conventions (from AGENTS.md):
- Staging: STG_<SOURCE>_<ENTITY>
- Intermediate: INT_<ENTITY>_<VERB>
- Fact: FCT_<ENTITY>
- Dimension: DIM_<ENTITY>

If the name does not match any convention, flag as **FAIL**.

## Step 3: Check for _LOADED_AT Column
Run DESCRIBE TABLE on the target and verify a _LOADED_AT column exists with TIMESTAMP_NTZ type.
```sql
DESCRIBE TABLE <table>;
```
If missing, flag as **FAIL**.

## Step 4: Check for SELECT * in Definition
If the target is a view, check the view definition for SELECT *:
```sql
SELECT GET_DDL('VIEW', '<fully_qualified_name>');
```
If SELECT * is found, flag as **FAIL**.
If the target is a base table, mark as **N/A** (tables don't have SQL definitions).

## Step 5: Run Data Quality Checks
Run the core data quality checks:
- Row count > 0
- Primary key has no nulls
- Primary key has no duplicates
- Freshness (_LOADED_AT within 24 hours, if column exists)

If any check fails, flag as **FAIL**.

## Step 6: Row Count Comparison
If the user specifies a source table, compare row counts:
```sql
SELECT
    (SELECT COUNT(*) FROM <target>) AS TARGET_ROWS,
    (SELECT COUNT(*) FROM <source>) AS SOURCE_ROWS;
```
If target has significantly fewer rows (< 90% of source), flag as **WARNING**.
If no source is specified, mark as **SKIPPED**.

## Step 7: Generate Preflight Report

### Deployment Preflight Report: <TABLE_NAME>

| # | Check | Status | Details |
|---|-------|--------|---------|
| 1 | Naming Convention | PASS/FAIL | Matches pattern: <pattern> |
| 2 | _LOADED_AT Column | PASS/FAIL | Column exists / missing |
| 3 | No SELECT * | PASS/FAIL/N/A | Clean / found SELECT * |
| 4 | Data Quality | PASS/FAIL | X rows, PK valid, fresh |
| 5 | Row Count vs Source | PASS/WARN/SKIP | Target: X, Source: Y |

---

**Overall: GO / NO-GO**

If NO-GO, list every failing check with a specific remediation action.
If GO, confirm the table is ready for production promotion.

# Examples

## Example 1
User: "Is COCO_SKILLS_DB.MARTS.FCT_REVENUE ready for prod?"
Assistant: Runs all checks, generates preflight report, gives GO/NO-GO.

## Example 2
User: "Run preflight on STG_RAW_ORDERS comparing against RAW.ORDERS"
Assistant: Runs all checks including row count comparison, generates report.
```

### 5.2 Verify the Skill Appears

Type `/` in the CoCo message box. You should now see both `data-quality-checklist` and `deployment-preflight`.

### 5.3 Test — Table That Should Pass

> *"Is COCO_SKILLS_DB.MARTS.FCT_REVENUE ready for production?"*

**Expected CoCo behavior:**
1. Loads the deployment-preflight skill
2. Naming Convention: **PASS** — `FCT_REVENUE` follows the `fct_<entity>` pattern
3. _LOADED_AT: **PASS** — the column exists
4. No SELECT *: **N/A** — it's a base table
5. Data Quality: **PASS** — rows exist, PK is valid, data is fresh
6. Row Count vs Source: **SKIPPED** — no source specified
7. Overall: **GO**

### 5.4 Test — Table That Should Fail

> *"Run preflight on COCO_SKILLS_DB.STAGING.PRODUCTS_STAGING"*

**Expected CoCo behavior:**
1. Naming Convention: **FAIL** — `PRODUCTS_STAGING` doesn't follow `stg_<source>_<entity>`
2. _LOADED_AT: **FAIL** — no _LOADED_AT column
3. Data Quality: PASS (rows exist, PK valid)
4. Overall: **NO-GO** with remediation steps (rename table, add _LOADED_AT column)

**What this proves:** The deployment-preflight skill catches both naming and structural violations. Notice that CoCo knows the naming convention from AGENTS.md — the skill didn't need to redefine it.

### 5.5 Test — With Source Comparison

> *"Run preflight on COCO_SKILLS_DB.STAGING.STG_RAW_ORDERS comparing against COCO_SKILLS_DB.RAW.ORDERS"*

**Expected CoCo behavior:**
1. All standard checks run
2. Row Count vs Source: **PASS** — both have 10 rows (100% match)
3. Overall: **GO**

---

## Step 6: Create Custom Skill #3 — Schema Audit

This skill audits an entire schema for governance compliance — naming conventions, stale tables, missing required columns, and overall health.

### 6.1 Create the Skill File

File path: `.snowflake/cortex/skills/schema-audit/SKILL.md`

```markdown
---
name: schema-audit
description: Audit a schema for governance compliance including naming conventions, stale tables, and required columns
---

# When to Use

- User asks to "audit a schema"
- User asks "what's the state of" a schema
- User asks for a "schema health check"
- User asks "are there any governance issues in" a schema

# Instructions

When the user requests a schema audit, perform the following analysis on the specified schema.

## Step 1: Inventory
List all tables and views with row counts and sizes:
```sql
SELECT
    TABLE_NAME,
    TABLE_TYPE,
    ROW_COUNT,
    BYTES,
    ROUND(BYTES / 1024 / 1024, 2) AS SIZE_MB,
    CREATED,
    LAST_ALTERED
FROM <database>.INFORMATION_SCHEMA.TABLES
WHERE TABLE_SCHEMA = '<schema>'
ORDER BY BYTES DESC NULLS LAST;
```

## Step 2: Naming Convention Check
For each table, verify it follows our team conventions:
- Staging schema: must start with STG_
- Marts schema: must start with FCT_ or DIM_
- Other schemas: no enforced prefix

Flag any tables that don't conform.

## Step 3: Stale Table Detection
Identify tables with _LOADED_AT older than 7 days, or LAST_ALTERED older than 90 days:
```sql
-- Check _LOADED_AT freshness for tables that have it
SELECT t.TABLE_NAME, MAX(c._LOADED_AT) AS LATEST_LOAD
FROM <table> -- for each table with _LOADED_AT
```
Also check LAST_ALTERED from INFORMATION_SCHEMA:
```sql
SELECT TABLE_NAME, LAST_ALTERED,
       DATEDIFF('day', LAST_ALTERED, CURRENT_TIMESTAMP()) AS DAYS_SINCE_ALTERED
FROM <database>.INFORMATION_SCHEMA.TABLES
WHERE TABLE_SCHEMA = '<schema>'
  AND DATEDIFF('day', LAST_ALTERED, CURRENT_TIMESTAMP()) > 90
ORDER BY DAYS_SINCE_ALTERED DESC;
```

## Step 4: Missing _LOADED_AT Check
For each table, check if _LOADED_AT column exists:
```sql
SELECT t.TABLE_NAME
FROM <database>.INFORMATION_SCHEMA.TABLES t
WHERE t.TABLE_SCHEMA = '<schema>'
  AND t.TABLE_TYPE = 'BASE TABLE'
  AND NOT EXISTS (
    SELECT 1 FROM <database>.INFORMATION_SCHEMA.COLUMNS c
    WHERE c.TABLE_SCHEMA = t.TABLE_SCHEMA
      AND c.TABLE_NAME = t.TABLE_NAME
      AND c.COLUMN_NAME = '_LOADED_AT'
  );
```

## Step 5: Summary Report

Present results in this format:

### Schema Audit Report: <DATABASE>.<SCHEMA>

**Audit Date:** <current date>

| Metric | Value |
|--------|-------|
| Total Tables | X |
| Total Views | X |
| Total Size | X MB |
| Total Rows | X |
| Naming Violations | X |
| Stale Tables (7+ days _LOADED_AT) | X |
| Missing _LOADED_AT | X |

#### Naming Convention Violations
| Table | Issue | Recommended Name |
|-------|-------|-----------------|
| ... | Missing stg_ prefix | STG_RAW_<entity> |

#### Stale Tables
| Table | Last Loaded | Days Stale |
|-------|------------|------------|
| ... | ... | ... |

#### Missing _LOADED_AT
| Table | Action Needed |
|-------|--------------|
| ... | Add _LOADED_AT TIMESTAMP_NTZ column |

#### Recommendations
- Numbered list of prioritized actions

# Examples

## Example 1
User: "Audit the COCO_SKILLS_DB.STAGING schema"
Assistant: Runs all checks, generates the full schema audit report with findings and recommendations.

## Example 2
User: "What's the health of our staging schema?"
Assistant: Runs the schema audit and presents findings.
```

### 6.2 Verify All Three Skills Appear

Type `/` in the CoCo message box. You should see:
- `data-quality-checklist`
- `deployment-preflight`
- `schema-audit`

### 6.3 Test — Audit Staging Schema

> *"Audit the COCO_SKILLS_DB.STAGING schema"*

**Expected CoCo behavior:**
1. Loads the schema-audit skill
2. Inventories all 4 tables in STAGING
3. **Naming Violation Found:** `PRODUCTS_STAGING` doesn't follow `stg_<source>_<entity>` convention
4. **Stale Table Found:** `STG_RAW_LEGACY_METRICS` has _LOADED_AT from December 2025 — over 7 days stale
5. **Missing _LOADED_AT Found:** `PRODUCTS_STAGING` has no _LOADED_AT column
6. Generates a structured report with all findings
7. Provides prioritized recommendations:
   - Rename `PRODUCTS_STAGING` to `STG_RAW_PRODUCTS`
   - Add `_LOADED_AT` column to `PRODUCTS_STAGING`
   - Refresh or archive `STG_RAW_LEGACY_METRICS`

**What this proves:** The schema-audit skill found 3 issues across 4 tables — one naming violation, one stale table, and one missing required column. All findings reference conventions from AGENTS.md.

### 6.4 Test — Audit a Clean Schema

> *"Audit the COCO_SKILLS_DB.MARTS schema"*

**Expected CoCo behavior:**
1. Inventories 1 table: FCT_REVENUE
2. Naming Convention: **PASS** — `FCT_REVENUE` follows `fct_<entity>`
3. _LOADED_AT: **Present**
4. Freshness: **Current** (just loaded)
5. Overall: Clean schema, no issues found

---

## Step 7: Combined Workflow — Skills Working Together

This is where everything comes together. You'll run a realistic workflow that exercises AGENTS.md + multiple skills in sequence.

### Scenario: A new staging table needs to be created, validated, and audited before it can be promoted.

### 7.1 Ask CoCo to Build a New Staging Model

> *"Write the SQL to create a staging table for COCO_SKILLS_DB.RAW.PRODUCTS — follow all our conventions"*

**Expected behavior:**
- CoCo reads AGENTS.md conventions
- Names it `STG_RAW_PRODUCTS`
- Lists columns explicitly (no SELECT *)
- Includes `_LOADED_AT TIMESTAMP_NTZ`
- Uses fully qualified names

**Execute the SQL that CoCo generates** to create the table.

### 7.2 Run the DQ Checklist on the New Table

> *"Run the DQ checklist on COCO_SKILLS_DB.STAGING.STG_RAW_PRODUCTS"*

**Expected behavior:**
- Data quality checklist skill activates
- All 6 checks run
- Should PASS if the table was created and populated correctly

### 7.3 Run the Deployment Preflight

> *"Is STG_RAW_PRODUCTS ready for production?"*

**Expected behavior:**
- Deployment preflight skill activates
- Naming: PASS
- _LOADED_AT: PASS
- Data Quality: PASS
- Overall: **GO**

### 7.4 Re-Audit the Staging Schema

> *"Audit the STAGING schema again"*

**Expected behavior:**
- Schema audit runs on all tables (now 5, including the new STG_RAW_PRODUCTS)
- `PRODUCTS_STAGING` is still flagged for naming violation and missing _LOADED_AT
- `STG_RAW_LEGACY_METRICS` is still flagged as stale
- `STG_RAW_PRODUCTS` (the new table) passes all checks
- The number of naming violations and missing _LOADED_AT tables should be unchanged (the new table is clean)

**What this proves:** AGENTS.md + three custom skills work together seamlessly. The conventions are consistent across all skills because they all inherit from the same AGENTS.md. The workflow — build, validate, preflight, audit — is repeatable for any table on your team.

---

## Step 8: Iterate and Refine

Custom skills improve with usage. Here are quick iterations you can try:

### 8.1 Refine Skill Descriptions

If a skill isn't activating when you expect, update the `description` field in the SKILL.md frontmatter. The description is what CoCo uses for intent matching.

**Before (too vague):**
```yaml
description: Data quality stuff
```

**After (specific trigger phrases):**
```yaml
description: Run the team's standard data quality checklist on a table before production promotion
```

### 8.2 Add New Checks to Existing Skills

Try adding a 7th check to the data-quality-checklist — for example, a cardinality check:

Add to the Instructions section:
```
7. **Cardinality Check**: For VARCHAR columns, check distinct value count vs total rows to detect low-cardinality columns that might be enum candidates.
```

Then test:

> *"Run the DQ checklist on STG_RAW_ORDERS"*

**What to look for:** Does CoCo now include the cardinality check? Iterate on the instruction wording until it behaves as expected.

### 8.3 Test Edge Cases

Try prompts that are ambiguous or use different phrasing:

> *"quick quality check on the orders staging table"*

> *"how's our staging schema looking?"*

> *"can we ship FCT_REVENUE?"*

Each should trigger the correct skill based on intent matching.

---

## Step 9: Verification Checklist

Run through this checklist to confirm everything is working:

| # | Check | How to Verify | Expected |
|---|-------|---------------|----------|
| 1 | AGENTS.md exists at workspace root | Check workspace file explorer | `AGENTS.md` file at root |
| 2 | AGENTS.md conventions are loaded | Ask "What are my naming conventions?" | CoCo cites stg_, fct_, dim_ |
| 3 | SQL follows AGENTS.md style | Ask for any query | No SELECT *, fully qualified names, UPPER_SNAKE_CASE |
| 4 | data-quality-checklist skill appears | Type `/` in message box | Skill listed |
| 5 | DQ checklist runs correctly | "Run DQ checklist on STG_RAW_ORDERS" | 6 checks, all PASS |
| 6 | DQ checklist catches stale data | "Run DQ checklist on STG_RAW_LEGACY_METRICS" | Freshness FAIL |
| 7 | deployment-preflight skill appears | Type `/` in message box | Skill listed |
| 8 | Preflight passes clean table | "Is FCT_REVENUE ready for prod?" | GO |
| 9 | Preflight catches violations | "Run preflight on PRODUCTS_STAGING" | NO-GO (naming + _LOADED_AT) |
| 10 | schema-audit skill appears | Type `/` in message box | Skill listed |
| 11 | Schema audit finds issues | "Audit STAGING schema" | Naming violation, stale table, missing column |
| 12 | Skills compose with AGENTS.md | Run preflight — naming check uses AGENTS.md conventions | Conventions are consistent |

---

## Step 10: Cleanup

When you're done with the lab, clean up the Snowflake resources.

**Make sure you are ACCOUNTADMIN** before running cleanup.

### 10.1 Drop the Database

```sql
USE ROLE ACCOUNTADMIN;
DROP DATABASE IF EXISTS COCO_SKILLS_DB;
```

### 10.2 Clean Up Workspace Files (Optional)

If you want to keep your workspace clean, you can remove:
- `AGENTS.md` (or keep it — it's useful for real work)
- `.snowflake/cortex/skills/` directory (or keep your skills for real use)

**Recommendation:** Keep the AGENTS.md and skills files. They're useful beyond this lab — adapt them to your real conventions and workflows.

### 10.3 Verify Cleanup

```sql
SHOW DATABASES LIKE 'COCO_SKILLS%';
```

**Expected:** No results.

---

## Troubleshooting

| Problem | Cause | Fix |
|---|---|---|
| AGENTS.md conventions not applied | File not at workspace root, or wrong filename | Verify file is named exactly `AGENTS.md` (case-sensitive) at the workspace root — not in a subdirectory |
| Custom skill not appearing in `/` menu | Wrong directory path or SKILL.md filename | Verify path is exactly `.snowflake/cortex/skills/<skill-name>/SKILL.md` |
| Skill doesn't activate on prompt | `description` field doesn't match intent | Update the description with more specific trigger phrases |
| CoCo runs the wrong skill | Multiple skills with overlapping descriptions | Make descriptions more distinct — each skill should own specific trigger phrases |
| CoCo ignores a skill instruction | Instruction is too vague or conflicts with AGENTS.md | Make instructions explicit with SQL templates; ensure no conflict with AGENTS.md |
| DQ checklist shows wrong PK column | CoCo inferred the wrong primary key | Specify the PK in your prompt: "Run DQ checklist on X using ORDER_ID as primary key" |
| Freshness check says PASS on stale data | Table has recent _LOADED_AT from re-creation | Check MAX(_LOADED_AT) manually — the CREATE TABLE may have set a recent default |
| "Insufficient privileges" errors | Not using ACCOUNTADMIN for setup steps | Run `USE ROLE ACCOUNTADMIN;` before setup SQL |
| Skills work but don't reference AGENTS.md conventions | AGENTS.md loaded after skills; or CoCo context limits | Start a new conversation — AGENTS.md loads at conversation start |

---

## Quick Reference Card

**AGENTS.md location:**
```
<workspace root>/AGENTS.md
```

**Custom skills location:**
```
<workspace root>/.snowflake/cortex/skills/<skill-name>/SKILL.md
```

**SKILL.md template:**
```markdown
---
name: my-skill-name
description: When this skill should activate — use specific trigger phrases
---

# When to Use
- Trigger condition 1
- Trigger condition 2

# Instructions
Step-by-step procedure for CoCo to follow.

## Step 1: ...
## Step 2: ...

## Output Format
How to present results.

# Examples
## Example 1
User: "example prompt"
Assistant: Expected behavior.
```

**Invoke skills:**
- Type `/` in CoCo message box → select skill
- Or use natural language that matches the skill's description

**Verify skills loaded:**
- Type `/` → check the skill list
- Ask CoCo: "What custom skills are available?"

---

## What's Next

Now that you've completed this lab, you can:

1. **Adapt AGENTS.md to your real team:** Replace the sample conventions with your actual naming patterns, SQL style, and environment settings
2. **Build skills for your workflows:** Identify your team's top 3 repetitive workflows and encode them as skills
3. **Share with your team:** Skills in the workspace are available to everyone who opens that workspace
4. **Read the companion article:** See `Medium_Article_CoCo_Agent_Skills.md` for the conceptual deep-dive and "art of the possible" scenarios
5. **Explore CLI extensibility:** If you use Cortex Code CLI, investigate subagents, hooks, and MCP servers for even more customization

---

