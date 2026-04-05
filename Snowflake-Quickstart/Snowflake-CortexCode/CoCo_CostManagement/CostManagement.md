# Quickstart: Cortex Code (CoCo) Cost Management

**Duration:** 45–60 minutes
**Skill Level:** Beginner-friendly (no prior Snowflake cost management experience required)
**What you'll build:** A complete CoCo cost management framework — monitoring dashboards, per-user credit limits, account budgets with email alerts, custom Snowflake Alerts, and an audit system to track who's spending what.

---

## What You Will Learn

- How CoCo billing works (tokens → credits → dollars)
- How to monitor CoCo usage across Snowsight and CLI
- How to identify top spenders and usage trends
- How to set daily credit limits that hard-block users
- How to set up account budgets with email notifications
- How to create custom Snowflake Alerts for granular thresholds
- How to audit and verify all cost controls
- How to clean up everything at the end

---

## Before You Start: Key Concepts

If you're new to Snowflake cost management, here are the terms used throughout this lab:

| Term | What It Means | Analogy |
|---|---|---|
| **Token** | A unit of text (~4 characters) that CoCo processes. Both your prompt (input) and CoCo's response (output) consume tokens | Like characters in a text message — longer messages cost more |
| **Credit** | Snowflake's billing unit. CoCo converts tokens into credits based on a rate table | Like kilowatt-hours on an electricity bill |
| **Rolling 24-hour window** | Credit limits don't reset at midnight — they track a sliding window of the last 24 hours | Like a speed camera that checks your average speed over the last hour, not just right now |
| **Account Budget** | A monthly spending limit for the entire account with email alerts when projected spending exceeds it | Like a monthly mobile data plan that warns you at 80% |
| **Snowflake Alert** | A scheduled SQL condition check that triggers an action (like sending an email) when a threshold is crossed | Like a custom alarm you set on your bank account |
| **Notification Integration** | A Snowflake object that connects to an email service for sending notifications | Like configuring the "From" address on an email system |
| **ACCOUNT_USAGE** | A special Snowflake database with views that track everything happening in your account (queries, logins, credit usage) | Like the activity log on your bank statement |
| **Serverless** | CoCo runs on Snowflake-managed compute — you don't need a warehouse for CoCo's AI processing (but CoCo uses your warehouse when it runs SQL) | Like a cloud app — you don't manage the server, but you still pay for usage |

---

## Prerequisites

### 1. ACCOUNTADMIN Role

Cost management operations require ACCOUNTADMIN. Check yours:

```sql
SELECT CURRENT_ROLE();
-- Should return: ACCOUNTADMIN
-- If not, run: USE ROLE ACCOUNTADMIN;
```

### 2. A Warehouse for Running Queries

This lab runs monitoring queries that need a warehouse:

```sql
USE ROLE ACCOUNTADMIN;
USE WAREHOUSE COMPUTE_WH;
-- If you don't have COMPUTE_WH, use any available warehouse
```

### 3. Verified Email Address (for Alert Steps)

Steps 6 and 7 send email notifications. Your Snowflake user's email must be verified:
1. In Snowsight, click your **username** (bottom-left) → **My profile**
2. Check that your email is listed and verified
3. If not verified, click **Verify** and follow the email confirmation

---

## How CoCo Billing Works

Before diving into the lab, let's understand the billing flow:

```
┌──────────────────────────────────────────────────────────────────────┐
│                     CoCo Billing Flow                                │
├──────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  1. You type a prompt ──→ Input tokens consumed                      │
│  2. CoCo thinks & plans ──→ Internal tokens consumed                 │
│  3. CoCo generates response ──→ Output tokens consumed               │
│  4. CoCo runs SQL on your warehouse ──→ Warehouse credits consumed   │
│                                                                      │
│  Token credits (steps 1-3): Billed as serverless CoCo usage          │
│  Warehouse credits (step 4): Billed as normal warehouse compute      │
│                                                                      │
│  Two separate bills. Two separate monitoring views.                  │
│                                                                      │
└──────────────────────────────────────────────────────────────────────┘
```

**Important distinction:**
- **CoCo token credits** = The AI processing (what this lab monitors)
- **Warehouse credits** = The SQL execution CoCo triggers (monitored separately via standard warehouse monitoring)

---

## Step 1: Understand the Usage History Views

CoCo has **two separate usage history views** — one for each surface:

| View | What It Tracks |
|---|---|
| `SNOWFLAKE.ACCOUNT_USAGE.CORTEX_CODE_SNOWSIGHT_USAGE_HISTORY` | CoCo usage in the Snowsight web interface |
| `SNOWFLAKE.ACCOUNT_USAGE.CORTEX_CODE_CLI_USAGE_HISTORY` | CoCo usage via the CLI tool |

### 1.1 Explore the Snowsight Usage View Schema

**What this does:** Shows you every column available in the usage view so you understand what data you're working with.

```sql
USE ROLE ACCOUNTADMIN;
USE WAREHOUSE COMPUTE_WH;

DESCRIBE VIEW SNOWFLAKE.ACCOUNT_USAGE.CORTEX_CODE_SNOWSIGHT_USAGE_HISTORY;
```

**Expected output:**

| Column | Type | What It Contains |
|---|---|---|
| `USER_ID` | NUMBER | Unique ID of the user who made the request |
| `USER_TAGS` | ARRAY | Tags associated with the user (for cost allocation) |
| `REQUEST_ID` | VARCHAR | Unique ID for each CoCo request |
| `PARENT_REQUEST_ID` | VARCHAR | Links child requests to a parent (for multi-step agentic flows) |
| `USAGE_TIME` | TIMESTAMP_TZ | When the usage was recorded |
| `TOKEN_CREDITS` | NUMBER | Credits consumed for this request |
| `TOKENS` | NUMBER | Total tokens processed (input + output) |
| `TOKENS_GRANULAR` | OBJECT | Breakdown by model: input tokens, cache read/write, output tokens |
| `CREDITS_GRANULAR` | OBJECT | Breakdown by model: credit cost for each token type |

**What's NOT in this view:** Prompt text, response text, SQL executed, or any conversation content. Usage views contain **metadata only**.

### 1.2 Explore the CLI Usage View Schema

```sql
DESCRIBE VIEW SNOWFLAKE.ACCOUNT_USAGE.CORTEX_CODE_CLI_USAGE_HISTORY;
```

**Expected output:** Identical columns as the Snowsight view. The only difference is which surface the usage came from.

### 1.3 Check Your Raw Data

**What this does:** Pulls the most recent 10 CoCo Snowsight requests so you can see what the data actually looks like.

```sql
SELECT *
FROM SNOWFLAKE.ACCOUNT_USAGE.CORTEX_CODE_SNOWSIGHT_USAGE_HISTORY
ORDER BY USAGE_TIME DESC
LIMIT 10;
```

**What to look for:**
- Are there rows? (If not, CoCo hasn't been used yet or data hasn't populated — ACCOUNT_USAGE views have **45 minutes to 2 hours of lag**)
- What do the `TOKENS_GRANULAR` and `CREDITS_GRANULAR` objects look like? (They show per-model breakdowns)

---

## Step 2: Monitor Daily CoCo Credit Consumption

### Use Case: "How many CoCo credits is my account burning per day?"

This is the most fundamental monitoring query. Run it daily or schedule it.

### 2.1 Daily Snowsight Credits (Current Month)

**What this does:** Aggregates token credits by day for the current calendar month, with an estimated dollar cost.

```sql
SELECT
    DATE(USAGE_TIME) AS usage_date,
    ROUND(SUM(TOKEN_CREDITS), 4) AS daily_credits,
    SUM(TOKENS) AS daily_tokens,
    COUNT(*) AS request_count,
    ROUND(SUM(TOKEN_CREDITS) * 3.00, 2) AS est_daily_cost_usd
FROM SNOWFLAKE.ACCOUNT_USAGE.CORTEX_CODE_SNOWSIGHT_USAGE_HISTORY
WHERE USAGE_TIME >= DATE_TRUNC('month', CURRENT_DATE())
GROUP BY DATE(USAGE_TIME)
ORDER BY usage_date DESC;
```

**How to read the results:**

| Column | What It Tells You |
|---|---|
| `usage_date` | Which day |
| `daily_credits` | Total CoCo credits consumed that day |
| `daily_tokens` | Total tokens processed (input + output) |
| `request_count` | How many CoCo prompts were sent |
| `est_daily_cost_usd` | Estimated dollar cost (assumes $3/credit — **check your contract** for actual rate) |

**Note on the $3/credit estimate:** Snowflake credit pricing varies by account type and contract. The `* 3.00` is a rough estimate. Replace with your actual $/credit rate from your Snowflake contract.

### 2.2 Daily CLI Credits (Current Month)

**What this does:** Same as above but for CLI usage.

```sql
SELECT
    DATE(USAGE_TIME) AS usage_date,
    ROUND(SUM(TOKEN_CREDITS), 4) AS daily_credits,
    SUM(TOKENS) AS daily_tokens,
    COUNT(*) AS request_count
FROM SNOWFLAKE.ACCOUNT_USAGE.CORTEX_CODE_CLI_USAGE_HISTORY
WHERE USAGE_TIME >= DATE_TRUNC('month', CURRENT_DATE())
GROUP BY DATE(USAGE_TIME)
ORDER BY usage_date DESC;
```

### 2.3 Combined Snowsight + CLI Daily View

**Use case:** "I want a single view of ALL CoCo usage regardless of surface."

```sql
SELECT
    DATE(USAGE_TIME) AS usage_date,
    'Snowsight' AS surface,
    ROUND(SUM(TOKEN_CREDITS), 4) AS daily_credits,
    SUM(TOKENS) AS daily_tokens,
    COUNT(*) AS request_count
FROM SNOWFLAKE.ACCOUNT_USAGE.CORTEX_CODE_SNOWSIGHT_USAGE_HISTORY
WHERE USAGE_TIME >= DATE_TRUNC('month', CURRENT_DATE())
GROUP BY DATE(USAGE_TIME)

UNION ALL

SELECT
    DATE(USAGE_TIME),
    'CLI',
    ROUND(SUM(TOKEN_CREDITS), 4),
    SUM(TOKENS),
    COUNT(*)
FROM SNOWFLAKE.ACCOUNT_USAGE.CORTEX_CODE_CLI_USAGE_HISTORY
WHERE USAGE_TIME >= DATE_TRUNC('month', CURRENT_DATE())
GROUP BY DATE(USAGE_TIME)

ORDER BY usage_date DESC, surface;
```

**What to look for:** Which surface consumes more — Snowsight or CLI? This helps you decide where to set tighter limits.

---

## Step 3: Identify Top Spenders

### Use Case: "Which users are consuming the most CoCo credits?"

This is essential for chargebacks, identifying power users, and deciding per-user limits.

### 3.1 Top Spenders by User (Last 30 Days)

**What this does:** Joins usage history with the USERS view to get actual usernames (since usage history only has USER_ID).

```sql
SELECT
    us.NAME AS user_name,
    ROUND(SUM(u.TOKEN_CREDITS), 4) AS total_credits,
    SUM(u.TOKENS) AS total_tokens,
    COUNT(*) AS request_count,
    ROUND(AVG(u.TOKEN_CREDITS), 6) AS avg_credits_per_request,
    MIN(u.USAGE_TIME)::DATE AS first_usage,
    MAX(u.USAGE_TIME)::DATE AS last_usage
FROM SNOWFLAKE.ACCOUNT_USAGE.CORTEX_CODE_SNOWSIGHT_USAGE_HISTORY u
LEFT JOIN SNOWFLAKE.ACCOUNT_USAGE.USERS us ON u.USER_ID = us.USER_ID
WHERE u.USAGE_TIME >= DATEADD('day', -30, CURRENT_TIMESTAMP())
GROUP BY us.NAME
ORDER BY total_credits DESC;
```

**How to read the results:**

| Column | What It Tells You |
|---|---|
| `user_name` | Who's spending |
| `total_credits` | Total credits consumed in 30 days |
| `request_count` | How many prompts they sent |
| `avg_credits_per_request` | Average cost per prompt — high averages suggest complex/long conversations |
| `first_usage` / `last_usage` | Activity window — are they daily users or one-time experimenters? |

### 3.2 Daily Usage by User (Last 7 Days)

**Use case:** "I want to see the day-by-day pattern for each user — who had a spike?"

```sql
SELECT
    DATE(u.USAGE_TIME) AS usage_date,
    us.NAME AS user_name,
    ROUND(SUM(u.TOKEN_CREDITS), 4) AS daily_credits,
    SUM(u.TOKENS) AS daily_tokens,
    COUNT(*) AS request_count
FROM SNOWFLAKE.ACCOUNT_USAGE.CORTEX_CODE_SNOWSIGHT_USAGE_HISTORY u
LEFT JOIN SNOWFLAKE.ACCOUNT_USAGE.USERS us ON u.USER_ID = us.USER_ID
WHERE u.USAGE_TIME >= DATEADD('day', -7, CURRENT_TIMESTAMP())
GROUP BY DATE(u.USAGE_TIME), us.NAME
ORDER BY usage_date DESC, daily_credits DESC;
```

### 3.3 Granular Token Breakdown (Advanced)

**Use case:** "I want to see which AI model is consuming the most credits and the input/output token split."

```sql
SELECT
    us.NAME AS user_name,
    DATE(u.USAGE_TIME) AS usage_date,
    u.TOKEN_CREDITS,
    u.TOKENS,
    u.TOKENS_GRANULAR,
    u.CREDITS_GRANULAR
FROM SNOWFLAKE.ACCOUNT_USAGE.CORTEX_CODE_SNOWSIGHT_USAGE_HISTORY u
LEFT JOIN SNOWFLAKE.ACCOUNT_USAGE.USERS us ON u.USER_ID = us.USER_ID
WHERE u.USAGE_TIME >= DATEADD('day', -1, CURRENT_TIMESTAMP())
ORDER BY u.USAGE_TIME DESC
LIMIT 20;
```

**What to look for in `TOKENS_GRANULAR`:** This is a JSON object like:
```json
{
  "claude-opus-4-6": {
    "input": 50000,
    "output": 2000,
    "cache_read_input": 45000,
    "cache_write_input": 5000
  }
}
```

- **input** = tokens from your prompt + context
- **output** = tokens in CoCo's response
- **cache_read_input** = tokens served from cache (cheaper)
- **cache_write_input** = tokens written to cache

If `cache_read_input` is high relative to `input`, caching is working well and reducing costs.

---

## Step 4: Set Daily Credit Limits (Hard Blocks)

### Use Case: "I want to prevent any single user from burning more than X credits per day on CoCo."

This is the **most important cost control**. Unlike budgets (which only alert), daily limits **actually block access**.

### 4.1 Understand the Parameters

| Parameter | Controls |
|---|---|
| `CORTEX_CODE_SNOWSIGHT_DAILY_EST_CREDIT_LIMIT_PER_USER` | CoCo in Snowsight |
| `CORTEX_CODE_CLI_DAILY_EST_CREDIT_LIMIT_PER_USER` | CoCo CLI |

| Value | What Happens |
|---|---|
| **-1** (default) | No limit — unlimited access |
| **0** | CoCo is completely blocked for the user |
| **Positive number** | CoCo is blocked when the user's rolling 24-hour estimated credits exceed this value |

### 4.2 Check Current Account-Level Settings

**What this does:** Shows whether any account-level limits are currently set.

```sql
SHOW PARAMETERS LIKE 'CORTEX_CODE_SNOWSIGHT_DAILY_EST_CREDIT_LIMIT_PER_USER' IN ACCOUNT;
```

```sql
SHOW PARAMETERS LIKE 'CORTEX_CODE_CLI_DAILY_EST_CREDIT_LIMIT_PER_USER' IN ACCOUNT;
```

**Expected output:** If never set, the `value` column shows `-1` (unlimited) and `level` shows `default`.

### 4.3 Set Account-Level Limits (All Users)

**What this does:** Sets a default daily credit limit that applies to **every user** in the account, unless overridden per-user.

```sql
-- Every user gets max 5 CoCo Snowsight credits per rolling 24 hours
ALTER ACCOUNT SET CORTEX_CODE_SNOWSIGHT_DAILY_EST_CREDIT_LIMIT_PER_USER = 5;

-- Every user gets max 5 CoCo CLI credits per rolling 24 hours
ALTER ACCOUNT SET CORTEX_CODE_CLI_DAILY_EST_CREDIT_LIMIT_PER_USER = 5;
```

### 4.4 Verify the Account-Level Limits Were Set

```sql
SHOW PARAMETERS LIKE 'CORTEX_CODE_%_DAILY_EST_CREDIT_LIMIT_PER_USER' IN ACCOUNT;
```

**Expected output:** Both parameters should show `value = 5` and `level = ACCOUNT`.

### 4.5 Set Per-User Overrides

**Use case:** "Some users need higher limits (power users), some need lower limits (interns), and some should be blocked entirely."

```sql
-- Power user: higher limit than the account default
-- (Replace POWER_USER with actual username)
-- ALTER USER POWER_USER SET CORTEX_CODE_SNOWSIGHT_DAILY_EST_CREDIT_LIMIT_PER_USER = 20;

-- Restricted user: blocked entirely from CoCo Snowsight
-- ALTER USER RESTRICTED_USER SET CORTEX_CODE_SNOWSIGHT_DAILY_EST_CREDIT_LIMIT_PER_USER = 0;

-- Intern: low limit, CLI blocked
-- ALTER USER INTERN_USER SET CORTEX_CODE_SNOWSIGHT_DAILY_EST_CREDIT_LIMIT_PER_USER = 2;
-- ALTER USER INTERN_USER SET CORTEX_CODE_CLI_DAILY_EST_CREDIT_LIMIT_PER_USER = 0;
```

**Note:** Uncomment and replace usernames to apply. These are commented out so you don't accidentally block real users.

### 4.6 Verify Per-User Settings

**What this does:** Checks the limit set for a specific user. The `level` column tells you if it's a user-level override or account default.

```sql
-- Replace with the actual username you want to check
SHOW PARAMETERS LIKE 'CORTEX_CODE_SNOWSIGHT_DAILY_EST_CREDIT_LIMIT_PER_USER' IN USER RAHULDEMOAPR2026;
```

**How to read the results:**

| `level` value | What It Means |
|---|---|
| `DEFAULT` | No limit set anywhere — unlimited (-1) |
| `ACCOUNT` | Using the account-level setting (from Step 4.3) |
| `USER` | A per-user override is set (from Step 4.5) |

### 4.7 Audit All Users with Custom Limits

**Use case:** "Show me every user who has a per-user override — I want to know who has special treatment."

```sql
EXECUTE IMMEDIATE $$
DECLARE
  current_user STRING;
  rs_users RESULTSET;
  res RESULTSET;
BEGIN
  CREATE OR REPLACE TEMPORARY TABLE _coco_limit_overrides (
    user_name STRING, 
    surface STRING, 
    param_value STRING
  );
  
  SHOW USERS;
  rs_users := (SELECT "name" FROM TABLE(RESULT_SCAN(LAST_QUERY_ID())));
  
  FOR record IN rs_users DO
    current_user := record."name";
    
    -- Check Snowsight limit
    EXECUTE IMMEDIATE
      'SHOW PARAMETERS LIKE ''CORTEX_CODE_SNOWSIGHT_DAILY_EST_CREDIT_LIMIT_PER_USER'' IN USER "' 
      || :current_user || '"';
    INSERT INTO _coco_limit_overrides (user_name, surface, param_value)
      SELECT :current_user, 'Snowsight', "value"
      FROM TABLE(RESULT_SCAN(LAST_QUERY_ID()))
      WHERE "level" = 'USER';
      
    -- Check CLI limit
    EXECUTE IMMEDIATE
      'SHOW PARAMETERS LIKE ''CORTEX_CODE_CLI_DAILY_EST_CREDIT_LIMIT_PER_USER'' IN USER "' 
      || :current_user || '"';
    INSERT INTO _coco_limit_overrides (user_name, surface, param_value)
      SELECT :current_user, 'CLI', "value"
      FROM TABLE(RESULT_SCAN(LAST_QUERY_ID()))
      WHERE "level" = 'USER';
  END FOR;
  
  res := (SELECT * FROM _coco_limit_overrides ORDER BY user_name, surface);
  RETURN TABLE(res);
END;
$$;
```

**Expected output:** A table of users with per-user overrides. If empty, no per-user overrides exist — everyone uses the account default.

### 4.8 Test the Blocking Behavior (Optional)

**WARNING:** This will temporarily block YOUR CoCo access. Only do this if you want to see the block in action.

```sql
-- Block yourself (replace with your username)
-- ALTER USER RAHULDEMOAPR2026 SET CORTEX_CODE_SNOWSIGHT_DAILY_EST_CREDIT_LIMIT_PER_USER = 0;
```

After running this, open CoCo and type any prompt. You should see an error: *"Your daily credit limit has been reached."*

**To restore access immediately:**

```sql
-- Unblock yourself
-- ALTER USER RAHULDEMOAPR2026 UNSET CORTEX_CODE_SNOWSIGHT_DAILY_EST_CREDIT_LIMIT_PER_USER;
```

### 4.9 Remove All Credit Limits

**What this does:** Resets everything back to unlimited (default -1).

```sql
-- Remove account-level limits
ALTER ACCOUNT UNSET CORTEX_CODE_SNOWSIGHT_DAILY_EST_CREDIT_LIMIT_PER_USER;
ALTER ACCOUNT UNSET CORTEX_CODE_CLI_DAILY_EST_CREDIT_LIMIT_PER_USER;

-- Remove per-user overrides (replace with actual usernames)
-- ALTER USER <username> UNSET CORTEX_CODE_SNOWSIGHT_DAILY_EST_CREDIT_LIMIT_PER_USER;
-- ALTER USER <username> UNSET CORTEX_CODE_CLI_DAILY_EST_CREDIT_LIMIT_PER_USER;
```

---

## Step 5: Set Up Account Budget with Email Notifications

### Use Case: "I want a monthly spending limit for the entire account, with email alerts when we're on track to exceed it."

Account budgets monitor **all** credit usage in the account (not just CoCo). They alert but do NOT block.

### 5.1 Activate the Account Budget

**What this does:** Turns on Snowflake's built-in budget tracking for the entire account. Historical data for the current month is backfilled automatically.

```sql
CALL SNOWFLAKE.LOCAL.ACCOUNT_ROOT_BUDGET!ACTIVATE();
```

**Expected output:** `Budget ACCOUNT_ROOT_BUDGET activated successfully.`

### 5.2 Set a Monthly Spending Limit

**What this does:** Sets a monthly credit target. When projected spending exceeds this limit, notifications fire.

```sql
-- Set monthly limit to 100 credits (adjust for your organization)
CALL SNOWFLAKE.LOCAL.ACCOUNT_ROOT_BUDGET!SET_SPENDING_LIMIT(100);
```

**How to choose the right limit:**
1. Run the monitoring queries from Step 2 to see current monthly usage
2. Add 20–30% buffer above your average monthly spend
3. Start conservative and adjust — you can change the limit anytime

### 5.3 Set Up Email Notifications

**What this does:** Configures email addresses to receive alerts when projected spending exceeds the budget.

**Important:** Each email address must be verified in Snowflake. Unverified emails will cause this to fail.

```sql
-- Replace with your actual verified email address(es)
CALL SNOWFLAKE.LOCAL.ACCOUNT_ROOT_BUDGET!SET_EMAIL_NOTIFICATIONS(
    'your-email@company.com'
);
```

For multiple recipients:
```sql
CALL SNOWFLAKE.LOCAL.ACCOUNT_ROOT_BUDGET!SET_EMAIL_NOTIFICATIONS(
    'admin1@company.com, admin2@company.com'
);
```

### 5.4 Verify Budget Configuration

```sql
-- Check the current spending limit
CALL SNOWFLAKE.LOCAL.ACCOUNT_ROOT_BUDGET!GET_SPENDING_LIMIT();

-- Check current spending against the budget
CALL SNOWFLAKE.LOCAL.ACCOUNT_ROOT_BUDGET!GET_SPENDING_HISTORY();
```

### 5.5 Understand Budget Limitations

| What Budgets CAN Do | What Budgets CANNOT Do |
|---|---|
| Alert when projected spending exceeds the limit | Block CoCo access (use daily limits for that) |
| Send email notifications | Distinguish CoCo credits from warehouse credits in alerts |
| Track all account credit usage | Track per-user CoCo spending (use usage history views for that) |
| Backfill historical data for the current month | Provide real-time alerts (refresh interval is 1–6.5 hours) |

---

## Step 6: Create a Custom Alert for CoCo-Specific Thresholds

### Use Case: "I want an email alert specifically when CoCo Snowsight usage exceeds 5 credits in a 24-hour window — not total account spend."

Account budgets can't filter by CoCo specifically. Snowflake Alerts can.

### 6.1 Create a Notification Integration

**What this does:** Creates an email delivery channel that Snowflake can use to send alert emails.

```sql
USE ROLE ACCOUNTADMIN;

CREATE OR REPLACE NOTIFICATION INTEGRATION coco_cost_alerts
    TYPE = EMAIL
    ENABLED = TRUE
    ALLOWED_RECIPIENTS = ('your-email@company.com');
```

**Replace** `your-email@company.com` with your verified Snowflake email.

### 6.2 Test the Notification Integration

**What this does:** Sends a test email to confirm the integration works before creating the actual alert.

```sql
CALL SYSTEM$SEND_EMAIL(
    'coco_cost_alerts',
    'your-email@company.com',
    'CoCo Alert Test',
    'This is a test email from the CoCo cost management quickstart. If you received this, your notification integration is working.'
);
```

**Check your inbox.** You should receive the test email within a few minutes. If not:
- Verify the email address is confirmed in Snowflake
- Check spam/junk folders
- Ensure the email is in the `ALLOWED_RECIPIENTS` list

### 6.3 Create the CoCo Spend Alert

**What this does:** Checks every hour whether CoCo Snowsight usage has exceeded 5 credits in the last 24 hours. If yes, sends an email.

```sql
CREATE OR REPLACE ALERT coco_snowsight_daily_spend_alert
    WAREHOUSE = COMPUTE_WH
    SCHEDULE = 'USING CRON 0 * * * * UTC'
    IF (EXISTS (
        SELECT 1
        FROM SNOWFLAKE.ACCOUNT_USAGE.CORTEX_CODE_SNOWSIGHT_USAGE_HISTORY
        WHERE USAGE_TIME >= DATEADD('hour', -24, CURRENT_TIMESTAMP())
        HAVING SUM(TOKEN_CREDITS) > 5
    ))
    THEN
        CALL SYSTEM$SEND_EMAIL(
            'coco_cost_alerts',
            'your-email@company.com',
            'CoCo Snowsight Daily Spend Alert',
            'Cortex Code Snowsight usage has exceeded 5 credits in the last 24 hours. Review usage at: SNOWFLAKE.ACCOUNT_USAGE.CORTEX_CODE_SNOWSIGHT_USAGE_HISTORY'
        );
```

**Breaking down the CRON schedule `0 * * * * UTC`:**

| Field | Value | Meaning |
|---|---|---|
| Minute | 0 | At minute 0 |
| Hour | * | Every hour |
| Day of month | * | Every day |
| Month | * | Every month |
| Day of week | * | Every day of week |
| Timezone | UTC | In UTC timezone |

**Result:** Alert runs once per hour, on the hour.

### 6.4 Activate the Alert

**What this does:** Alerts are created in a suspended state. You must resume them to start firing.

```sql
ALTER ALERT coco_snowsight_daily_spend_alert RESUME;
```

### 6.5 Verify the Alert Is Active

```sql
SHOW ALERTS LIKE 'coco%';
```

**Expected output:** One row with `state = started` and `schedule = USING CRON 0 * * * * UTC`.

### 6.6 Create a Per-User Spend Alert (Advanced)

**Use case:** "Alert me when any single user exceeds 3 credits in 24 hours."

```sql
CREATE OR REPLACE ALERT coco_per_user_spend_alert
    WAREHOUSE = COMPUTE_WH
    SCHEDULE = 'USING CRON 0 */2 * * * UTC'
    IF (EXISTS (
        SELECT u.USER_ID
        FROM SNOWFLAKE.ACCOUNT_USAGE.CORTEX_CODE_SNOWSIGHT_USAGE_HISTORY u
        WHERE u.USAGE_TIME >= DATEADD('hour', -24, CURRENT_TIMESTAMP())
        GROUP BY u.USER_ID
        HAVING SUM(u.TOKEN_CREDITS) > 3
    ))
    THEN
        CALL SYSTEM$SEND_EMAIL(
            'coco_cost_alerts',
            'your-email@company.com',
            'CoCo Per-User Spend Alert',
            'One or more users have exceeded 3 CoCo Snowsight credits in the last 24 hours. Run the per-user monitoring query to identify them.'
        );

ALTER ALERT coco_per_user_spend_alert RESUME;
```

**Note:** This alert runs every 2 hours (`*/2`) instead of hourly to reduce alert noise and warehouse cost.

---

## Step 7: Create a Monthly Summary Report

### Use Case: "I want a monthly roll-up showing total CoCo spend, top users, and trend vs. last month."

### 7.1 Month-over-Month Comparison

**What this does:** Compares current month's CoCo usage with last month to spot trends.

```sql
SELECT
    DATE_TRUNC('month', USAGE_TIME)::DATE AS month,
    ROUND(SUM(TOKEN_CREDITS), 4) AS total_credits,
    SUM(TOKENS) AS total_tokens,
    COUNT(*) AS total_requests,
    COUNT(DISTINCT USER_ID) AS unique_users,
    ROUND(SUM(TOKEN_CREDITS) / NULLIF(COUNT(DISTINCT USER_ID), 0), 4) AS credits_per_user
FROM SNOWFLAKE.ACCOUNT_USAGE.CORTEX_CODE_SNOWSIGHT_USAGE_HISTORY
WHERE USAGE_TIME >= DATEADD('month', -2, DATE_TRUNC('month', CURRENT_DATE()))
GROUP BY DATE_TRUNC('month', USAGE_TIME)
ORDER BY month DESC;
```

**How to read the results:**

| Column | What It Tells You |
|---|---|
| `total_credits` | Month's total CoCo spend |
| `total_requests` | How many prompts were sent |
| `unique_users` | How many distinct users engaged with CoCo |
| `credits_per_user` | Average spend per user — is adoption growing or concentrated? |

### 7.2 Weekly Trend (Last 8 Weeks)

**Use case:** "Show me the weekly trend to catch gradual increases."

```sql
SELECT
    DATE_TRUNC('week', USAGE_TIME)::DATE AS week_start,
    ROUND(SUM(TOKEN_CREDITS), 4) AS weekly_credits,
    COUNT(*) AS weekly_requests,
    COUNT(DISTINCT USER_ID) AS weekly_users
FROM SNOWFLAKE.ACCOUNT_USAGE.CORTEX_CODE_SNOWSIGHT_USAGE_HISTORY
WHERE USAGE_TIME >= DATEADD('week', -8, CURRENT_TIMESTAMP())
GROUP BY DATE_TRUNC('week', USAGE_TIME)
ORDER BY week_start DESC;
```

---

## Step 8: Build an Organization-Wide Cost Strategy

### Use Case: "I'm the admin. Help me set up a tiered cost control framework for my entire team."

This step brings everything together into a recommended configuration.

### 8.1 Recommended Tier Structure

| Tier | Who | Snowsight Limit | CLI Limit | Rationale |
|---|---|---|---|---|
| **Power Users** | Senior engineers, data architects | 20 credits/day | 25 credits/day | Complex workflows, dbt projects, ML pipelines |
| **Standard Users** | Analysts, developers | 5 credits/day | 5 credits/day | Daily SQL development, data exploration |
| **Light Users** | Business users, interns | 2 credits/day | 0 (blocked) | Basic queries, Snowsight only |
| **Blocked** | Service accounts, inactive users | 0 (blocked) | 0 (blocked) | No CoCo access needed |

### 8.2 Apply the Strategy

```sql
USE ROLE ACCOUNTADMIN;

-- Step 1: Set account-wide defaults (Standard tier)
ALTER ACCOUNT SET CORTEX_CODE_SNOWSIGHT_DAILY_EST_CREDIT_LIMIT_PER_USER = 5;
ALTER ACCOUNT SET CORTEX_CODE_CLI_DAILY_EST_CREDIT_LIMIT_PER_USER = 5;

-- Step 2: Override for power users (uncomment and replace usernames)
-- ALTER USER SENIOR_ENGINEER SET CORTEX_CODE_SNOWSIGHT_DAILY_EST_CREDIT_LIMIT_PER_USER = 20;
-- ALTER USER SENIOR_ENGINEER SET CORTEX_CODE_CLI_DAILY_EST_CREDIT_LIMIT_PER_USER = 25;

-- Step 3: Override for light users (uncomment and replace usernames)
-- ALTER USER INTERN SET CORTEX_CODE_SNOWSIGHT_DAILY_EST_CREDIT_LIMIT_PER_USER = 2;
-- ALTER USER INTERN SET CORTEX_CODE_CLI_DAILY_EST_CREDIT_LIMIT_PER_USER = 0;

-- Step 4: Block service accounts (uncomment and replace usernames)
-- ALTER USER SVC_ACCOUNT SET CORTEX_CODE_SNOWSIGHT_DAILY_EST_CREDIT_LIMIT_PER_USER = 0;
-- ALTER USER SVC_ACCOUNT SET CORTEX_CODE_CLI_DAILY_EST_CREDIT_LIMIT_PER_USER = 0;
```

### 8.3 Verify the Full Configuration

```sql
-- Account-level settings
SHOW PARAMETERS LIKE 'CORTEX_CODE_%_DAILY_EST_CREDIT_LIMIT_PER_USER' IN ACCOUNT;
```

---

## Step 9: Verification Checklist

Run through this checklist to confirm everything is set up correctly:

| # | Check | SQL to Verify | Expected |
|---|---|---|---|
| 1 | Account-level Snowsight limit is set | `SHOW PARAMETERS LIKE 'CORTEX_CODE_SNOWSIGHT%' IN ACCOUNT;` | `value = 5` |
| 2 | Account-level CLI limit is set | `SHOW PARAMETERS LIKE 'CORTEX_CODE_CLI%' IN ACCOUNT;` | `value = 5` |
| 3 | Account budget is active | `CALL SNOWFLAKE.LOCAL.ACCOUNT_ROOT_BUDGET!GET_SPENDING_LIMIT();` | Returns the limit you set |
| 4 | CoCo spend alert is running | `SHOW ALERTS LIKE 'coco%';` | `state = started` |
| 5 | Notification integration works | `SHOW NOTIFICATION INTEGRATIONS LIKE 'coco%';` | One row, `enabled = true` |
| 6 | Usage data is flowing | Run Step 2.1 query | Returns rows with recent dates |
| 7 | Per-user overrides are correct | Run Step 4.7 audit script | Only intended users have overrides |

---

## Step 10: Cleanup

If this was a lab exercise, clean up the resources you created.

**Make sure you are ACCOUNTADMIN** before running cleanup.

### 10.1 Remove Credit Limits

```sql
USE ROLE ACCOUNTADMIN;

-- Remove account-level limits (restores unlimited)
ALTER ACCOUNT UNSET CORTEX_CODE_SNOWSIGHT_DAILY_EST_CREDIT_LIMIT_PER_USER;
ALTER ACCOUNT UNSET CORTEX_CODE_CLI_DAILY_EST_CREDIT_LIMIT_PER_USER;

-- Remove per-user overrides (if you set any — replace with actual usernames)
-- ALTER USER <username> UNSET CORTEX_CODE_SNOWSIGHT_DAILY_EST_CREDIT_LIMIT_PER_USER;
-- ALTER USER <username> UNSET CORTEX_CODE_CLI_DAILY_EST_CREDIT_LIMIT_PER_USER;
```

### 10.2 Remove Alerts

```sql
ALTER ALERT coco_snowsight_daily_spend_alert SUSPEND;
DROP ALERT IF EXISTS coco_snowsight_daily_spend_alert;

ALTER ALERT coco_per_user_spend_alert SUSPEND;
DROP ALERT IF EXISTS coco_per_user_spend_alert;
```

### 10.3 Remove Notification Integration

```sql
DROP NOTIFICATION INTEGRATION IF EXISTS coco_cost_alerts;
```

### 10.4 Deactivate Account Budget (Optional)

**WARNING:** This deletes all historical budget data and resets budget settings. Only do this if you don't want the budget anymore.

```sql
-- Only run if you want to completely remove the account budget
-- CALL SNOWFLAKE.LOCAL.ACCOUNT_ROOT_BUDGET!DEACTIVATE();
```

### 10.5 Verify Cleanup

```sql
SHOW PARAMETERS LIKE 'CORTEX_CODE_%_DAILY_EST_CREDIT_LIMIT_PER_USER' IN ACCOUNT;
SHOW ALERTS LIKE 'coco%';
SHOW NOTIFICATION INTEGRATIONS LIKE 'coco%';
```

**Expected:** Parameters show default values (-1), no alerts found, no integrations found.

---

## Key Takeaways

| Layer | What It Does | Blocks Access? | Granularity |
|---|---|---|---|
| **Daily Credit Limits** | Hard cap per user per rolling 24 hours | **Yes** | Per-user, per-surface (Snowsight/CLI) |
| **Account Budgets** | Monthly spending alert for the whole account | No — alert only | Account-wide |
| **Custom Alerts** | Flexible threshold-based email notifications | No — alert only | Custom (per-user, per-surface, any time window) |
| **Usage History Views** | Raw usage data for monitoring and reporting | No — read-only | Per-request, per-user |

---

## Troubleshooting

| Problem | Cause | Fix |
|---|---|---|
| Usage history views return no rows | Data lag (45 min–2 hours) or CoCo hasn't been used | Wait 2 hours and retry; verify CoCo has been used |
| Budget activation fails | `AUTOCOMMIT` or `TIMESTAMP_INPUT_FORMAT` is non-default | Run `ALTER ACCOUNT SET AUTOCOMMIT = TRUE;` |
| Email notification not received | Email not verified in Snowflake | Go to My Profile in Snowsight and verify your email |
| Alert not firing | Alert is in `suspended` state | Run `ALTER ALERT <name> RESUME;` |
| `Insufficient privileges` on ACCOUNT_USAGE | Not using ACCOUNTADMIN | Run `USE ROLE ACCOUNTADMIN;` |
| Credit limit set but CoCo still works | User-level override exists with a higher value | Check per-user settings with `SHOW PARAMETERS ... IN USER <name>;` |
| Budget shows $0 spending | Budget was just activated; needs time to backfill | Wait 1–6.5 hours for the first refresh |

---

## Quick Reference Card

**Monitor:**
```sql
-- Daily spend
SELECT DATE(USAGE_TIME), ROUND(SUM(TOKEN_CREDITS),4) 
FROM SNOWFLAKE.ACCOUNT_USAGE.CORTEX_CODE_SNOWSIGHT_USAGE_HISTORY 
WHERE USAGE_TIME >= CURRENT_DATE() GROUP BY 1;
```

**Limit:**
```sql
-- Set for all users
ALTER ACCOUNT SET CORTEX_CODE_SNOWSIGHT_DAILY_EST_CREDIT_LIMIT_PER_USER = 5;
-- Override for one user
ALTER USER X SET CORTEX_CODE_SNOWSIGHT_DAILY_EST_CREDIT_LIMIT_PER_USER = 20;
```

**Alert:**
```sql
-- Check active alerts
SHOW ALERTS LIKE 'coco%';
```

**Budget:**
```sql
-- Check spending
CALL SNOWFLAKE.LOCAL.ACCOUNT_ROOT_BUDGET!GET_SPENDING_HISTORY();
```

## 📖 Related Article

Read the full write-up on Medium:
[Cortex Code in Snowflake — How to Use It Without Burning Credits](https://medium.com/towards-artificial-intelligence/cortex-code-in-snowflake-how-to-use-it-without-burning-credits-f9e3c650aa78)
