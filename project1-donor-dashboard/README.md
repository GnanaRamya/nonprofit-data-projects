# Project 1 — Donor Dashboard (Snowflake + Streamlit + dbt)

This project started with a real conversation. A local food bank had three years of donor exports from their CRM — first name, last name, amount, date, campaign. That's it. No analytics. No trends. No idea which donors were slipping away or which campaigns were actually working.

We built this in a weekend. They've been using it for four months.

---

## What it does

- Ingests raw donor CSV exports into Snowflake via Snowpipe
- Models the data through staging → curated → mart layers with dbt
- Serves a Streamlit dashboard with:
  - Donor retention rate over time (cohort view)
  - Donor segments by lifetime value
  - Campaign-level ROI
  - At-risk donors (gave 12+ months ago, haven't returned)

The org discovered their top 12% of donors accounted for 68% of revenue. That number was in the data the whole time.

---

## Folder structure

```
project1-donor-dashboard/
├── data/
│   └── sample_donors.csv       # anonymized sample data to test with
├── models/                     # dbt models
│   ├── staging/
│   │   └── stg_donors.sql
│   ├── curated/
│   │   └── curated_donors.sql
│   └── marts/
│       └── mart_donor_segments.sql
├── dashboard/
│   └── app.py                  # Streamlit app
├── scripts/
│   ├── setup_snowflake.sql     # run once to create warehouse, db, schema, stage
│   └── load_donors.py          # uploads CSV to stage and triggers Snowpipe
└── README.md
```

---

## Setup

**Step 1** — Create your Snowflake objects

```sql
-- run scripts/setup_snowflake.sql in your Snowflake worksheet
```

**Step 2** — Load sample data

```bash
python scripts/load_donors.py --file data/sample_donors.csv
```

**Step 3** — Run dbt models

```bash
cd project1-donor-dashboard
dbt run
dbt test
```

**Step 4** — Launch the dashboard

```bash
streamlit run dashboard/app.py
```

---

## dbt profile setup

Add this to your `~/.dbt/profiles.yml`:

```yaml
nonprofit_donor:
  target: dev
  outputs:
    dev:
      type: snowflake
      account: "{{ env_var('SNOWFLAKE_ACCOUNT') }}"
      user: "{{ env_var('SNOWFLAKE_USER') }}"
      password: "{{ env_var('SNOWFLAKE_PASSWORD') }}"
      role: SYSADMIN
      database: NONPROFIT_DB
      warehouse: COMPUTE_WH
      schema: MARTS
      threads: 4
```

---

## Notes

- The free Snowflake trial gives you $400 in credits — more than enough for this
- Snowpipe auto-ingest is optional; you can also use `COPY INTO` manually
- dbt tests catch nulls and duplicates in the donor ID column — worth keeping
