-- models/marts/mart_donation_unified.sql
-- Unifies donations from all platforms into a single analytics layer.
-- Uses Snowflake Streams + Tasks for incremental refresh (see setup notes).

WITH raw AS (
    SELECT
        platform,
        transaction_id,
        LOWER(TRIM(donor_email))                     AS donor_email,
        amount,
        currency,
        transaction_date,
        is_recurring,
        metadata,
        loaded_at,
        ROW_NUMBER() OVER (
            PARTITION BY platform, transaction_id
            ORDER BY loaded_at DESC
        ) AS rn
    FROM {{ source('raw', 'raw_donations') }}
    WHERE amount > 0
      AND transaction_date IS NOT NULL
),

deduped AS (
    SELECT * FROM raw WHERE rn = 1
),

enriched AS (
    SELECT
        platform,
        transaction_id,
        donor_email,
        amount,
        currency,
        transaction_date,
        is_recurring,
        YEAR(transaction_date)                        AS donation_year,
        MONTH(transaction_date)                       AS donation_month,
        DATE_TRUNC('month', transaction_date)         AS donation_month_start,
        CASE
            WHEN amount < 25   THEN 'micro'
            WHEN amount < 100  THEN 'small'
            WHEN amount < 500  THEN 'mid'
            WHEN amount < 2500 THEN 'major'
            ELSE 'principal'
        END                                           AS gift_tier,
        metadata,
        loaded_at
    FROM deduped
)

SELECT * FROM enriched
