-- models/staging/stg_donors.sql
-- Clean and type-cast the raw donor export.
-- Deduplicates on donor_id + donation_date + amount (CRM sometimes double-exports).

WITH source AS (
    SELECT * FROM {{ source('raw', 'raw_donors') }}
),

deduped AS (
    SELECT
        donor_id,
        TRIM(UPPER(first_name))                         AS first_name,
        TRIM(UPPER(last_name))                          AS last_name,
        LOWER(TRIM(email))                              AS email,
        TRY_CAST(donation_amount AS FLOAT)              AS donation_amount,
        TRY_CAST(donation_date AS DATE)                 AS donation_date,
        COALESCE(NULLIF(TRIM(campaign_name), ''), 'Unknown Campaign')  AS campaign_name,
        COALESCE(is_recurring, FALSE)                   AS is_recurring,
        loaded_at,
        ROW_NUMBER() OVER (
            PARTITION BY donor_id, donation_date, donation_amount
            ORDER BY loaded_at DESC
        )                                               AS row_num
    FROM source
    WHERE donor_id IS NOT NULL
      AND donation_amount > 0
      AND donation_date IS NOT NULL
)

SELECT
    donor_id,
    first_name,
    last_name,
    email,
    donation_amount,
    donation_date,
    campaign_name,
    is_recurring,
    loaded_at
FROM deduped
WHERE row_num = 1
