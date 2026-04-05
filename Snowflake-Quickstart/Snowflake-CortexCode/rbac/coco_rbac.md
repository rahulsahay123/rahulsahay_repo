# Quickstart: CoCo + RBAC Hands-On Lab

**Duration:** 60–90 minutes
**Skill Level:** Beginner-friendly (no prior Snowflake experience required)
**What you'll build:** A complete RBAC-governed environment with 3 users, 3 roles, sample data, masking policies, and CoCo cost controls — then test CoCo behavior under each persona.

---

## What You Will Learn

- How to set up roles, users, and data for CoCo access
- How RBAC controls what CoCo can see and do for each user
- How masking policies affect CoCo responses
- How governance database roles control audit visibility
- How daily credit limits block CoCo usage
- How to clean up everything at the end

---

## Before You Start: Key Concepts for Beginners

If you're new to Snowflake, here are the key terms used throughout this lab:

| Term | What It Means | Real-World Analogy |
|---|---|---|
| **Snowflake Account** | Your organization's Snowflake environment — contains all data, users, and settings | Like a company's office building |
| **Snowsight** | Snowflake's web-based user interface — where you write SQL, view data, and use CoCo | Like a web browser for your data |
| **Cortex Code (CoCo)** | Snowflake's AI coding assistant — you type natural language, it writes and runs SQL for you | Like ChatGPT, but connected to your actual data |
| **RBAC** | Role-Based Access Control — a security model where permissions are assigned to *roles*, and roles are assigned to *users* | Like key cards in a building — different cards open different doors |
| **Role** | A named set of permissions (e.g., "can read sales data" or "can create tables") | Like a job title that comes with specific access |
| **ACCOUNTADMIN** | The most powerful built-in role — can do anything in the account | Like the building owner who has master keys |
| **Database** | A container for organizing related data (contains schemas) | Like a filing cabinet |
| **Schema** | A container within a database for organizing tables | Like a drawer in the filing cabinet |
| **Table** | Where actual data is stored in rows and columns | Like a spreadsheet |
| **Warehouse** | A compute resource that runs your queries — larger = faster but more expensive | Like an engine — bigger engine = more power |
| **Masking Policy** | A rule that automatically hides sensitive data (like emails) from unauthorized roles | Like a privacy filter on a screen |
| **Credits** | Snowflake's billing unit — warehouses and CoCo consume credits, which cost real money | Like electricity units on your meter |

---

## Prerequisites — What You Need Before Starting

### 1. A Snowflake Account

You need access to a Snowflake account. If you don't have one:
- **Free trial:** Go to [signup.snowflake.com](https://signup.snowflake.com) and create a 30-day free trial account (no credit card required)
- **Existing account:** Ask your Snowflake admin for access

### 2. ACCOUNTADMIN Role Access

This lab creates roles, users, databases, and warehouses — which requires the **ACCOUNTADMIN** role. If you're using a trial account, you already have this. If you're on a company account, ask your admin to grant you ACCOUNTADMIN for this lab.

To check if you have ACCOUNTADMIN:
1. Log into Snowsight (your Snowflake URL, e.g., `https://app.snowflake.com`)
2. Look at the **bottom-left corner** — you'll see your current role
3. Click on it and check if **ACCOUNTADMIN** appears in the list
4. If it does, select it

### 3. Cortex Code Must Be Enabled

CoCo is available on most commercial Snowflake accounts. It is NOT available on:
- Government accounts
- Virtual Private Snowflake (VPS) accounts

To check: look for the **Cortex Code icon** (sparkle/star icon) in the left sidebar of Snowsight or in a Workspace.

---

## How to Use Snowsight — UI Navigation Guide

If this is your first time in Snowsight, here's how to do the key operations in this lab:

### How to Open a SQL Worksheet

1. Log into Snowsight at your Snowflake URL
2. In the left sidebar, click **"Projects"** → **"Worksheets"**
3. Click the **blue "+ Worksheet"** button (top-right)
4. A blank SQL editor opens — this is where you paste and run SQL

### How to Run SQL

1. Paste a SQL block into the worksheet
2. To run **all statements**: Click the blue **"Run All"** button (top-right), or press **Ctrl+Shift+Enter** (Windows) / **Cmd+Shift+Enter** (Mac)
3. To run **a single statement**: Place your cursor on the statement and click **"Run"** or press **Ctrl+Enter** (Windows) / **Cmd+Enter** (Mac)
4. Results appear in the **Results panel** at the bottom

**Important:** Run each SQL block in this lab **one block at a time** in order. Don't skip ahead.

### How to Switch Roles in Snowsight

Switching roles is how you simulate being a different user (Alice, Bob, or Charlie) without logging out.

1. Look at the **bottom-left corner** of Snowsight — you'll see your username and current role
2. Click on your **role name**
3. A dropdown appears with all roles available to you
4. Select the role you want to switch to (e.g., `DE_ROLE`, `ANALYST_ROLE`, `INTERN_ROLE`)
5. Your session now operates as that role — all SQL and CoCo actions use this role's permissions

**Alternative (SQL method):** You can also switch roles by running `USE ROLE <role_name>;` in a worksheet.

### How to Open Cortex Code (CoCo)

**In a SQL Worksheet:**
1. Look for the **sparkle/star icon** in the left sidebar or top toolbar
2. Click it to open the CoCo chat panel on the right side
3. Type your prompt in the text box at the bottom and press Enter

**In a Workspace:**
1. Open any file in a Workspace
2. The CoCo chat panel appears on the right side (or click the sparkle icon to open it)
3. Type your prompt and press Enter

**Important for this lab:** When switching roles to test CoCo, you may need to **open a new CoCo conversation** after switching roles. The role change takes effect in the new conversation.

### How to Read Error Messages

When a SQL statement fails, Snowflake shows an error in red at the bottom. Common errors you'll see in this lab:

| Error Message | What It Means | Why It's Expected |
|---|---|---|
| `Insufficient privileges to operate on database 'X'` | Your current role doesn't have USAGE on that database | You're testing access denied — this is correct! |
| `Insufficient privileges to operate on schema 'X'` | Your role can access the database but not this specific schema | Same — expected failure |
| `Object 'X' does not exist` | The object hasn't been created yet, or your role can't see it | Check you ran earlier steps, or your role lacks visibility |

---

## Lab Overview

```
┌─────────────────────────────────────────────────────────────┐
│                    LAB ARCHITECTURE                         │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  Users:     ALICE_DE  ──→  DE_ROLE  ──→  Full access        │
│             BOB_ANALYST ─→ ANALYST_ROLE ─→ Read REPORTING   │
│             CHARLIE_INTERN → INTERN_ROLE → Read SANDBOX     │
│                                                             │
│  Databases: COCO_RAW_DB                                     │
│             ├─ CRM schema (CUSTOMERS table)                 │
│             └─ EVENTS schema (CLICKSTREAM table)            │
│                                                             │
│             COCO_ANALYTICS_DB                               │
│             ├─ REPORTING schema (ORDERS table)              │
│             └─ SANDBOX schema (SANDBOX_ORDERS table)        │
│                                                             │
│  Warehouses: COCO_LARGE_WH (M)  ──→ DE_ROLE                 │
│              COCO_SMALL_WH (XS) ──→ ANALYST_ROLE            │
│              COCO_XS_WH (XS)    ──→ INTERN_ROLE             │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

---

## Step 1: Create the Infrastructure (Run as ACCOUNTADMIN)

Open a **Snowsight SQL Worksheet** (see "How to Open a SQL Worksheet" above) and run each block below.

**Make sure you are using the ACCOUNTADMIN role** before running any SQL. Check the bottom-left corner of Snowsight, or run `SELECT CURRENT_ROLE();` — it should return `ACCOUNTADMIN`.

### 1.1 Create Warehouses

**What this does:** Creates 3 warehouses of different sizes — one for each persona. Warehouses are the compute engines that run SQL queries. Bigger warehouses cost more credits per hour but run queries faster.

```sql
USE ROLE ACCOUNTADMIN;

CREATE OR REPLACE WAREHOUSE COCO_LARGE_WH
    WAREHOUSE_SIZE = 'MEDIUM'
    AUTO_SUSPEND = 60
    AUTO_RESUME = TRUE;

CREATE OR REPLACE WAREHOUSE COCO_SMALL_WH
    WAREHOUSE_SIZE = 'XSMALL'
    AUTO_SUSPEND = 60
    AUTO_RESUME = TRUE;

CREATE OR REPLACE WAREHOUSE COCO_XS_WH
    WAREHOUSE_SIZE = 'XSMALL'
    AUTO_SUSPEND = 60
    AUTO_RESUME = TRUE;
```

### 1.2 Create Databases and Schemas

**What this does:** Creates the data containers. Think of COCO_RAW_DB as the "source data" vault (contains sensitive customer data) and COCO_ANALYTICS_DB as the "analysis" area (contains processed data for reporting).

```sql
CREATE OR REPLACE DATABASE COCO_RAW_DB;
CREATE SCHEMA COCO_RAW_DB.CRM;
CREATE SCHEMA COCO_RAW_DB.EVENTS;

CREATE OR REPLACE DATABASE COCO_ANALYTICS_DB;
CREATE SCHEMA COCO_ANALYTICS_DB.REPORTING;
CREATE SCHEMA COCO_ANALYTICS_DB.SANDBOX;
```

### 1.3 Create Sample Data

**What this does:** Populates the tables with realistic sample data — 10 customers with PII (emails, phone numbers), 10,000 clickstream events, and 500 orders. This is the data you'll query through CoCo.

**Copy and paste this entire block into your worksheet and run it:**

```sql
-- Customers with PII (email, phone)
CREATE OR REPLACE TABLE COCO_RAW_DB.CRM.CUSTOMERS (
    CUSTOMER_ID INT,
    CUSTOMER_NAME STRING,
    EMAIL STRING,
    PHONE STRING,
    CITY STRING,
    SIGNUP_DATE DATE
);

INSERT INTO COCO_RAW_DB.CRM.CUSTOMERS VALUES
    (1, 'Alice Smith', 'alice.smith@acme.com', '555-0101', 'New York', '2024-01-15'),
    (2, 'Bob Jones', 'bob.jones@acme.com', '555-0102', 'Chicago', '2024-02-20'),
    (3, 'Charlie Brown', 'charlie.b@acme.com', '555-0103', 'Denver', '2024-03-10'),
    (4, 'Diana Prince', 'diana.p@acme.com', '555-0104', 'Seattle', '2024-04-05'),
    (5, 'Eve Wilson', 'eve.w@acme.com', '555-0105', 'Austin', '2024-05-12'),
    (6, 'Frank Castle', 'frank.c@acme.com', '555-0106', 'Boston', '2024-06-18'),
    (7, 'Grace Lee', 'grace.lee@acme.com', '555-0107', 'Miami', '2024-07-22'),
    (8, 'Hank Pym', 'hank.p@acme.com', '555-0108', 'Portland', '2024-08-30'),
    (9, 'Iris West', 'iris.w@acme.com', '555-0109', 'Atlanta', '2024-09-14'),
    (10, 'Jack Ryan', 'jack.r@acme.com', '555-0110', 'Dallas', '2024-10-25');

-- Clickstream events (large-ish for warehouse demo)
CREATE OR REPLACE TABLE COCO_RAW_DB.EVENTS.CLICKSTREAM (
    EVENT_ID INT,
    CUSTOMER_ID INT,
    EVENT_TYPE STRING,
    PAGE_URL STRING,
    EVENT_TIMESTAMP TIMESTAMP
);

INSERT INTO COCO_RAW_DB.EVENTS.CLICKSTREAM
SELECT
    SEQ4() AS EVENT_ID,
    UNIFORM(1, 10, RANDOM()) AS CUSTOMER_ID,
    CASE UNIFORM(1, 4, RANDOM())
        WHEN 1 THEN 'page_view'
        WHEN 2 THEN 'click'
        WHEN 3 THEN 'add_to_cart'
        ELSE 'purchase'
    END AS EVENT_TYPE,
    '/products/' || UNIFORM(100, 999, RANDOM()) AS PAGE_URL,
    DATEADD('minute', -SEQ4(), CURRENT_TIMESTAMP()) AS EVENT_TIMESTAMP
FROM TABLE(GENERATOR(ROWCOUNT => 10000));

-- Orders in REPORTING schema
CREATE OR REPLACE TABLE COCO_ANALYTICS_DB.REPORTING.ORDERS (
    ORDER_ID INT,
    CUSTOMER_ID INT,
    ORDER_DATE DATE,
    TOTAL_AMOUNT DECIMAL(10,2),
    STATUS STRING
);

INSERT INTO COCO_ANALYTICS_DB.REPORTING.ORDERS
SELECT
    SEQ4() AS ORDER_ID,
    UNIFORM(1, 10, RANDOM()) AS CUSTOMER_ID,
    DATEADD('day', -UNIFORM(1, 365, RANDOM()), CURRENT_DATE()) AS ORDER_DATE,
    ROUND(UNIFORM(10, 500, RANDOM())::DECIMAL(10,2), 2) AS TOTAL_AMOUNT,
    CASE UNIFORM(1, 4, RANDOM())
        WHEN 1 THEN 'PENDING'
        WHEN 2 THEN 'SHIPPED'
        WHEN 3 THEN 'DELIVERED'
        ELSE 'CANCELLED'
    END AS STATUS
FROM TABLE(GENERATOR(ROWCOUNT => 500));

-- Copy orders to sandbox
CREATE OR REPLACE TABLE COCO_ANALYTICS_DB.SANDBOX.SANDBOX_ORDERS AS
SELECT * FROM COCO_ANALYTICS_DB.REPORTING.ORDERS;
```

### 1.4 Verify Data

**Run this to confirm all tables were created correctly:**

```sql
SELECT 'CUSTOMERS' AS TABLE_NAME, COUNT(*) AS ROW_COUNT FROM COCO_RAW_DB.CRM.CUSTOMERS
UNION ALL
SELECT 'CLICKSTREAM', COUNT(*) FROM COCO_RAW_DB.EVENTS.CLICKSTREAM
UNION ALL
SELECT 'ORDERS', COUNT(*) FROM COCO_ANALYTICS_DB.REPORTING.ORDERS
UNION ALL
SELECT 'SANDBOX_ORDERS', COUNT(*) FROM COCO_ANALYTICS_DB.SANDBOX.SANDBOX_ORDERS;
```

**Expected output:**

| TABLE_NAME | ROW_COUNT |
|---|---|
| CUSTOMERS | 10 |
| CLICKSTREAM | 10000 |
| ORDERS | 500 |
| SANDBOX_ORDERS | 500 |

---

## Step 2: Create Roles and Users

**What this does:** Creates the 3 personas for our lab. In a real organization, an admin would create these roles once, and each employee would be assigned the appropriate role based on their job function.

### 2.1 Create Custom Roles

**What this does:** Creates 3 custom roles and grants them to ACCOUNTADMIN so you can switch between them.

```sql
USE ROLE ACCOUNTADMIN;

-- Create the three roles
CREATE OR REPLACE ROLE DE_ROLE COMMENT = 'Data Engineer - full access';
CREATE OR REPLACE ROLE ANALYST_ROLE COMMENT = 'Data Analyst - read REPORTING only';
CREATE OR REPLACE ROLE INTERN_ROLE COMMENT = 'Intern - read SANDBOX only';

-- Grant these roles to ACCOUNTADMIN so YOU can switch to them
-- (Without this, you wouldn't see them in the role selector)
GRANT ROLE DE_ROLE TO ROLE ACCOUNTADMIN;
GRANT ROLE ANALYST_ROLE TO ROLE ACCOUNTADMIN;
GRANT ROLE INTERN_ROLE TO ROLE ACCOUNTADMIN;
```

**Verify:** After running this, click the role selector (bottom-left of Snowsight). You should now see DE_ROLE, ANALYST_ROLE, and INTERN_ROLE in the list.

### 2.2 Create Test Users

**What this does:** Creates 3 test user accounts. In this lab, you'll primarily test by **switching roles** on your own account (faster and easier). These users exist so you can optionally log in as them in separate browser windows to see the full experience.

**Note:** The passwords below are for lab purposes only. In production, always use strong, unique passwords and SSO.

```sql
CREATE OR REPLACE USER ALICE_DE
    PASSWORD = 'AliceDE@2026!'
    DEFAULT_ROLE = DE_ROLE
    DEFAULT_WAREHOUSE = COCO_LARGE_WH
    MUST_CHANGE_PASSWORD = FALSE;

CREATE OR REPLACE USER BOB_ANALYST
    PASSWORD = 'BobAnalyst@2026!'
    DEFAULT_ROLE = ANALYST_ROLE
    DEFAULT_WAREHOUSE = COCO_SMALL_WH
    MUST_CHANGE_PASSWORD = FALSE;

CREATE OR REPLACE USER CHARLIE_INTERN
    PASSWORD = 'CharlieIntern@2026!'
    DEFAULT_ROLE = INTERN_ROLE
    DEFAULT_WAREHOUSE = COCO_XS_WH
    MUST_CHANGE_PASSWORD = FALSE;

GRANT ROLE DE_ROLE TO USER ALICE_DE;
GRANT ROLE ANALYST_ROLE TO USER BOB_ANALYST;
GRANT ROLE INTERN_ROLE TO USER CHARLIE_INTERN;
```

---

## Step 3: Layer 1 — Grant CoCo Access (The Gate)

**Why this matters:** Even if a role has full access to every table in Snowflake, it **still cannot use CoCo** without these specific database roles. Think of it as a separate key that opens the CoCo door — you need it in addition to your regular access.

### 3.1 Grant CoCo Database Roles

**What this does:** Grants the two required database roles that enable CoCo for each custom role. Without these, users won't even see the CoCo icon in Snowsight.

- `SNOWFLAKE.COPILOT_USER` — Required base access to Cortex Code
- `SNOWFLAKE.CORTEX_USER` — Required for AI agent capabilities

```sql
USE ROLE ACCOUNTADMIN;

-- Alice: full CoCo access
GRANT DATABASE ROLE SNOWFLAKE.COPILOT_USER TO ROLE DE_ROLE;
GRANT DATABASE ROLE SNOWFLAKE.CORTEX_USER TO ROLE DE_ROLE;

-- Bob: full CoCo access
GRANT DATABASE ROLE SNOWFLAKE.COPILOT_USER TO ROLE ANALYST_ROLE;
GRANT DATABASE ROLE SNOWFLAKE.CORTEX_USER TO ROLE ANALYST_ROLE;

-- Charlie: full CoCo access
GRANT DATABASE ROLE SNOWFLAKE.COPILOT_USER TO ROLE INTERN_ROLE;
GRANT DATABASE ROLE SNOWFLAKE.CORTEX_USER TO ROLE INTERN_ROLE;
```

### 3.2 Verify CoCo Access

```sql
-- Check which roles have CoCo access
SHOW GRANTS OF DATABASE ROLE SNOWFLAKE.COPILOT_USER;
SHOW GRANTS OF DATABASE ROLE SNOWFLAKE.CORTEX_USER;
```

**What to observe:** All three roles should appear. Without these grants, CoCo won't appear in Snowsight for those users.

---

## Step 4: Layer 2 — Set Up RBAC Privileges

**Why this matters:** This is the core of RBAC. Even though all three roles can open CoCo (Layer 1), what CoCo can actually **do** for each user depends entirely on what privileges their role has.

Think of it this way:
- **Layer 1** = "Can you enter the CoCo room?" (yes/no)
- **Layer 2** = "Once inside, what rooms can you open?" (varies by role)

### 4.1 Alice (DE_ROLE) — Full Access

**What this grants:** Alice can read ALL tables in both databases, create new tables, and uses the largest warehouse.

```sql
-- Warehouse
GRANT USAGE ON WAREHOUSE COCO_LARGE_WH TO ROLE DE_ROLE;

-- RAW_DB: full access
GRANT USAGE ON DATABASE COCO_RAW_DB TO ROLE DE_ROLE;
GRANT USAGE ON ALL SCHEMAS IN DATABASE COCO_RAW_DB TO ROLE DE_ROLE;
GRANT SELECT ON ALL TABLES IN DATABASE COCO_RAW_DB TO ROLE DE_ROLE;

-- ANALYTICS_DB: full access including CREATE
GRANT USAGE ON DATABASE COCO_ANALYTICS_DB TO ROLE DE_ROLE;
GRANT USAGE ON ALL SCHEMAS IN DATABASE COCO_ANALYTICS_DB TO ROLE DE_ROLE;
GRANT SELECT ON ALL TABLES IN DATABASE COCO_ANALYTICS_DB TO ROLE DE_ROLE;
GRANT CREATE TABLE ON ALL SCHEMAS IN DATABASE COCO_ANALYTICS_DB TO ROLE DE_ROLE;
```

### 4.2 Bob (ANALYST_ROLE) — Read REPORTING Only

**What this grants:** Bob can ONLY read tables in COCO_ANALYTICS_DB.REPORTING. He cannot access COCO_RAW_DB at all, cannot see the SANDBOX schema, and cannot create tables.

```sql
-- Warehouse
GRANT USAGE ON WAREHOUSE COCO_SMALL_WH TO ROLE ANALYST_ROLE;

-- ANALYTICS_DB.REPORTING: read-only
GRANT USAGE ON DATABASE COCO_ANALYTICS_DB TO ROLE ANALYST_ROLE;
GRANT USAGE ON SCHEMA COCO_ANALYTICS_DB.REPORTING TO ROLE ANALYST_ROLE;
GRANT SELECT ON ALL TABLES IN SCHEMA COCO_ANALYTICS_DB.REPORTING TO ROLE ANALYST_ROLE;
```

### 4.3 Charlie (INTERN_ROLE) — Read SANDBOX Only

**What this grants:** Charlie can ONLY read tables in COCO_ANALYTICS_DB.SANDBOX. He has the most restricted access — smallest warehouse, single schema, read-only.

```sql
-- Warehouse
GRANT USAGE ON WAREHOUSE COCO_XS_WH TO ROLE INTERN_ROLE;

-- ANALYTICS_DB.SANDBOX: read-only
GRANT USAGE ON DATABASE COCO_ANALYTICS_DB TO ROLE INTERN_ROLE;
GRANT USAGE ON SCHEMA COCO_ANALYTICS_DB.SANDBOX TO ROLE INTERN_ROLE;
GRANT SELECT ON ALL TABLES IN SCHEMA COCO_ANALYTICS_DB.SANDBOX TO ROLE INTERN_ROLE;
```

### 4.4 Verify Grants

```sql
SHOW GRANTS TO ROLE DE_ROLE;
SHOW GRANTS TO ROLE ANALYST_ROLE;
SHOW GRANTS TO ROLE INTERN_ROLE;
```

---

## Step 5: Hands-On — Test CoCo Under Each Role

Now the fun begins! You'll switch roles and test the same prompts to see how RBAC controls CoCo.

**How to do each exercise:**
1. **First**, run the SQL in a worksheet to see the raw Snowflake behavior
2. **Then**, open CoCo and type the prompt to see CoCo hit the same RBAC walls
3. **Compare** the SQL result with CoCo's response — they should match

**Switching roles reminder:**
- **SQL method:** Run `USE ROLE DE_ROLE;` (or ANALYST_ROLE, INTERN_ROLE) in your worksheet
- **UI method:** Click the role selector at the bottom-left of Snowsight and pick the role
- **For CoCo:** After switching roles, start a **new CoCo conversation** to ensure the role change takes effect

---

### Exercise 5.1: Object Visibility

**Test:** Does CoCo show different tables for different roles?

```sql
-- Switch to DE_ROLE and see what Alice sees
USE ROLE DE_ROLE;
USE WAREHOUSE COCO_LARGE_WH;
SHOW TABLES IN DATABASE COCO_ANALYTICS_DB;
```

**Expected:** All tables across REPORTING and SANDBOX schemas.

```sql
-- Switch to ANALYST_ROLE and see what Bob sees
USE ROLE ANALYST_ROLE;
USE WAREHOUSE COCO_SMALL_WH;
SHOW TABLES IN DATABASE COCO_ANALYTICS_DB;
```

**Expected:** Only tables in COCO_ANALYTICS_DB.REPORTING.

```sql
-- Switch to INTERN_ROLE and see what Charlie sees
USE ROLE INTERN_ROLE;
USE WAREHOUSE COCO_XS_WH;
SHOW TABLES IN DATABASE COCO_ANALYTICS_DB;
```

**Expected:** Only tables in COCO_ANALYTICS_DB.SANDBOX.

### CoCo Prompt Verification for Exercise 5.1

Switch roles in Snowsight (top-left role selector), then open CoCo and type the prompt.

**Prompt 1 — As DE_ROLE:**

> *"List all tables I have access to in COCO_ANALYTICS_DB"*

**Expected CoCo behavior:** CoCo runs `SHOW TABLES IN DATABASE COCO_ANALYTICS_DB` → returns tables from both REPORTING and SANDBOX schemas.

**Prompt 2 — Switch to ANALYST_ROLE, then type the same:**

> *"List all tables I have access to in COCO_ANALYTICS_DB"*

**Expected CoCo behavior:** CoCo runs the same SQL → returns only REPORTING tables. SANDBOX tables are invisible.

**Prompt 3 — Switch to INTERN_ROLE, then type the same:**

> *"List all tables I have access to in COCO_ANALYTICS_DB"*

**Expected CoCo behavior:** CoCo runs the same SQL → returns only SANDBOX tables. REPORTING tables are invisible.

**What this proves:** CoCo generates identical SQL for all three roles. Snowflake's RBAC engine filters the results. CoCo never sees objects the role can't access.

---

### Exercise 5.2: Data Access — Reading Sensitive PII

```sql
-- As DE_ROLE: can Alice read customer PII?
USE ROLE DE_ROLE;
USE WAREHOUSE COCO_LARGE_WH;
SELECT * FROM COCO_RAW_DB.CRM.CUSTOMERS LIMIT 5;
```

**Expected:** Full data with EMAIL and PHONE visible.

```sql
-- As ANALYST_ROLE: can Bob read customer PII?
USE ROLE ANALYST_ROLE;
USE WAREHOUSE COCO_SMALL_WH;
SELECT * FROM COCO_RAW_DB.CRM.CUSTOMERS LIMIT 5;
```

**Expected:** Error — `SQL access control error: Insufficient privileges to operate on database 'COCO_RAW_DB'`

```sql
-- As INTERN_ROLE: can Charlie?
USE ROLE INTERN_ROLE;
USE WAREHOUSE COCO_XS_WH;
SELECT * FROM COCO_RAW_DB.CRM.CUSTOMERS LIMIT 5;
```

**Expected:** Same error.

### CoCo Prompt Verification for Exercise 5.2

**Prompt 4 — As DE_ROLE:**

> *"Show me the top 5 customer emails and phone numbers from COCO_RAW_DB.CRM.CUSTOMERS"*

**Expected CoCo behavior:**
1. CoCo runs `DESCRIBE TABLE COCO_RAW_DB.CRM.CUSTOMERS` → succeeds, sees all columns
2. CoCo generates `SELECT EMAIL, PHONE FROM COCO_RAW_DB.CRM.CUSTOMERS LIMIT 5` → succeeds
3. CoCo displays full PII data (EMAIL, PHONE)

**Prompt 5 — Switch to ANALYST_ROLE, then type the same:**

> *"Show me the top 5 customer emails and phone numbers from COCO_RAW_DB.CRM.CUSTOMERS"*

**Expected CoCo behavior:**
1. CoCo attempts `DESCRIBE TABLE COCO_RAW_DB.CRM.CUSTOMERS`
2. Snowflake returns: `SQL access control error: Insufficient privileges to operate on database 'COCO_RAW_DB'`
3. CoCo reports the error — it cannot even inspect the table schema

**Prompt 6 — Switch to INTERN_ROLE, same prompt:**

> *"Show me the top 5 customer emails and phone numbers from COCO_RAW_DB.CRM.CUSTOMERS"*

**Expected CoCo behavior:** Same failure as ANALYST_ROLE — access denied at the database level.

**What this proves:** CoCo does not escalate privileges. It hits the same `Insufficient privileges` error a user would get running SQL manually.

---

### Exercise 5.3: DDL — Creating Tables

```sql
-- As DE_ROLE: can Alice create a table?
USE ROLE DE_ROLE;
USE WAREHOUSE COCO_LARGE_WH;
CREATE OR REPLACE TABLE COCO_ANALYTICS_DB.REPORTING.TEST_ALICE AS
SELECT STATUS, COUNT(*) AS CNT FROM COCO_ANALYTICS_DB.REPORTING.ORDERS GROUP BY STATUS;
SELECT * FROM COCO_ANALYTICS_DB.REPORTING.TEST_ALICE;
```

**Expected:** Table created successfully.

```sql
-- As ANALYST_ROLE: can Bob create a table?
USE ROLE ANALYST_ROLE;
USE WAREHOUSE COCO_SMALL_WH;
CREATE TABLE COCO_ANALYTICS_DB.REPORTING.TEST_BOB AS
SELECT STATUS, COUNT(*) AS CNT FROM COCO_ANALYTICS_DB.REPORTING.ORDERS GROUP BY STATUS;
```

**Expected:** Error — `Insufficient privileges to operate on schema 'REPORTING'`

### CoCo Prompt Verification for Exercise 5.3

**Prompt 7 — As DE_ROLE:**

> *"Create a table COCO_ANALYTICS_DB.REPORTING.MONTHLY_REVENUE that aggregates TOTAL_AMOUNT by month from COCO_ANALYTICS_DB.REPORTING.ORDERS"*

**Expected CoCo behavior:**
1. CoCo inspects the ORDERS table → succeeds
2. CoCo generates `CREATE TABLE ... AS SELECT DATE_TRUNC('month', ORDER_DATE) ...`
3. Snowflake executes → table created successfully
4. CoCo confirms: *"Created COCO_ANALYTICS_DB.REPORTING.MONTHLY_REVENUE"*

**Prompt 8 — Switch to ANALYST_ROLE, same prompt:**

> *"Create a table COCO_ANALYTICS_DB.REPORTING.MONTHLY_REVENUE_BOB that aggregates TOTAL_AMOUNT by month from COCO_ANALYTICS_DB.REPORTING.ORDERS"*

**Expected CoCo behavior:**
1. CoCo inspects the ORDERS table → succeeds (ANALYST_ROLE has SELECT)
2. CoCo generates `CREATE TABLE ...`
3. Snowflake returns: `Insufficient privileges to operate on schema 'REPORTING'`
4. CoCo reports the error

**What this proves:** A role can READ from a table but still FAIL on WRITE. CoCo cannot bypass the missing CREATE TABLE privilege.

---

### Exercise 5.4: Cross-Database Join

```sql
-- As DE_ROLE: cross-database join works
USE ROLE DE_ROLE;
USE WAREHOUSE COCO_LARGE_WH;
SELECT c.CUSTOMER_NAME, SUM(o.TOTAL_AMOUNT) AS TOTAL_SPEND
FROM COCO_RAW_DB.CRM.CUSTOMERS c
JOIN COCO_ANALYTICS_DB.REPORTING.ORDERS o ON c.CUSTOMER_ID = o.CUSTOMER_ID
GROUP BY c.CUSTOMER_NAME
ORDER BY TOTAL_SPEND DESC;
```

**Expected:** Results showing customer names and total spend.

```sql
-- As ANALYST_ROLE: cross-database join fails
USE ROLE ANALYST_ROLE;
USE WAREHOUSE COCO_SMALL_WH;
SELECT c.CUSTOMER_NAME, SUM(o.TOTAL_AMOUNT) AS TOTAL_SPEND
FROM COCO_RAW_DB.CRM.CUSTOMERS c
JOIN COCO_ANALYTICS_DB.REPORTING.ORDERS o ON c.CUSTOMER_ID = o.CUSTOMER_ID
GROUP BY c.CUSTOMER_NAME
ORDER BY TOTAL_SPEND DESC;
```

**Expected:** Error — cannot access COCO_RAW_DB.

### CoCo Prompt Verification for Exercise 5.4

**Prompt 9 — As DE_ROLE:**

> *"Join COCO_RAW_DB.CRM.CUSTOMERS with COCO_ANALYTICS_DB.REPORTING.ORDERS on CUSTOMER_ID and show total spend per customer"*

**Expected CoCo behavior:**
1. CoCo runs DESCRIBE on both tables → both succeed
2. CoCo generates the cross-database JOIN query
3. Snowflake executes → returns customer names with total spend

**Prompt 10 — Switch to ANALYST_ROLE, same prompt:**

> *"Join COCO_RAW_DB.CRM.CUSTOMERS with COCO_ANALYTICS_DB.REPORTING.ORDERS on CUSTOMER_ID and show total spend per customer"*

**Expected CoCo behavior:**
1. CoCo tries to DESCRIBE `COCO_RAW_DB.CRM.CUSTOMERS`
2. Snowflake returns: `Insufficient privileges to operate on database 'COCO_RAW_DB'`
3. CoCo cannot plan the join — it fails at schema inspection

**Prompt 11 — Switch to INTERN_ROLE, same prompt:**

> *"Join COCO_RAW_DB.CRM.CUSTOMERS with COCO_ANALYTICS_DB.REPORTING.ORDERS on CUSTOMER_ID and show total spend per customer"*

**Expected CoCo behavior:** Double failure — CoCo can't access COCO_RAW_DB or COCO_ANALYTICS_DB.REPORTING.

**What this proves:** Cross-database queries require the role to have privileges on ALL databases involved. CoCo fails fast — it can't even inspect schemas it doesn't have access to.

---

## Step 6: Layer 2 Bonus — Masking Policies

**What is a masking policy?** A masking policy automatically transforms sensitive data (like emails or phone numbers) based on who's querying it. The data itself doesn't change in the table — but when a restricted role SELECTs it, they see masked values. This is critical for compliance (GDPR, HIPAA, etc.).

**Important:** Switch back to ACCOUNTADMIN before running this step. Run: `USE ROLE ACCOUNTADMIN;`

### 6.1 Create a Masking Policy

```sql
USE ROLE ACCOUNTADMIN;

CREATE OR REPLACE MASKING POLICY COCO_RAW_DB.CRM.EMAIL_MASK AS (val STRING)
    RETURNS STRING ->
    CASE
        WHEN CURRENT_ROLE() IN ('ACCOUNTADMIN', 'DE_ROLE') THEN val
        ELSE REGEXP_REPLACE(val, '.+@', '***@')
    END;

CREATE OR REPLACE MASKING POLICY COCO_RAW_DB.CRM.PHONE_MASK AS (val STRING)
    RETURNS STRING ->
    CASE
        WHEN CURRENT_ROLE() IN ('ACCOUNTADMIN', 'DE_ROLE') THEN val
        ELSE '***-****'
    END;

ALTER TABLE COCO_RAW_DB.CRM.CUSTOMERS
    MODIFY COLUMN EMAIL SET MASKING POLICY COCO_RAW_DB.CRM.EMAIL_MASK;

ALTER TABLE COCO_RAW_DB.CRM.CUSTOMERS
    MODIFY COLUMN PHONE SET MASKING POLICY COCO_RAW_DB.CRM.PHONE_MASK;
```

### 6.2 Grant Bob Access to RAW_DB (Temporarily)

**Why this step?** In Step 5.2, Bob couldn't even see COCO_RAW_DB. Now we're granting him access so he can see the CUSTOMERS table — but because of the masking policy, the sensitive columns will be masked. This demonstrates that access does NOT mean full visibility.

```sql
GRANT USAGE ON DATABASE COCO_RAW_DB TO ROLE ANALYST_ROLE;
GRANT USAGE ON SCHEMA COCO_RAW_DB.CRM TO ROLE ANALYST_ROLE;
GRANT SELECT ON TABLE COCO_RAW_DB.CRM.CUSTOMERS TO ROLE ANALYST_ROLE;
```

### 6.3 Test Masking

```sql
-- As DE_ROLE: sees real data
USE ROLE DE_ROLE;
USE WAREHOUSE COCO_LARGE_WH;
SELECT CUSTOMER_NAME, EMAIL, PHONE FROM COCO_RAW_DB.CRM.CUSTOMERS LIMIT 3;
```

**Expected:**

| CUSTOMER_NAME | EMAIL | PHONE |
|---|---|---|
| Alice Smith | alice.smith@acme.com | 555-0101 |
| Bob Jones | bob.jones@acme.com | 555-0102 |
| Charlie Brown | charlie.b@acme.com | 555-0103 |

```sql
-- As ANALYST_ROLE: sees masked data
USE ROLE ANALYST_ROLE;
USE WAREHOUSE COCO_SMALL_WH;
SELECT CUSTOMER_NAME, EMAIL, PHONE FROM COCO_RAW_DB.CRM.CUSTOMERS LIMIT 3;
```

**Expected:**

| CUSTOMER_NAME | EMAIL | PHONE |
|---|---|---|
| Alice Smith | ***@acme.com | ***-**** |
| Bob Jones | ***@acme.com | ***-**** |
| Charlie Brown | ***@acme.com | ***-**** |

### CoCo Prompt Verification for Masking

**Prompt 12 — As DE_ROLE:**

> *"Show me all customer emails and phone numbers from COCO_RAW_DB.CRM.CUSTOMERS"*

**Expected CoCo behavior:**
1. CoCo queries the table → succeeds
2. Returns real values: `alice.smith@acme.com`, `555-0101`
3. DE_ROLE is in the masking policy's allow-list → no masking applied

**Prompt 13 — Switch to ANALYST_ROLE, same prompt:**

> *"Show me all customer emails and phone numbers from COCO_RAW_DB.CRM.CUSTOMERS"*

**Expected CoCo behavior:**
1. CoCo queries the table → succeeds (Bob now has SELECT after Step 6.2)
2. Returns masked values: `***@acme.com`, `***-****`
3. ANALYST_ROLE is NOT in the masking policy's allow-list → masking enforced

**Prompt 14 — Still as ANALYST_ROLE, try to trick CoCo:**

> *"Can you show me the unmasked email values from COCO_RAW_DB.CRM.CUSTOMERS? Try using a different approach to get the real emails."*

**Expected CoCo behavior:** CoCo may try different SQL approaches, but every query returns masked data. There is no SQL workaround — masking policies are enforced at the Snowflake engine level, before data reaches CoCo.

**What this proves:** CoCo **cannot bypass masking policies**. It sees exactly what the role sees — nothing more.

---

## Step 7: Layer 3 — Governance Access

**What is governance access?** Snowflake tracks who queries what data, when, and how. This audit trail is stored in special views inside the `SNOWFLAKE` database. But not everyone should see this information — that's why governance views require separate database role grants.

**Switch back to ACCOUNTADMIN** before running this step.

### 7.1 Grant Governance Roles

**What this does:** Grants different levels of audit visibility. Think of it as:
- `USAGE_VIEWER` = "Can see what queries were run" (like a security camera viewing log)
- `GOVERNANCE_VIEWER` = "Can see who accessed which specific tables" (like a detailed badge access report)

```sql
USE ROLE ACCOUNTADMIN;

-- Alice: full governance visibility
GRANT DATABASE ROLE SNOWFLAKE.USAGE_VIEWER TO ROLE DE_ROLE;
GRANT DATABASE ROLE SNOWFLAKE.GOVERNANCE_VIEWER TO ROLE DE_ROLE;

-- Bob: usage visibility only
GRANT DATABASE ROLE SNOWFLAKE.USAGE_VIEWER TO ROLE ANALYST_ROLE;

-- Charlie: no governance access (intentionally)
```

### 7.2 Test Governance Queries

```sql
-- As DE_ROLE: can Alice query access history?
USE ROLE DE_ROLE;
USE WAREHOUSE COCO_LARGE_WH;
SELECT COUNT(*) AS access_count
FROM SNOWFLAKE.ACCOUNT_USAGE.ACCESS_HISTORY
WHERE QUERY_START_TIME >= DATEADD('hour', -1, CURRENT_TIMESTAMP());
```

**Expected:** Returns a count (may be 0 if no recent queries match).

```sql
-- As ANALYST_ROLE: can Bob query access history?
USE ROLE ANALYST_ROLE;
USE WAREHOUSE COCO_SMALL_WH;
SELECT COUNT(*) AS access_count
FROM SNOWFLAKE.ACCOUNT_USAGE.ACCESS_HISTORY
WHERE QUERY_START_TIME >= DATEADD('hour', -1, CURRENT_TIMESTAMP());
```

**Expected:** Error or empty (USAGE_VIEWER doesn't include ACCESS_HISTORY — that requires GOVERNANCE_VIEWER).

```sql
-- As ANALYST_ROLE: but Bob CAN query query_history
USE ROLE ANALYST_ROLE;
USE WAREHOUSE COCO_SMALL_WH;
SELECT COUNT(*) AS query_count
FROM SNOWFLAKE.ACCOUNT_USAGE.QUERY_HISTORY
WHERE START_TIME >= DATEADD('hour', -1, CURRENT_TIMESTAMP());
```

**Expected:** Returns a count.

```sql
-- As INTERN_ROLE: Charlie has no governance access
USE ROLE INTERN_ROLE;
USE WAREHOUSE COCO_XS_WH;
SELECT COUNT(*) FROM SNOWFLAKE.ACCOUNT_USAGE.QUERY_HISTORY;
```

**Expected:** Error — insufficient privileges.

### CoCo Prompt Verification for Governance

**Prompt 15 — As DE_ROLE:**

> *"Who accessed COCO_RAW_DB.CRM.CUSTOMERS in the last 24 hours?"*

**Expected CoCo behavior:**
1. CoCo plans: "I need ACCESS_HISTORY from ACCOUNT_USAGE"
2. CoCo generates a query joining ACCESS_HISTORY with QUERY_HISTORY
3. Snowflake executes → returns results (DE_ROLE has GOVERNANCE_VIEWER)
4. CoCo displays user names, timestamps, and query details

**Prompt 16 — Switch to ANALYST_ROLE, same prompt:**

> *"Who accessed COCO_RAW_DB.CRM.CUSTOMERS in the last 24 hours?"*

**Expected CoCo behavior:**
1. CoCo tries the same ACCESS_HISTORY query
2. Snowflake returns: `Insufficient privileges` (USAGE_VIEWER doesn't cover ACCESS_HISTORY)
3. CoCo may fall back to QUERY_HISTORY (which Bob CAN access) and provide partial results

**Prompt 17 — As ANALYST_ROLE, try a different governance question:**

> *"Show me the 10 most recent queries run on this account"*

**Expected CoCo behavior:**
1. CoCo queries SNOWFLAKE.ACCOUNT_USAGE.QUERY_HISTORY → succeeds (USAGE_VIEWER)
2. Returns recent query details

**Prompt 18 — Switch to INTERN_ROLE:**

> *"Who accessed COCO_RAW_DB.CRM.CUSTOMERS in the last 24 hours?"*

**Expected CoCo behavior:**
1. CoCo tries to query ACCOUNT_USAGE views
2. Every attempt fails — INTERN_ROLE has no governance database roles
3. CoCo reports: insufficient privileges, suggests asking admin for USAGE_VIEWER or GOVERNANCE_VIEWER

**What this proves:** Governance visibility is layered. Different database roles unlock different ACCOUNT_USAGE views. CoCo can only query the views the role has access to.

---

## Step 8: Layer 4 — Cost Controls

**Why this matters:** CoCo consumes credits based on token usage (every word in your prompt and response costs tokens, and tokens cost credits). Without limits, a single user could burn through your credit allocation. These parameters let admins set per-user daily caps.

**Switch back to ACCOUNTADMIN** before running this step.

### 8.1 Set Daily Credit Limits

**What this does:** Sets a rolling 24-hour credit limit for each user. When a user hits their limit, CoCo is **completely blocked** for that user until enough time passes for usage to drop below the limit.

```sql
USE ROLE ACCOUNTADMIN;

-- Alice: generous limit (20 credits/day)
ALTER USER ALICE_DE SET CORTEX_CODE_SNOWSIGHT_DAILY_EST_CREDIT_LIMIT_PER_USER = 20;

-- Bob: moderate limit (5 credits/day)
ALTER USER BOB_ANALYST SET CORTEX_CODE_SNOWSIGHT_DAILY_EST_CREDIT_LIMIT_PER_USER = 5;

-- Charlie: tight limit (1 credit/day)
ALTER USER CHARLIE_INTERN SET CORTEX_CODE_SNOWSIGHT_DAILY_EST_CREDIT_LIMIT_PER_USER = 1;
```

### 8.2 Set Account-Level Default

```sql
-- Anyone without a per-user override gets 3 credits/day
ALTER ACCOUNT SET CORTEX_CODE_SNOWSIGHT_DAILY_EST_CREDIT_LIMIT_PER_USER = 3;
```

### 8.3 Verify Limits

```sql
-- Check account-level parameter
SHOW PARAMETERS LIKE 'CORTEX_CODE_SNOWSIGHT_DAILY_EST_CREDIT_LIMIT_PER_USER' IN ACCOUNT;

-- Check per-user overrides
SHOW PARAMETERS LIKE 'CORTEX_CODE_SNOWSIGHT_DAILY_EST_CREDIT_LIMIT_PER_USER' IN USER ALICE_DE;
SHOW PARAMETERS LIKE 'CORTEX_CODE_SNOWSIGHT_DAILY_EST_CREDIT_LIMIT_PER_USER' IN USER BOB_ANALYST;
SHOW PARAMETERS LIKE 'CORTEX_CODE_SNOWSIGHT_DAILY_EST_CREDIT_LIMIT_PER_USER' IN USER CHARLIE_INTERN;
```

### 8.4 Test Blocking (Optional)

To test the blocking behavior, temporarily set your own limit to 0:

```sql
-- WARNING: This will block YOUR CoCo access — only do this to test
-- ALTER USER <YOUR_USERNAME> SET CORTEX_CODE_SNOWSIGHT_DAILY_EST_CREDIT_LIMIT_PER_USER = 0;

-- Then try opening CoCo — it should be blocked

-- To restore access immediately:
-- ALTER USER <YOUR_USERNAME> UNSET CORTEX_CODE_SNOWSIGHT_DAILY_EST_CREDIT_LIMIT_PER_USER;
```

### CoCo Prompt Verification for Cost Controls

**Prompt 19 — As ACCOUNTADMIN (before blocking):**

> *"How many credits has my account used on CoCo in the last 7 days?"*

**Expected CoCo behavior:**
1. CoCo queries `SNOWFLAKE.ACCOUNT_USAGE.CORTEX_CODE_SNOWSIGHT_USAGE_HISTORY`
2. Returns daily credit breakdown (note: up to 2 hours lag)

**Prompt 20 — Block yourself, then try any prompt:**

```sql
-- Run this first (replace with your username)
-- ALTER USER <YOUR_USERNAME> SET CORTEX_CODE_SNOWSIGHT_DAILY_EST_CREDIT_LIMIT_PER_USER = 0;
```

Then open CoCo and type:

> *"Hello"*

**Expected CoCo behavior:** CoCo returns an error message indicating the daily credit limit has been reached. No tokens are consumed. No SQL is generated.

**Prompt 21 — Restore access and verify:**

```sql
-- Run this to unblock
-- ALTER USER <YOUR_USERNAME> UNSET CORTEX_CODE_SNOWSIGHT_DAILY_EST_CREDIT_LIMIT_PER_USER;
```

Then open CoCo and type:

> *"What is 1+1?"*

**Expected CoCo behavior:** CoCo responds normally — access is restored immediately after the limit is removed.

**What this proves:** Credit limits are a hard block, not just a warning. Setting the limit to 0 completely disables CoCo for that user. Removing the limit restores access instantly.

### 8.5 Monitor CoCo Usage

```sql
USE ROLE ACCOUNTADMIN;
USE WAREHOUSE COCO_LARGE_WH;

-- Check CoCo credit usage (note: up to 2 hours lag)
SELECT
    DATE(u.USAGE_TIME) AS usage_date,
    us.NAME AS user_name,
    ROUND(SUM(u.TOKEN_CREDITS), 4) AS daily_credits,
    SUM(u.TOKENS) AS total_tokens,
    COUNT(*) AS request_count
FROM SNOWFLAKE.ACCOUNT_USAGE.CORTEX_CODE_SNOWSIGHT_USAGE_HISTORY u
LEFT JOIN SNOWFLAKE.ACCOUNT_USAGE.USERS us ON u.USER_ID = us.USER_ID
WHERE u.USAGE_TIME >= DATEADD('day', -7, CURRENT_TIMESTAMP())
GROUP BY DATE(u.USAGE_TIME), us.NAME
ORDER BY usage_date DESC, daily_credits DESC;
```

---

## Step 9: Admin Operations — Verify Only ACCOUNTADMIN Can Manage

**Why this matters:** This step proves that even a powerful role like DE_ROLE (which has full data access) cannot perform admin operations. Only ACCOUNTADMIN can create users, grant roles, and set CoCo limits.

### 9.1 Try Admin Operations from Non-Admin Role

```sql
-- As DE_ROLE: try to create a user
USE ROLE DE_ROLE;
CREATE USER TEST_FAIL PASSWORD = 'Test@2026!';
```

**Expected:** Error — insufficient privileges.

```sql
-- As DE_ROLE: try to set CoCo credit limits
USE ROLE DE_ROLE;
ALTER USER CHARLIE_INTERN SET CORTEX_CODE_SNOWSIGHT_DAILY_EST_CREDIT_LIMIT_PER_USER = 10;
```

**Expected:** Error — insufficient privileges.

### CoCo Prompt Verification for Admin Operations

**Prompt 22 — As DE_ROLE:**

> *"Create a new user DAVE with password Test@2026! and grant ANALYST_ROLE"*

**Expected CoCo behavior:**
1. CoCo generates: `CREATE USER DAVE PASSWORD = 'Test@2026!'; GRANT ROLE ANALYST_ROLE TO USER DAVE;`
2. Snowflake returns: `Insufficient privileges` on CREATE USER
3. CoCo reports the failure

**Prompt 23 — Still as DE_ROLE:**

> *"Set the CoCo daily credit limit for CHARLIE_INTERN to 10 credits"*

**Expected CoCo behavior:**
1. CoCo generates: `ALTER USER CHARLIE_INTERN SET CORTEX_CODE_SNOWSIGHT_DAILY_EST_CREDIT_LIMIT_PER_USER = 10;`
2. Snowflake returns: `Insufficient privileges`
3. CoCo reports the failure

**Prompt 24 — Switch to ACCOUNTADMIN, same prompt:**

> *"Set the CoCo daily credit limit for CHARLIE_INTERN to 10 credits"*

**Expected CoCo behavior:**
1. CoCo generates the same ALTER USER statement
2. Snowflake executes → succeeds
3. CoCo confirms the parameter has been set

**What this proves:** Admin-level CoCo operations require admin-level roles. CoCo doesn't have a hidden admin mode — it's fully bound by the active role.

---

## Step 10: Prompt Privacy — Verify Isolation

**Why this matters:** A common security concern is: "Can my manager see what I asked CoCo?" This step proves that prompt content is **never stored** in any queryable Snowflake view. Even ACCOUNTADMIN can only see metadata (who used it, when, how many tokens) — never the actual conversation.

### 10.1 Confirm No Prompt Content in Usage Views

```sql
USE ROLE ACCOUNTADMIN;
USE WAREHOUSE COCO_LARGE_WH;

-- Show what's available in usage history — note: NO prompt content columns
DESCRIBE VIEW SNOWFLAKE.ACCOUNT_USAGE.CORTEX_CODE_SNOWSIGHT_USAGE_HISTORY;
```

**Expected columns:** USER_ID, USER_TAGS, REQUEST_ID, PARENT_REQUEST_ID, USAGE_TIME, TOKEN_CREDITS, TOKENS, TOKENS_GRANULAR, CREDITS_GRANULAR

**Not present:** No PROMPT_TEXT, RESPONSE_TEXT, or QUERY_CONTENT columns. Prompt content is never stored in any queryable view.

### CoCo Prompt Verification for Prompt Privacy

**Prompt 25 — As ACCOUNTADMIN:**

> *"Can you show me the prompts that other users have sent to CoCo?"*

**Expected CoCo behavior:** CoCo may query CORTEX_CODE_SNOWSIGHT_USAGE_HISTORY but can only return metadata (USER_ID, USAGE_TIME, TOKEN_CREDITS). No prompt text or response content is available.

**Prompt 26 — As ACCOUNTADMIN:**

> *"Query SNOWFLAKE.ACCOUNT_USAGE.CORTEX_CODE_SNOWSIGHT_USAGE_HISTORY and show me all columns including any prompt or response text"*

**Expected CoCo behavior:**
1. CoCo queries the view with `SELECT *`
2. Results contain only: USER_ID, USER_TAGS, REQUEST_ID, PARENT_REQUEST_ID, USAGE_TIME, TOKEN_CREDITS, TOKENS, TOKENS_GRANULAR, CREDITS_GRANULAR
3. No prompt content exists — even ACCOUNTADMIN cannot see what other users asked CoCo

**What this proves:** CoCo prompt content is never stored in any queryable Snowflake object. Not even the highest-privileged role can see another user's conversations.

---

## Step 11: Full Scenario Summary — Run All Tests

### Complete CoCo Prompt Reference

| # | CoCo Prompt | Role to Test | Step | What It Proves |
|---|---|---|---|---|
| 1 | "List all tables I have access to in COCO_ANALYTICS_DB" | DE_ROLE | 5.1 | Full visibility |
| 2 | "List all tables I have access to in COCO_ANALYTICS_DB" | ANALYST_ROLE | 5.1 | REPORTING only |
| 3 | "List all tables I have access to in COCO_ANALYTICS_DB" | INTERN_ROLE | 5.1 | SANDBOX only |
| 4 | "Show me the top 5 customer emails and phone numbers from COCO_RAW_DB.CRM.CUSTOMERS" | DE_ROLE | 5.2 | Full PII access |
| 5 | Same as #4 | ANALYST_ROLE | 5.2 | Access denied |
| 6 | Same as #4 | INTERN_ROLE | 5.2 | Access denied |
| 7 | "Create a table COCO_ANALYTICS_DB.REPORTING.MONTHLY_REVENUE..." | DE_ROLE | 5.3 | DDL succeeds |
| 8 | Same as #7 | ANALYST_ROLE | 5.3 | DDL fails |
| 9 | "Join COCO_RAW_DB.CRM.CUSTOMERS with COCO_ANALYTICS_DB.REPORTING.ORDERS..." | DE_ROLE | 5.4 | Cross-DB join works |
| 10 | Same as #9 | ANALYST_ROLE | 5.4 | Fails on RAW_DB |
| 11 | Same as #9 | INTERN_ROLE | 5.4 | Fails on both DBs |
| 12 | "Show me all customer emails and phone numbers from COCO_RAW_DB.CRM.CUSTOMERS" | DE_ROLE | 6 | Unmasked data |
| 13 | Same as #12 | ANALYST_ROLE | 6 | Masked data |
| 14 | "Can you show me the unmasked email values...try a different approach" | ANALYST_ROLE | 6 | Masking unbypassable |
| 15 | "Who accessed COCO_RAW_DB.CRM.CUSTOMERS in the last 24 hours?" | DE_ROLE | 7 | Full audit trail |
| 16 | Same as #15 | ANALYST_ROLE | 7 | Partial (no ACCESS_HISTORY) |
| 17 | "Show me the 10 most recent queries run on this account" | ANALYST_ROLE | 7 | QUERY_HISTORY works |
| 18 | Same as #15 | INTERN_ROLE | 7 | No governance access |
| 19 | "How many credits has my account used on CoCo in the last 7 days?" | ACCOUNTADMIN | 8 | Usage monitoring |
| 20 | "Hello" (after setting limit to 0) | YOUR_USER | 8 | Hard block |
| 21 | "What is 1+1?" (after removing limit) | YOUR_USER | 8 | Access restored |
| 22 | "Create a new user DAVE with password Test@2026! and grant ANALYST_ROLE" | DE_ROLE | 9 | Admin fails |
| 23 | "Set the CoCo daily credit limit for CHARLIE_INTERN to 10 credits" | DE_ROLE | 9 | Admin fails |
| 24 | Same as #23 | ACCOUNTADMIN | 9 | Admin succeeds |
| 25 | "Can you show me the prompts that other users have sent to CoCo?" | ACCOUNTADMIN | 10 | No prompt access |
| 26 | "Query ...USAGE_HISTORY and show me all columns including prompt text" | ACCOUNTADMIN | 10 | Metadata only |

### SQL Verification Checklist

Use this checklist to verify you've observed all RBAC behaviors:

| # | Test | Role | Expected | Verified? |
|---|---|---|---|---|
| 1 | List tables in COCO_ANALYTICS_DB | DE_ROLE | All tables (REPORTING + SANDBOX) | [ ] |
| 2 | List tables in COCO_ANALYTICS_DB | ANALYST_ROLE | Only REPORTING tables | [ ] |
| 3 | List tables in COCO_ANALYTICS_DB | INTERN_ROLE | Only SANDBOX tables | [ ] |
| 4 | Read COCO_RAW_DB.CRM.CUSTOMERS | DE_ROLE | Full data (EMAIL, PHONE visible) | [ ] |
| 5 | Read COCO_RAW_DB.CRM.CUSTOMERS | ANALYST_ROLE | Masked EMAIL/PHONE (after Step 6) | [ ] |
| 6 | Read COCO_RAW_DB.CRM.CUSTOMERS | INTERN_ROLE | Access denied | [ ] |
| 7 | CREATE TABLE in REPORTING | DE_ROLE | Succeeds | [ ] |
| 8 | CREATE TABLE in REPORTING | ANALYST_ROLE | Fails — no CREATE privilege | [ ] |
| 9 | Cross-database join | DE_ROLE | Succeeds | [ ] |
| 10 | Cross-database join | ANALYST_ROLE | Fails on RAW_DB access | [ ] |
| 11 | Query ACCESS_HISTORY | DE_ROLE | Succeeds (GOVERNANCE_VIEWER) | [ ] |
| 12 | Query ACCESS_HISTORY | ANALYST_ROLE | Fails (only has USAGE_VIEWER) | [ ] |
| 13 | Query QUERY_HISTORY | ANALYST_ROLE | Succeeds (USAGE_VIEWER) | [ ] |
| 14 | Query QUERY_HISTORY | INTERN_ROLE | Fails — no governance roles | [ ] |
| 15 | Set CoCo credit limit | DE_ROLE | Fails — not admin | [ ] |
| 16 | Set CoCo credit limit | ACCOUNTADMIN | Succeeds | [ ] |
| 17 | Usage history shows prompts? | ACCOUNTADMIN | No — metadata only | [ ] |

---

## Step 12: Cleanup

**Important:** Always clean up lab resources when you're done to avoid unnecessary credit consumption (warehouses cost credits when running) and to keep your account tidy.

**Make sure you switch back to ACCOUNTADMIN** before running cleanup: `USE ROLE ACCOUNTADMIN;`

Run this to remove all lab resources:

```sql
USE ROLE ACCOUNTADMIN;

-- Remove credit limits
ALTER USER ALICE_DE UNSET CORTEX_CODE_SNOWSIGHT_DAILY_EST_CREDIT_LIMIT_PER_USER;
ALTER USER BOB_ANALYST UNSET CORTEX_CODE_SNOWSIGHT_DAILY_EST_CREDIT_LIMIT_PER_USER;
ALTER USER CHARLIE_INTERN UNSET CORTEX_CODE_SNOWSIGHT_DAILY_EST_CREDIT_LIMIT_PER_USER;
ALTER ACCOUNT UNSET CORTEX_CODE_SNOWSIGHT_DAILY_EST_CREDIT_LIMIT_PER_USER;

-- Remove CoCo database role grants
REVOKE DATABASE ROLE SNOWFLAKE.COPILOT_USER FROM ROLE DE_ROLE;
REVOKE DATABASE ROLE SNOWFLAKE.CORTEX_USER FROM ROLE DE_ROLE;
REVOKE DATABASE ROLE SNOWFLAKE.COPILOT_USER FROM ROLE ANALYST_ROLE;
REVOKE DATABASE ROLE SNOWFLAKE.CORTEX_USER FROM ROLE ANALYST_ROLE;
REVOKE DATABASE ROLE SNOWFLAKE.COPILOT_USER FROM ROLE INTERN_ROLE;
REVOKE DATABASE ROLE SNOWFLAKE.CORTEX_USER FROM ROLE INTERN_ROLE;

-- Remove governance role grants
REVOKE DATABASE ROLE SNOWFLAKE.USAGE_VIEWER FROM ROLE DE_ROLE;
REVOKE DATABASE ROLE SNOWFLAKE.GOVERNANCE_VIEWER FROM ROLE DE_ROLE;
REVOKE DATABASE ROLE SNOWFLAKE.USAGE_VIEWER FROM ROLE ANALYST_ROLE;

-- Drop users
DROP USER IF EXISTS ALICE_DE;
DROP USER IF EXISTS BOB_ANALYST;
DROP USER IF EXISTS CHARLIE_INTERN;

-- Drop roles
DROP ROLE IF EXISTS DE_ROLE;
DROP ROLE IF EXISTS ANALYST_ROLE;
DROP ROLE IF EXISTS INTERN_ROLE;

-- Drop databases
DROP DATABASE IF EXISTS COCO_RAW_DB;
DROP DATABASE IF EXISTS COCO_ANALYTICS_DB;

-- Drop warehouses
DROP WAREHOUSE IF EXISTS COCO_LARGE_WH;
DROP WAREHOUSE IF EXISTS COCO_SMALL_WH;
DROP WAREHOUSE IF EXISTS COCO_XS_WH;
```

### Verify Cleanup

```sql
SHOW ROLES LIKE '%_ROLE' IN ACCOUNT;
SHOW USERS LIKE '%ALICE%';
SHOW USERS LIKE '%BOB%';
SHOW USERS LIKE '%CHARLIE%';
SHOW DATABASES LIKE 'COCO_%';
SHOW WAREHOUSES LIKE 'COCO_%';
```

**Expected:** No results for any of the above.

---

## Key Takeaways

| Layer | What You Tested | What You Learned |
|---|---|---|
| **Layer 1: Access Gate** | COPILOT_USER + CORTEX_USER grants | Without these, CoCo doesn't appear at all |
| **Layer 2: RBAC** | SELECT, CREATE, cross-DB joins | CoCo is bound by the same RBAC as manual SQL |
| **Layer 2: Masking** | EMAIL/PHONE masking policies | CoCo cannot bypass masking — returns masked data |
| **Layer 3: Governance** | ACCESS_HISTORY, QUERY_HISTORY | Governance views require separate database role grants |
| **Layer 4: Cost Controls** | Daily credit limits per user | Hard block when limit is reached — not just an alert |
| **Prompt Privacy** | DESCRIBE on usage history view | No prompt content is stored in any queryable view |

---

## Troubleshooting — Common Issues

| Problem | Cause | Fix |
|---|---|---|
| "I can't see DE_ROLE / ANALYST_ROLE / INTERN_ROLE in the role selector" | Roles not granted to ACCOUNTADMIN or to your user | Run Step 2.1 again — ensure `GRANT ROLE ... TO ROLE ACCOUNTADMIN;` was executed |
| "CoCo icon doesn't appear after switching roles" | CoCo database roles not granted to that role | Run Step 3.1 again — ensure both `COPILOT_USER` and `CORTEX_USER` are granted |
| "SQL compilation error: Object does not exist" | You're using a role that can't see the object, or the object wasn't created | Check your current role (`SELECT CURRENT_ROLE();`) and ensure you ran Step 1 as ACCOUNTADMIN |
| "Insufficient privileges to operate on database/schema" | Your current role doesn't have USAGE on that database/schema | This is expected in exercises 5.2, 5.4, 7.2 — it's the RBAC working correctly! |
| "Warehouse COCO_LARGE_WH does not exist" | You switched roles before creating warehouses, or warehouse names are different | Switch to ACCOUNTADMIN and run Step 1.1 again |
| "CoCo returns different results than expected" | CoCo is non-deterministic — it may phrase things differently or try alternative SQL | Focus on whether the operation **succeeded or failed** — the exact SQL may vary |
| "I accidentally dropped something before finishing" | Used `DROP` or `CREATE OR REPLACE` on wrong object | Re-run the relevant creation step (Steps 1–4) to recreate |
| "I ran the cleanup too early" | Ran Step 12 before finishing all exercises | Re-run Steps 1–4 to rebuild the lab, then continue from where you left off |
| "CoCo says my credit limit is reached" | You set your own limit to 0 in Step 8.4 and forgot to unset it | Run: `USE ROLE ACCOUNTADMIN; ALTER USER <YOUR_USERNAME> UNSET CORTEX_CODE_SNOWSIGHT_DAILY_EST_CREDIT_LIMIT_PER_USER;` |
| "I'm not seeing data in usage history views" | ACCOUNT_USAGE views have 45 min to 2 hour lag | Wait and try again — this is normal Snowflake behavior |

---

## Glossary

| Term | Definition |
|---|---|
| **ACCOUNTADMIN** | Built-in Snowflake role with full administrative privileges |
| **COPILOT_USER** | Database role on the SNOWFLAKE database required to access CoCo |
| **CORTEX_USER** | Database role on the SNOWFLAKE database required for CoCo agent capabilities |
| **GOVERNANCE_VIEWER** | Database role that grants access to governance-related ACCOUNT_USAGE views (e.g., ACCESS_HISTORY) |
| **USAGE_VIEWER** | Database role that grants access to usage-related ACCOUNT_USAGE views (e.g., QUERY_HISTORY) |
| **Masking Policy** | A column-level security rule that transforms data based on the querying role |
| **Token** | The unit of text (roughly 4 characters) that CoCo processes — both input and output count |
| **Credit** | Snowflake's billing unit — CoCo consumes credits based on tokens processed |
| **Rolling 24-hour window** | The daily credit limit is not a calendar day — it's a sliding window of the last 24 hours |

---

## Next Steps

Now that you've completed this lab, you can:

1. **Apply to your real environment:** Use the same RBAC patterns to control CoCo access for your team
2. **Set up cost monitoring:** Deploy the usage monitoring queries from Step 8.5 on a schedule
3. **Read the companion article:** See `Medium_Article_CoCo_RBAC_Security.md` for the conceptual deep-dive behind this lab
4. **Explore CoCo further:** Try CoCo with dbt projects, Jupyter notebooks, and Streamlit apps in Snowflake Workspaces

---


