# Project 3 — Community Survey Analysis (Snowflake Cortex AI + Streamlit)

The problem: 4,200 open-text survey responses from community members. Three program managers. No data team. Nobody could read through all of them.

The solution: load everything into Snowflake, run Cortex AI's `SENTIMENT()` function over every response, build a Streamlit explorer that lets program managers filter by sentiment, date, and keyword — no SQL, no Python, no spreadsheets.

Three new programs came out of what the data surfaced. That's what made it worth it.

---

## What it does

1. Ingests responses from Google Forms or SurveyMonkey CSV exports into Snowflake
2. Runs `SNOWFLAKE.CORTEX.SENTIMENT()` on every open-text answer
3. Summarizes long responses with `SNOWFLAKE.CORTEX.SUMMARIZE()`
4. Serves a Streamlit explorer with:
   - Sentiment breakdown (positive / neutral / negative)
   - Timeline chart of sentiment over time
   - Keyword search across all responses
   - Per-response view with summary and score

---

## Folder structure

```
project3-survey-analysis/
├── ingestion/
│   └── survey_ingest.py        # fetch from Google Forms or load CSV, run Cortex
├── cortex/
│   └── cortex_analysis.sql     # standalone SQL for Cortex functions
├── dashboard/
│   └── survey_dashboard.py     # Streamlit explorer
├── scripts/
│   └── setup_snowflake.sql     # creates the CURATED schema and tables
└── README.md
```

---

## Setup

**Step 1** — Run setup SQL

```sql
-- creates CURATED schema and survey_with_sentiment table
-- run in your Snowflake worksheet
```

**Step 2** — Ingest responses (test data included)

```bash
python ingestion/survey_ingest.py
```

This will load 50 test responses and run Cortex sentiment scoring. You should see results immediately in Snowflake.

**Step 3** — Launch the explorer

```bash
streamlit run dashboard/survey_dashboard.py
```

---

## Cortex AI notes

- `SNOWFLAKE.CORTEX.SENTIMENT()` returns a float from -1 (very negative) to 1 (very positive)
- `SNOWFLAKE.CORTEX.SUMMARIZE()` produces a one-sentence summary of longer responses
- Both functions run inside Snowflake — no external API, no extra credentials
- Available on Enterprise tier or with Snowflake Cortex credits (included in trial)

---

## For real Google Forms data

1. Enable the Google Forms API in your Google Cloud project
2. Create a service account and download the JSON key
3. Set `GOOGLE_FORMS_API_KEY` in your `.env`
4. Replace `"YOUR_FORM_ID_HERE"` in `survey_ingest.py` with your actual form ID

The form ID is in the URL: `https://docs.google.com/forms/d/FORM_ID_HERE/edit`
