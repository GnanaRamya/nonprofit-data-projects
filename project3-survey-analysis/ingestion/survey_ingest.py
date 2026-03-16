"""
survey_ingest.py — Project 3: Community Survey Analysis

Pulls responses from Google Forms and SurveyMonkey, loads them into
Snowflake, then calls Snowflake Cortex AI for sentiment + theme extraction
on open-text responses.

The output feeds a Streamlit app that program managers can use
without writing a single line of SQL.
"""

import os
import json
import logging
import pandas as pd
import snowflake.connector
import requests
from dotenv import load_dotenv

load_dotenv()
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger(__name__)

GOOGLE_FORMS_BASE = "https://forms.googleapis.com/v1/forms"


def get_snowflake_conn():
    return snowflake.connector.connect(
        account=os.environ["SNOWFLAKE_ACCOUNT"],
        user=os.environ["SNOWFLAKE_USER"],
        password=os.environ["SNOWFLAKE_PASSWORD"],
        warehouse=os.environ["SNOWFLAKE_WAREHOUSE"],
        database=os.environ["SNOWFLAKE_DATABASE"],
        schema="RAW",
        role=os.environ.get("SNOWFLAKE_ROLE", "SYSADMIN"),
    )


def fetch_google_form_responses(form_id: str) -> pd.DataFrame:
    """
    Pull responses from a Google Form.
    Requires a service account JSON with Forms API enabled.
    """
    api_key = os.environ.get("GOOGLE_FORMS_API_KEY")
    if not api_key:
        log.warning("GOOGLE_FORMS_API_KEY not set — skipping Google Forms")
        return pd.DataFrame()

    url = f"{GOOGLE_FORMS_BASE}/{form_id}/responses"
    params = {"key": api_key}
    resp = requests.get(url, params=params)
    resp.raise_for_status()

    rows = []
    for response in resp.json().get("responses", []):
        response_id = response["responseId"]
        submitted_at = response.get("lastSubmittedTime")
        answers = response.get("answers", {})
        for question_id, answer_data in answers.items():
            text_answers = answer_data.get("textAnswers", {}).get("answers", [])
            for answer in text_answers:
                rows.append({
                    "source": "google_forms",
                    "form_id": form_id,
                    "response_id": response_id,
                    "question_id": question_id,
                    "answer_text": answer.get("value", ""),
                    "submitted_at": submitted_at,
                })

    log.info(f"Google Forms: fetched {len(rows)} answers from form {form_id}")
    return pd.DataFrame(rows)


def load_csv_responses(filepath: str, source_name: str) -> pd.DataFrame:
    """Load a SurveyMonkey or other CSV export."""
    df = pd.read_csv(filepath)
    df.columns = df.columns.str.lower().str.replace(" ", "_")
    df["source"] = source_name
    df["form_id"] = source_name
    df["response_id"] = df.get("respondent_id", df.index.astype(str))
    df["question_id"] = df.get("question_id", "q1")
    df["answer_text"] = df.get("answer_text", df.get("response", ""))
    df["submitted_at"] = df.get("date_submitted", pd.Timestamp.now())
    return df[["source", "form_id", "response_id", "question_id", "answer_text", "submitted_at"]]


def write_responses_to_snowflake(df: pd.DataFrame):
    if df.empty:
        log.info("No responses to write")
        return

    conn = get_snowflake_conn()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS raw_survey_responses (
            source          VARCHAR,
            form_id         VARCHAR,
            response_id     VARCHAR,
            question_id     VARCHAR,
            answer_text     VARCHAR,
            submitted_at    TIMESTAMP_NTZ,
            loaded_at       TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
        )
    """)

    cursor.executemany(
        """
        INSERT INTO raw_survey_responses
            (source, form_id, response_id, question_id, answer_text, submitted_at)
        VALUES (%s, %s, %s, %s, %s, %s)
        """,
        df[["source", "form_id", "response_id", "question_id",
            "answer_text", "submitted_at"]].values.tolist(),
    )
    log.info(f"Loaded {len(df)} responses into raw_survey_responses")
    cursor.close()
    conn.close()


def run_cortex_sentiment():
    """
    Use Snowflake Cortex AI SENTIMENT() function to score every response.
    Writes results to CURATED.survey_with_sentiment.

    Cortex AI runs inside Snowflake — no API keys, no external calls.
    Costs a small amount of Cortex credits. Free tier includes enough to run this.
    """
    conn = get_snowflake_conn()
    cursor = conn.cursor()

    cursor.execute("USE DATABASE NONPROFIT_DB")
    cursor.execute("USE SCHEMA CURATED")

    log.info("Running Cortex AI sentiment scoring...")
    cursor.execute("""
        CREATE OR REPLACE TABLE survey_with_sentiment AS
        SELECT
            source,
            form_id,
            response_id,
            question_id,
            answer_text,
            submitted_at,
            SNOWFLAKE.CORTEX.SENTIMENT(answer_text)      AS sentiment_score,
            CASE
                WHEN SNOWFLAKE.CORTEX.SENTIMENT(answer_text) > 0.3  THEN 'positive'
                WHEN SNOWFLAKE.CORTEX.SENTIMENT(answer_text) < -0.3 THEN 'negative'
                ELSE 'neutral'
            END                                           AS sentiment_label,
            SNOWFLAKE.CORTEX.SUMMARIZE(answer_text)       AS answer_summary
        FROM NONPROFIT_DB.RAW.raw_survey_responses
        WHERE LENGTH(TRIM(answer_text)) > 10
    """)
    log.info("Cortex sentiment scoring complete")
    cursor.close()
    conn.close()


if __name__ == "__main__":
    frames = []

    # Google Forms — replace with your actual form ID
    # frames.append(fetch_google_form_responses("YOUR_FORM_ID_HERE"))

    # SurveyMonkey export
    # frames.append(load_csv_responses("exports/survey_march.csv", "surveymonkey"))

    # For testing — uncomment to generate fake data
    import numpy as np
    np.random.seed(42)
    test_responses = pd.DataFrame({
        "source": ["test"] * 50,
        "form_id": ["test_form"] * 50,
        "response_id": [f"r{i}" for i in range(50)],
        "question_id": ["q1"] * 50,
        "answer_text": [
            "The food pantry hours work great for my family.",
            "I wish there were more evening programs.",
            "The staff are incredibly helpful and kind.",
            "Transportation to the center is really difficult.",
            "I love the community garden project.",
        ] * 10,
        "submitted_at": pd.date_range("2025-01-01", periods=50, freq="D"),
    })
    frames.append(test_responses)

    if frames:
        all_responses = pd.concat(frames, ignore_index=True)
        write_responses_to_snowflake(all_responses)
        run_cortex_sentiment()
