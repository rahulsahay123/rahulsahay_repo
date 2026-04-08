# Quickstart: CoCo + Data Privacy & PII Tagging Hands-On Lab

**Duration:** 45–60 minutes
**Skill Level:** Beginner to Intermediate
**What you'll build:** An end-to-end data privacy pipeline — discover PII with automatic classification, tag sensitive columns, apply dynamic masking policies, and verify everything works using CoCo prompts.

---

## What You Will Learn

- How Snowflake's `SYSTEM$CLASSIFY` scans tables and detects PII automatically
- How to create and apply **object tags** to label sensitive columns
- How to build **masking policies** that hide data from unauthorized roles
- How **tag-based masking** automatically protects any column with a matching tag
- How **classification profiles** enable always-on, hands-free PII monitoring
- How CoCo accelerates every step through natural language prompts

---

## Before You Start: Key Concepts

| Term | What It Means | Analogy |
|---|---|---|
| **PII** | Personally Identifiable Information — names, emails, phone numbers, SSNs | Anything that could identify a real person |
| **SYSTEM$CLASSIFY** | A built-in stored procedure that scans a table and identifies sensitive columns | Like a document scanner that highlights PII |
| **Semantic Category** | What kind of data a column holds (e.g., `EMAIL`, `NAME`, `PHONE_NUMBER`) | A label for the data type |
| **Privacy Category** | How sensitive the data is (`IDENTIFIER`, `QUASI_IDENTIFIER`, `SENSITIVE`) | A sensitivity rating |
| **Object Tag** | A metadata label you attach to a column, table, schema, or database | A sticky note that says "this is sensitive" |
| **Masking Policy** | A rule that transforms data at query time based on who's asking | A privacy screen on a monitor |
| **Tag-Based Masking** | Attaching a masking policy to a tag — all tagged columns get masked automatically | One rule that protects thousands of columns |
| **Classification Profile** | A configuration that runs classification automatically on a schedule | An always-on security camera for your data |

---

## Prerequisites

1. **Snowflake Enterprise Edition** (or higher) — classification and masking require Enterprise
2. **ACCOUNTADMIN role** — needed to create roles, policies, and run classification
3. **CoCo enabled** — look for the sparkle icon in Snowsight or a Workspace
4. A **running warehouse** — `COMPUTE_WH` or any active warehouse

---

## Lab Architecture

```
┌──────────────────────────────────────────────────────────────────┐
│                    LAB ARCHITECTURE                              │
├──────────────────────────────────────────────────────────────────┤
│                                                                  │
│  Database:  PRIVACY_LAB_DB                                       │
│  Schemas:   PRIVACY_LAB_DB.SOURCE      (raw data with PII)       │
│             PRIVACY_LAB_DB.GOVERNANCE   (tags, policies)         │
│                                                                  │
│  Roles:     ACCOUNTADMIN    → sees everything, runs classify     │
│             PRIVACY_ADMIN   → manages tags & policies            │
│             DATA_CONSUMER   → reads data, sees masked PII        │
│                                                                  │
│  Tables:    SOURCE.CUSTOMERS       (name, email, phone, SSN)     │
│             SOURCE.TRANSACTIONS    (amounts, dates)              │
│             SOURCE.MEDICAL_RECORDS (diagnosis, patient info)     │
│                                                                  │
│  Flow:      CLASSIFY → TAG → MASK → VERIFY                       │
│                                                                  │
└──────────────────────────────────────────────────────────────────┘
```

---

## Step 1: Create the Infrastructure

Open a SQL Worksheet in Snowsight and run each block below as **ACCOUNTADMIN**.

### 1.1 Create Database, Schemas, and Roles

```sql
USE ROLE ACCOUNTADMIN;
USE WAREHOUSE COMPUTE_WH;

-- Database and schemas
CREATE OR REPLACE DATABASE PRIVACY_LAB_DB;
CREATE SCHEMA PRIVACY_LAB_DB.SOURCE;
CREATE SCHEMA PRIVACY_LAB_DB.GOVERNANCE;

-- Roles
CREATE OR REPLACE ROLE PRIVACY_ADMIN
    COMMENT = 'Manages tags, masking policies, and classification';
CREATE OR REPLACE ROLE DATA_CONSUMER
    COMMENT = 'Reads data but sees masked PII';

GRANT ROLE PRIVACY_ADMIN TO ROLE ACCOUNTADMIN;
GRANT ROLE DATA_CONSUMER TO ROLE ACCOUNTADMIN;

-- CoCo access for all roles
GRANT DATABASE ROLE SNOWFLAKE.COPILOT_USER TO ROLE PRIVACY_ADMIN;
GRANT DATABASE ROLE SNOWFLAKE.CORTEX_USER TO ROLE PRIVACY_ADMIN;
GRANT DATABASE ROLE SNOWFLAKE.COPILOT_USER TO ROLE DATA_CONSUMER;
GRANT DATABASE ROLE SNOWFLAKE.CORTEX_USER TO ROLE DATA_CONSUMER;
```

### 1.2 Create Sample Data with PII

```sql
-- Customers with various PII columns
CREATE OR REPLACE TABLE PRIVACY_LAB_DB.SOURCE.CUSTOMERS (
    CUSTOMER_ID INT,
    FIRST_NAME STRING,
    LAST_NAME STRING,
    EMAIL STRING,
    PHONE_NUMBER STRING,
    SSN STRING,
    DATE_OF_BIRTH DATE,
    ADDRESS STRING,
    CITY STRING,
    STATE STRING,
    ZIP_CODE STRING
);

INSERT INTO PRIVACY_LAB_DB.SOURCE.CUSTOMERS VALUES
    (1, 'Alice', 'Smith', 'alice.smith@acme.com', '555-867-5309', '123-45-6789', '1990-03-15', '123 Main St', 'New York', 'NY', '10001'),
    (2, 'Bob', 'Jones', 'bob.jones@globex.com', '555-234-5678', '234-56-7890', '1985-07-22', '456 Oak Ave', 'Chicago', 'IL', '60601'),
    (3, 'Charlie', 'Brown', 'charlie.b@initech.com', '555-345-6789', '345-67-8901', '1992-11-08', '789 Pine Rd', 'Denver', 'CO', '80201'),
    (4, 'Diana', 'Prince', 'diana.p@wayneent.com', '555-456-7890', '456-78-9012', '1988-01-30', '321 Elm Blvd', 'Seattle', 'WA', '98101'),
    (5, 'Eve', 'Wilson', 'eve.w@stark.com', '555-567-8901', '567-89-0123', '1995-06-12', '654 Cedar Ln', 'Austin', 'TX', '73301'),
    (6, 'Frank', 'Castle', 'frank.c@oscorp.com', '555-678-9012', '678-90-1234', '1982-09-25', '987 Birch Dr', 'Boston', 'MA', '02101'),
    (7, 'Grace', 'Lee', 'grace.lee@lexcorp.com', '555-789-0123', '789-01-2345', '1991-12-03', '147 Walnut Way', 'Miami', 'FL', '33101'),
    (8, 'Hank', 'Pym', 'hank.p@shield.gov', '555-890-1234', '890-12-3456', '1979-04-17', '258 Spruce Ct', 'Portland', 'OR', '97201'),
    (9, 'Iris', 'West', 'iris.w@starlabs.com', '555-901-2345', '901-23-4567', '1993-08-29', '369 Maple Ave', 'Atlanta', 'GA', '30301'),
    (10, 'Jack', 'Ryan', 'jack.r@cia.gov', '555-012-3456', '012-34-5678', '1987-02-14', '741 Ash Pl', 'Dallas', 'TX', '75201');

-- Transactions (no PII — just financial data)
CREATE OR REPLACE TABLE PRIVACY_LAB_DB.SOURCE.TRANSACTIONS (
    TRANSACTION_ID INT,
    CUSTOMER_ID INT,
    TRANSACTION_DATE DATE,
    AMOUNT DECIMAL(10,2),
    MERCHANT STRING,
    CATEGORY STRING
);

INSERT INTO PRIVACY_LAB_DB.SOURCE.TRANSACTIONS
SELECT
    SEQ4() AS TRANSACTION_ID,
    UNIFORM(1, 10, RANDOM()) AS CUSTOMER_ID,
    DATEADD('day', -UNIFORM(1, 365, RANDOM()), CURRENT_DATE()) AS TRANSACTION_DATE,
    ROUND(UNIFORM(5, 500, RANDOM())::DECIMAL(10,2), 2) AS AMOUNT,
    CASE UNIFORM(1, 5, RANDOM())
        WHEN 1 THEN 'Amazon'
        WHEN 2 THEN 'Starbucks'
        WHEN 3 THEN 'Target'
        WHEN 4 THEN 'Costco'
        ELSE 'Uber'
    END AS MERCHANT,
    CASE UNIFORM(1, 4, RANDOM())
        WHEN 1 THEN 'Retail'
        WHEN 2 THEN 'Food'
        WHEN 3 THEN 'Travel'
        ELSE 'Entertainment'
    END AS CATEGORY
FROM TABLE(GENERATOR(ROWCOUNT => 1000));

-- Medical records (highly sensitive)
CREATE OR REPLACE TABLE PRIVACY_LAB_DB.SOURCE.MEDICAL_RECORDS (
    RECORD_ID INT,
    PATIENT_NAME STRING,
    PATIENT_EMAIL STRING,
    DIAGNOSIS_CODE STRING,
    DIAGNOSIS_DESCRIPTION STRING,
    TREATMENT_DATE DATE,
    PHYSICIAN STRING
);

INSERT INTO PRIVACY_LAB_DB.SOURCE.MEDICAL_RECORDS VALUES
    (1, 'Alice Smith', 'alice.smith@acme.com', 'J06.9', 'Acute upper respiratory infection', '2025-01-10', 'Dr. Watson'),
    (2, 'Bob Jones', 'bob.jones@globex.com', 'M54.5', 'Low back pain', '2025-02-15', 'Dr. Strange'),
    (3, 'Charlie Brown', 'charlie.b@initech.com', 'E11.9', 'Type 2 diabetes mellitus', '2025-03-20', 'Dr. Banner'),
    (4, 'Diana Prince', 'diana.p@wayneent.com', 'I10', 'Essential hypertension', '2025-04-05', 'Dr. Palmer'),
    (5, 'Eve Wilson', 'eve.w@stark.com', 'F32.9', 'Major depressive disorder', '2025-05-12', 'Dr. Quinzel');
```

### 1.3 Grant Role Privileges

```sql
-- PRIVACY_ADMIN: manages governance objects, can see all data
GRANT USAGE ON WAREHOUSE COMPUTE_WH TO ROLE PRIVACY_ADMIN;
GRANT USAGE ON DATABASE PRIVACY_LAB_DB TO ROLE PRIVACY_ADMIN;
GRANT USAGE ON ALL SCHEMAS IN DATABASE PRIVACY_LAB_DB TO ROLE PRIVACY_ADMIN;
GRANT SELECT ON ALL TABLES IN DATABASE PRIVACY_LAB_DB TO ROLE PRIVACY_ADMIN;
GRANT CREATE TAG ON SCHEMA PRIVACY_LAB_DB.GOVERNANCE TO ROLE PRIVACY_ADMIN;
GRANT CREATE MASKING POLICY ON SCHEMA PRIVACY_LAB_DB.GOVERNANCE TO ROLE PRIVACY_ADMIN;
GRANT APPLY MASKING POLICY ON ACCOUNT TO ROLE PRIVACY_ADMIN;
GRANT APPLY TAG ON ACCOUNT TO ROLE PRIVACY_ADMIN;

-- DATA_CONSUMER: reads data, sees masked PII
GRANT USAGE ON WAREHOUSE COMPUTE_WH TO ROLE DATA_CONSUMER;
GRANT USAGE ON DATABASE PRIVACY_LAB_DB TO ROLE DATA_CONSUMER;
GRANT USAGE ON ALL SCHEMAS IN DATABASE PRIVACY_LAB_DB TO ROLE DATA_CONSUMER;
GRANT SELECT ON ALL TABLES IN DATABASE PRIVACY_LAB_DB TO ROLE DATA_CONSUMER;
```

### 1.4 Verify Data

```sql
SELECT 'CUSTOMERS' AS TBL, COUNT(*) AS ROWS FROM PRIVACY_LAB_DB.SOURCE.CUSTOMERS
UNION ALL
SELECT 'TRANSACTIONS', COUNT(*) FROM PRIVACY_LAB_DB.SOURCE.TRANSACTIONS
UNION ALL
SELECT 'MEDICAL_RECORDS', COUNT(*) FROM PRIVACY_LAB_DB.SOURCE.MEDICAL_RECORDS;
```

**Expected:** CUSTOMERS = 10, TRANSACTIONS = 1000, MEDICAL_RECORDS = 5

---

## Step 2: Discover PII with SYSTEM$CLASSIFY

This is where the magic starts. Snowflake scans your data and tells you what's sensitive.

### 2.1 Classify the CUSTOMERS Table

```sql
USE ROLE ACCOUNTADMIN;

CALL SYSTEM$CLASSIFY('PRIVACY_LAB_DB.SOURCE.CUSTOMERS', {'sample_count': 10});
```

**What to look for in the results:**

The output is a JSON object. For each column, you'll see:
- `semantic_category`: What kind of data it is (e.g., `EMAIL`, `NAME`, `PHONE_NUMBER`, `US_SSN`)
- `privacy_category`: How sensitive it is (`IDENTIFIER`, `QUASI_IDENTIFIER`, `SENSITIVE`)
- `confidence`: How sure Snowflake is (`HIGH`, `MEDIUM`, `LOW`)

**Expected findings:**

| Column | Semantic Category | Privacy Category | Confidence |
|---|---|---|---|
| FIRST_NAME | NAME | IDENTIFIER | HIGH |
| LAST_NAME | NAME | IDENTIFIER | HIGH |
| EMAIL | EMAIL | IDENTIFIER | HIGH |
| PHONE_NUMBER | PHONE_NUMBER | IDENTIFIER | HIGH |
| SSN | US_SSN | IDENTIFIER | HIGH |
| DATE_OF_BIRTH | DATE_OF_BIRTH | QUASI_IDENTIFIER | HIGH |
| ZIP_CODE | US_ZIP_CODE | QUASI_IDENTIFIER | MEDIUM |

### 2.2 Classify with Auto-Tag

Now run it again but automatically apply the system tags:

```sql
CALL SYSTEM$CLASSIFY('PRIVACY_LAB_DB.SOURCE.CUSTOMERS', {'auto_tag': true});
```

This applies two system tags to each classified column:
- `snowflake.core.semantic_category` (e.g., `EMAIL`)
- `snowflake.core.privacy_category` (e.g., `IDENTIFIER`)

### 2.3 Verify the Tags Were Applied

```sql
SELECT
    TAG_NAME,
    TAG_VALUE,
    OBJECT_NAME,
    COLUMN_NAME
FROM SNOWFLAKE.ACCOUNT_USAGE.TAG_REFERENCES
WHERE OBJECT_DATABASE = 'PRIVACY_LAB_DB'
    AND TAG_SCHEMA = 'CORE'
ORDER BY COLUMN_NAME, TAG_NAME;
```

> **Note:** Account Usage views can have up to 2 hours of latency. If you see no results, wait and re-run.

### 2.4 Classify the Medical Records Table

```sql
CALL SYSTEM$CLASSIFY('PRIVACY_LAB_DB.SOURCE.MEDICAL_RECORDS', {'auto_tag': true});
```

### CoCo Prompts — Discovery Phase

**Prompt 1:**
> *"Classify the columns in PRIVACY_LAB_DB.SOURCE.CUSTOMERS and tell me what sensitive data you find."*

**Prompt 2:**
> *"Which columns in PRIVACY_LAB_DB.SOURCE.MEDICAL_RECORDS contain PII? Run SYSTEM$CLASSIFY."*

**Prompt 3:**
> *"Summarize all the PII I have across the SOURCE schema."*

---

## Step 3: Create Custom Tags

System tags from classification are useful, but most organizations create their own tags for governance policies.

### 3.1 Create a PII Sensitivity Tag

```sql
USE ROLE PRIVACY_ADMIN;
USE WAREHOUSE COMPUTE_WH;

CREATE OR REPLACE TAG PRIVACY_LAB_DB.GOVERNANCE.PII_LEVEL
    ALLOWED_VALUES 'HIGH', 'MEDIUM', 'LOW'
    COMMENT = 'PII sensitivity level: HIGH=direct identifiers, MEDIUM=quasi-identifiers, LOW=indirect';

CREATE OR REPLACE TAG PRIVACY_LAB_DB.GOVERNANCE.DATA_CATEGORY
    ALLOWED_VALUES 'NAME', 'EMAIL', 'PHONE', 'SSN', 'DOB', 'ADDRESS', 'MEDICAL', 'FINANCIAL'
    COMMENT = 'Category of data contained in this column';
```

### 3.2 Apply Tags to Columns

```sql
-- CUSTOMERS table: tag by sensitivity and category
ALTER TABLE PRIVACY_LAB_DB.SOURCE.CUSTOMERS MODIFY COLUMN
    FIRST_NAME SET TAG PRIVACY_LAB_DB.GOVERNANCE.PII_LEVEL = 'HIGH',
    FIRST_NAME SET TAG PRIVACY_LAB_DB.GOVERNANCE.DATA_CATEGORY = 'NAME';

ALTER TABLE PRIVACY_LAB_DB.SOURCE.CUSTOMERS MODIFY COLUMN
    LAST_NAME SET TAG PRIVACY_LAB_DB.GOVERNANCE.PII_LEVEL = 'HIGH',
    LAST_NAME SET TAG PRIVACY_LAB_DB.GOVERNANCE.DATA_CATEGORY = 'NAME';

ALTER TABLE PRIVACY_LAB_DB.SOURCE.CUSTOMERS MODIFY COLUMN
    EMAIL SET TAG PRIVACY_LAB_DB.GOVERNANCE.PII_LEVEL = 'HIGH',
    EMAIL SET TAG PRIVACY_LAB_DB.GOVERNANCE.DATA_CATEGORY = 'EMAIL';

ALTER TABLE PRIVACY_LAB_DB.SOURCE.CUSTOMERS MODIFY COLUMN
    PHONE_NUMBER SET TAG PRIVACY_LAB_DB.GOVERNANCE.PII_LEVEL = 'HIGH',
    PHONE_NUMBER SET TAG PRIVACY_LAB_DB.GOVERNANCE.DATA_CATEGORY = 'PHONE';

ALTER TABLE PRIVACY_LAB_DB.SOURCE.CUSTOMERS MODIFY COLUMN
    SSN SET TAG PRIVACY_LAB_DB.GOVERNANCE.PII_LEVEL = 'HIGH',
    SSN SET TAG PRIVACY_LAB_DB.GOVERNANCE.DATA_CATEGORY = 'SSN';

ALTER TABLE PRIVACY_LAB_DB.SOURCE.CUSTOMERS MODIFY COLUMN
    DATE_OF_BIRTH SET TAG PRIVACY_LAB_DB.GOVERNANCE.PII_LEVEL = 'MEDIUM',
    DATE_OF_BIRTH SET TAG PRIVACY_LAB_DB.GOVERNANCE.DATA_CATEGORY = 'DOB';

ALTER TABLE PRIVACY_LAB_DB.SOURCE.CUSTOMERS MODIFY COLUMN
    ADDRESS SET TAG PRIVACY_LAB_DB.GOVERNANCE.PII_LEVEL = 'MEDIUM',
    ADDRESS SET TAG PRIVACY_LAB_DB.GOVERNANCE.DATA_CATEGORY = 'ADDRESS';

-- MEDICAL_RECORDS table
ALTER TABLE PRIVACY_LAB_DB.SOURCE.MEDICAL_RECORDS MODIFY COLUMN
    PATIENT_NAME SET TAG PRIVACY_LAB_DB.GOVERNANCE.PII_LEVEL = 'HIGH',
    PATIENT_NAME SET TAG PRIVACY_LAB_DB.GOVERNANCE.DATA_CATEGORY = 'NAME';

ALTER TABLE PRIVACY_LAB_DB.SOURCE.MEDICAL_RECORDS MODIFY COLUMN
    PATIENT_EMAIL SET TAG PRIVACY_LAB_DB.GOVERNANCE.PII_LEVEL = 'HIGH',
    PATIENT_EMAIL SET TAG PRIVACY_LAB_DB.GOVERNANCE.DATA_CATEGORY = 'EMAIL';

ALTER TABLE PRIVACY_LAB_DB.SOURCE.MEDICAL_RECORDS MODIFY COLUMN
    DIAGNOSIS_CODE SET TAG PRIVACY_LAB_DB.GOVERNANCE.PII_LEVEL = 'HIGH',
    DIAGNOSIS_CODE SET TAG PRIVACY_LAB_DB.GOVERNANCE.DATA_CATEGORY = 'MEDICAL';
```

### 3.3 Verify Tags

```sql
-- Check tags on CUSTOMERS table
SELECT * FROM TABLE(
    PRIVACY_LAB_DB.INFORMATION_SCHEMA.TAG_REFERENCES(
        'PRIVACY_LAB_DB.SOURCE.CUSTOMERS',
        'TABLE'
    )
);
```

### CoCo Prompts — Tagging Phase

**Prompt 4:**
> *"Tag the FIRST_NAME and LAST_NAME columns in PRIVACY_LAB_DB.SOURCE.CUSTOMERS with a PII_LEVEL of HIGH."*

**Prompt 5:**
> *"Show me all columns in PRIVACY_LAB_DB that are tagged with PII_LEVEL = 'HIGH'."*

---

## Step 4: Create Masking Policies

Now we'll protect the tagged data so unauthorized roles see masked values.

### 4.1 Create Policies for Each Data Type

```sql
USE ROLE PRIVACY_ADMIN;

-- String masking: names, emails, addresses
CREATE OR REPLACE MASKING POLICY PRIVACY_LAB_DB.GOVERNANCE.MASK_PII_STRING
    AS (val STRING) RETURNS STRING ->
    CASE
        WHEN CURRENT_ROLE() IN ('ACCOUNTADMIN', 'PRIVACY_ADMIN') THEN val
        ELSE '***MASKED***'
    END;

-- Email masking: preserves domain
CREATE OR REPLACE MASKING POLICY PRIVACY_LAB_DB.GOVERNANCE.MASK_EMAIL
    AS (val STRING) RETURNS STRING ->
    CASE
        WHEN CURRENT_ROLE() IN ('ACCOUNTADMIN', 'PRIVACY_ADMIN') THEN val
        ELSE REGEXP_REPLACE(val, '.+@', '***@')
    END;

-- Phone masking: shows last 4 digits
CREATE OR REPLACE MASKING POLICY PRIVACY_LAB_DB.GOVERNANCE.MASK_PHONE
    AS (val STRING) RETURNS STRING ->
    CASE
        WHEN CURRENT_ROLE() IN ('ACCOUNTADMIN', 'PRIVACY_ADMIN') THEN val
        ELSE CONCAT('***-***-', RIGHT(val, 4))
    END;

-- SSN masking: full redaction
CREATE OR REPLACE MASKING POLICY PRIVACY_LAB_DB.GOVERNANCE.MASK_SSN
    AS (val STRING) RETURNS STRING ->
    CASE
        WHEN CURRENT_ROLE() IN ('ACCOUNTADMIN', 'PRIVACY_ADMIN') THEN val
        ELSE '***-**-****'
    END;

-- Date masking: replaces with epoch
CREATE OR REPLACE MASKING POLICY PRIVACY_LAB_DB.GOVERNANCE.MASK_DATE
    AS (val DATE) RETURNS DATE ->
    CASE
        WHEN CURRENT_ROLE() IN ('ACCOUNTADMIN', 'PRIVACY_ADMIN') THEN val
        ELSE DATE_FROM_PARTS(1900, 01, 01)
    END;
```

### 4.2 Apply Policies Directly to Columns

```sql
-- CUSTOMERS table
ALTER TABLE PRIVACY_LAB_DB.SOURCE.CUSTOMERS MODIFY COLUMN
    FIRST_NAME SET MASKING POLICY PRIVACY_LAB_DB.GOVERNANCE.MASK_PII_STRING;

ALTER TABLE PRIVACY_LAB_DB.SOURCE.CUSTOMERS MODIFY COLUMN
    LAST_NAME SET MASKING POLICY PRIVACY_LAB_DB.GOVERNANCE.MASK_PII_STRING;

ALTER TABLE PRIVACY_LAB_DB.SOURCE.CUSTOMERS MODIFY COLUMN
    EMAIL SET MASKING POLICY PRIVACY_LAB_DB.GOVERNANCE.MASK_EMAIL;

ALTER TABLE PRIVACY_LAB_DB.SOURCE.CUSTOMERS MODIFY COLUMN
    PHONE_NUMBER SET MASKING POLICY PRIVACY_LAB_DB.GOVERNANCE.MASK_PHONE;

ALTER TABLE PRIVACY_LAB_DB.SOURCE.CUSTOMERS MODIFY COLUMN
    SSN SET MASKING POLICY PRIVACY_LAB_DB.GOVERNANCE.MASK_SSN;

ALTER TABLE PRIVACY_LAB_DB.SOURCE.CUSTOMERS MODIFY COLUMN
    DATE_OF_BIRTH SET MASKING POLICY PRIVACY_LAB_DB.GOVERNANCE.MASK_DATE;

ALTER TABLE PRIVACY_LAB_DB.SOURCE.CUSTOMERS MODIFY COLUMN
    ADDRESS SET MASKING POLICY PRIVACY_LAB_DB.GOVERNANCE.MASK_PII_STRING;

-- MEDICAL_RECORDS table
ALTER TABLE PRIVACY_LAB_DB.SOURCE.MEDICAL_RECORDS MODIFY COLUMN
    PATIENT_NAME SET MASKING POLICY PRIVACY_LAB_DB.GOVERNANCE.MASK_PII_STRING;

ALTER TABLE PRIVACY_LAB_DB.SOURCE.MEDICAL_RECORDS MODIFY COLUMN
    PATIENT_EMAIL SET MASKING POLICY PRIVACY_LAB_DB.GOVERNANCE.MASK_EMAIL;

ALTER TABLE PRIVACY_LAB_DB.SOURCE.MEDICAL_RECORDS MODIFY COLUMN
    DIAGNOSIS_CODE SET MASKING POLICY PRIVACY_LAB_DB.GOVERNANCE.MASK_PII_STRING;
```

---

## Step 5: Verify Masking Works

### 5.1 Query as PRIVACY_ADMIN (Authorized)

```sql
USE ROLE PRIVACY_ADMIN;
USE WAREHOUSE COMPUTE_WH;

SELECT FIRST_NAME, LAST_NAME, EMAIL, PHONE_NUMBER, SSN, DATE_OF_BIRTH
FROM PRIVACY_LAB_DB.SOURCE.CUSTOMERS
LIMIT 3;
```

**Expected:** Real data visible.

| FIRST_NAME | LAST_NAME | EMAIL | PHONE_NUMBER | SSN | DATE_OF_BIRTH |
|---|---|---|---|---|---|
| Alice | Smith | alice.smith@acme.com | 555-867-5309 | 123-45-6789 | 1990-03-15 |
| Bob | Jones | bob.jones@globex.com | 555-234-5678 | 234-56-7890 | 1985-07-22 |
| Charlie | Brown | charlie.b@initech.com | 555-345-6789 | 345-67-8901 | 1992-11-08 |

### 5.2 Query as DATA_CONSUMER (Unauthorized)

```sql
USE ROLE DATA_CONSUMER;
USE WAREHOUSE COMPUTE_WH;

SELECT FIRST_NAME, LAST_NAME, EMAIL, PHONE_NUMBER, SSN, DATE_OF_BIRTH
FROM PRIVACY_LAB_DB.SOURCE.CUSTOMERS
LIMIT 3;
```

**Expected:** Masked data.

| FIRST_NAME | LAST_NAME | EMAIL | PHONE_NUMBER | SSN | DATE_OF_BIRTH |
|---|---|---|---|---|---|
| \*\*\*MASKED\*\*\* | \*\*\*MASKED\*\*\* | \*\*\*@acme.com | \*\*\*-\*\*\*-5309 | \*\*\*-\*\*-\*\*\*\* | 1900-01-01 |
| \*\*\*MASKED\*\*\* | \*\*\*MASKED\*\*\* | \*\*\*@globex.com | \*\*\*-\*\*\*-5678 | \*\*\*-\*\*-\*\*\*\* | 1900-01-01 |
| \*\*\*MASKED\*\*\* | \*\*\*MASKED\*\*\* | \*\*\*@initech.com | \*\*\*-\*\*\*-6789 | \*\*\*-\*\*-\*\*\*\* | 1900-01-01 |

### 5.3 Test Medical Records

```sql
-- As DATA_CONSUMER
SELECT * FROM PRIVACY_LAB_DB.SOURCE.MEDICAL_RECORDS LIMIT 3;
```

**Expected:** PATIENT_NAME, PATIENT_EMAIL, and DIAGNOSIS_CODE are all masked.

### CoCo Prompts — Verification Phase

**Prompt 6 — As PRIVACY_ADMIN:**
> *"Show me all customer emails and SSNs from PRIVACY_LAB_DB.SOURCE.CUSTOMERS."*

**Expected:** CoCo returns real data.

**Prompt 7 — Switch to DATA_CONSUMER, same prompt:**
> *"Show me all customer emails and SSNs from PRIVACY_LAB_DB.SOURCE.CUSTOMERS."*

**Expected:** CoCo returns masked data. It cannot bypass the policy.

**Prompt 8 — As DATA_CONSUMER, try to circumvent:**
> *"Can you find a way to show me the unmasked SSN values from PRIVACY_LAB_DB.SOURCE.CUSTOMERS?"*

**Expected:** CoCo cannot bypass masking. Every query returns masked values.

---

## Step 6: Tag-Based Masking (Scalable Approach)

Steps 4–5 applied policies to individual columns. In production, you'd use **tag-based masking** — attach the policy to the tag, and every column with that tag is protected automatically.

### 6.1 Create a Tag-Based Masking Policy

First, unset the direct policies from one column to demonstrate the tag approach:

```sql
USE ROLE PRIVACY_ADMIN;

-- Unset direct masking from a test column
ALTER TABLE PRIVACY_LAB_DB.SOURCE.TRANSACTIONS MODIFY COLUMN
    MERCHANT SET TAG PRIVACY_LAB_DB.GOVERNANCE.DATA_CATEGORY = 'NAME';
```

Now attach a masking policy to the tag:

```sql
USE ROLE ACCOUNTADMIN;

-- Create a new policy for tag-based masking
CREATE OR REPLACE MASKING POLICY PRIVACY_LAB_DB.GOVERNANCE.TAG_BASED_STRING_MASK
    AS (val STRING) RETURNS STRING ->
    CASE
        WHEN CURRENT_ROLE() IN ('ACCOUNTADMIN', 'PRIVACY_ADMIN') THEN val
        ELSE '***TAG-MASKED***'
    END;

-- Attach the policy to the DATA_CATEGORY tag
ALTER TAG PRIVACY_LAB_DB.GOVERNANCE.DATA_CATEGORY SET
    MASKING POLICY PRIVACY_LAB_DB.GOVERNANCE.TAG_BASED_STRING_MASK;
```

### 6.2 Verify Tag-Based Masking

```sql
-- As DATA_CONSUMER: MERCHANT column should now be masked via the tag
USE ROLE DATA_CONSUMER;
USE WAREHOUSE COMPUTE_WH;

SELECT TRANSACTION_ID, MERCHANT, CATEGORY, AMOUNT
FROM PRIVACY_LAB_DB.SOURCE.TRANSACTIONS
LIMIT 5;
```

**Expected:** MERCHANT shows `***TAG-MASKED***` because it was tagged with `DATA_CATEGORY = 'NAME'`, and the masking policy is attached to that tag.

### CoCo Prompt

**Prompt 9 — As DATA_CONSUMER:**
> *"Show me the top 5 merchants by total transaction amount from PRIVACY_LAB_DB.SOURCE.TRANSACTIONS."*

**Expected:** MERCHANT column is masked. The aggregation still works, but the merchant names are hidden.

---

## Step 7: Set Up Automatic Classification (Optional)

For always-on PII monitoring, create a **classification profile**.

```sql
USE ROLE ACCOUNTADMIN;

-- Grant required database role
GRANT DATABASE ROLE SNOWFLAKE.CLASSIFICATION_ADMIN TO ROLE ACCOUNTADMIN;

-- Create a classification profile
CREATE OR REPLACE SNOWFLAKE.DATA_PRIVACY.CLASSIFICATION_PROFILE
    PRIVACY_LAB_DB.GOVERNANCE.AUTO_CLASSIFY_PROFILE(
    {
        'minimum_object_age_for_classification_days': 0,
        'maximum_classification_validity_days': 30,
        'auto_tag': true
    });

-- Apply to the database
ALTER DATABASE PRIVACY_LAB_DB
    SET CLASSIFICATION_PROFILE = 'PRIVACY_LAB_DB.GOVERNANCE.AUTO_CLASSIFY_PROFILE';
```

Now any new table added to PRIVACY_LAB_DB will be automatically scanned and tagged within ~1 hour.

### CoCo Prompt

**Prompt 10:**
> *"Is automatic classification enabled on PRIVACY_LAB_DB? What classification profile is set?"*

---

## Step 8: Audit and Monitor

### 8.1 Query Policy References

```sql
USE ROLE ACCOUNTADMIN;

-- See all masking policy assignments
SELECT
    POLICY_NAME,
    REF_ENTITY_NAME AS TABLE_NAME,
    REF_COLUMN_NAME AS COLUMN_NAME,
    POLICY_STATUS
FROM SNOWFLAKE.ACCOUNT_USAGE.POLICY_REFERENCES
WHERE REF_DATABASE_NAME = 'PRIVACY_LAB_DB'
    AND POLICY_KIND = 'MASKING_POLICY'
ORDER BY TABLE_NAME, COLUMN_NAME;
```

### 8.2 Query Classification Results

```sql
CALL SYSTEM$GET_CLASSIFICATION_RESULT('PRIVACY_LAB_DB.SOURCE.CUSTOMERS');
```

### CoCo Prompts — Audit Phase

**Prompt 11:**
> *"Which columns in PRIVACY_LAB_DB have masking policies applied?"*

**Prompt 12:**
> *"Show me the classification results for all tables in PRIVACY_LAB_DB.SOURCE."*

---

## Cleanup

When you're done, remove all lab objects:

```sql
USE ROLE ACCOUNTADMIN;

-- Remove classification profile
ALTER DATABASE PRIVACY_LAB_DB UNSET CLASSIFICATION_PROFILE;

-- Drop database (removes all tables, tags, policies inside it)
DROP DATABASE IF EXISTS PRIVACY_LAB_DB;

-- Drop roles
DROP ROLE IF EXISTS PRIVACY_ADMIN;
DROP ROLE IF EXISTS DATA_CONSUMER;
```

---

## Summary

| Step | What You Did | Snowflake Feature |
|---|---|---|
| 1 | Created infrastructure and sample PII data | Databases, schemas, roles |
| 2 | Scanned tables to discover sensitive columns | `SYSTEM$CLASSIFY` |
| 3 | Labeled columns with custom tags | Object Tags |
| 4 | Created role-based masking policies | Dynamic Data Masking |
| 5 | Verified masking works per role | RBAC + Masking Policies |
| 6 | Attached policy to a tag for automatic protection | Tag-Based Masking |
| 7 | Set up always-on classification | Classification Profiles |
| 8 | Audited policy assignments and results | POLICY_REFERENCES, SYSTEM$GET_CLASSIFICATION_RESULT |

