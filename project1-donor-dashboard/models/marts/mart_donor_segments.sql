-- models/marts/mart_donor_segments.sql
-- One row per donor with lifetime value, recency, frequency, and segment label.
-- This is the model that powers the Streamlit dashboard.

WITH donor_stats AS (
    SELECT
        donor_id,
        first_name,
        last_name,
        email,
        MIN(donation_date)                          AS first_donation_date,
        MAX(donation_date)                          AS last_donation_date,
        COUNT(*)                                    AS total_donations,
        SUM(donation_amount)                        AS lifetime_value,
        AVG(donation_amount)                        AS avg_donation,
        MAX(is_recurring)                           AS has_recurring,
        DATEDIFF('day', MAX(donation_date), CURRENT_DATE())  AS days_since_last_gift
    FROM {{ ref('stg_donors') }}
    GROUP BY 1, 2, 3, 4
),

segmented AS (
    SELECT
        *,
        CASE
            WHEN days_since_last_gift <= 90  AND total_donations >= 3 THEN 'Champion'
            WHEN days_since_last_gift <= 180 AND total_donations >= 2 THEN 'Loyal'
            WHEN days_since_last_gift <= 365 THEN 'Promising'
            WHEN days_since_last_gift <= 545 THEN 'At Risk'
            ELSE 'Lapsed'
        END AS donor_segment,
        NTILE(10) OVER (ORDER BY lifetime_value) AS ltv_decile
    FROM donor_stats
)

SELECT
    donor_id,
    first_name,
    last_name,
    email,
    first_donation_date,
    last_donation_date,
    total_donations,
    ROUND(lifetime_value, 2)    AS lifetime_value,
    ROUND(avg_donation, 2)      AS avg_donation,
    has_recurring,
    days_since_last_gift,
    donor_segment,
    ltv_decile
FROM segmented
