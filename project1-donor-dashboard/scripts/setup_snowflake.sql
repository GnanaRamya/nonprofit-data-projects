-- Run this once in your Snowflake worksheet before anything else.
-- Uses the free trial's default SYSADMIN role.

USE ROLE SYSADMIN;

CREATE WAREHOUSE IF NOT EXISTS COMPUTE_WH
  WITH WAREHOUSE_SIZE = 'XSMALL'
  AUTO_SUSPEND = 60
  AUTO_RESUME = TRUE
  COMMENT = 'Nonprofit donor analytics warehouse';

CREATE DATABASE IF NOT EXISTS NONPROFIT_DB;
USE DATABASE NONPROFIT_DB;

CREATE SCHEMA IF NOT EXISTS RAW;
CREATE SCHEMA IF NOT EXISTS STAGING;
CREATE SCHEMA IF NOT EXISTS CURATED;
CREATE SCHEMA IF NOT EXISTS MARTS;

USE SCHEMA RAW;

-- Internal stage for CSV uploads
CREATE STAGE IF NOT EXISTS donor_stage
  FILE_FORMAT = (TYPE = 'CSV' FIELD_OPTIONALLY_ENCLOSED_BY = '"' SKIP_HEADER = 1);

-- Raw donors table — exactly what comes out of the CRM export
CREATE TABLE IF NOT EXISTS raw_donors (
  donor_id        VARCHAR,
  first_name      VARCHAR,
  last_name       VARCHAR,
  email           VARCHAR,
  donation_amount FLOAT,
  donation_date   DATE,
  campaign_name   VARCHAR,
  is_recurring    BOOLEAN,
  loaded_at       TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
);

-- Snowpipe for auto-ingest from stage (optional — can use COPY INTO manually)
CREATE PIPE IF NOT EXISTS donor_pipe
  AUTO_INGEST = FALSE
  AS
  COPY INTO raw_donors (
    donor_id, first_name, last_name, email,
    donation_amount, donation_date, campaign_name, is_recurring
  )
  FROM @donor_stage
  FILE_FORMAT = (TYPE = 'CSV' FIELD_OPTIONALLY_ENCLOSED_BY = '"' SKIP_HEADER = 1);
