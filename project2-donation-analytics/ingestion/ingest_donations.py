"""
ingest_donations.py — Project 2: Donation Analytics

Pulls donation records from multiple platforms and loads them into
Snowflake RAW schema. Runs as a scheduled job (cron / Airflow / Task).

Supported platforms:
  - Stripe (live API)
  - PayPal (transactions API)
  - CSV flat files (manual exports from Venmo, offline checks, etc.)

Each platform writes to its own raw table. A dbt model unifies them.
"""

import os
import json
import logging
import pandas as pd
import snowflake.connector
import requests
from datetime import datetime, timedelta
from dotenv import load_dotenv

load_dotenv()
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger(__name__)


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


def fetch_stripe_donations(days_back: int = 1) -> pd.DataFrame:
    """Pull charges from Stripe for the last N days."""
    api_key = os.environ.get("STRIPE_SECRET_KEY")
    if not api_key:
        log.warning("STRIPE_SECRET_KEY not set — skipping Stripe")
        return pd.DataFrame()

    since = int((datetime.utcnow() - timedelta(days=days_back)).timestamp())
    url = "https://api.stripe.com/v1/charges"
    params = {"created[gte]": since, "limit": 100}
    headers = {"Authorization": f"Bearer {api_key}"}

    rows = []
    while True:
        resp = requests.get(url, params=params, headers=headers)
        resp.raise_for_status()
        data = resp.json()
        for charge in data.get("data", []):
            if charge.get("status") != "succeeded":
                continue
            rows.append({
                "platform": "stripe",
                "transaction_id": charge["id"],
                "donor_email": charge.get("billing_details", {}).get("email"),
                "amount": charge["amount"] / 100,
                "currency": charge["currency"].upper(),
                "transaction_date": datetime.utcfromtimestamp(charge["created"]).date(),
                "is_recurring": charge.get("invoice") is not None,
                "metadata": json.dumps(charge.get("metadata", {})),
            })
        if not data.get("has_more"):
            break
        params["starting_after"] = data["data"][-1]["id"]

    log.info(f"Stripe: fetched {len(rows)} transactions")
    return pd.DataFrame(rows)


def load_csv_donations(filepath: str, platform: str) -> pd.DataFrame:
    """Load a manually exported CSV from Venmo, offline, etc."""
    df = pd.read_csv(filepath)
    df["platform"] = platform
    df.columns = df.columns.str.lower().str.replace(" ", "_")
    required = ["transaction_id", "donor_email", "amount", "transaction_date"]
    for col in required:
        if col not in df.columns:
            raise ValueError(f"CSV missing required column: {col}")
    df["is_recurring"] = df.get("is_recurring", False)
    df["currency"] = df.get("currency", "USD")
    df["metadata"] = "{}"
    return df[["platform", "transaction_id", "donor_email", "amount",
               "currency", "transaction_date", "is_recurring", "metadata"]]


def write_to_snowflake(df: pd.DataFrame, table: str = "raw_donations"):
    if df.empty:
        log.info(f"Nothing to write to {table}")
        return

    conn = get_snowflake_conn()
    cursor = conn.cursor()

    cursor.execute(f"""
        CREATE TABLE IF NOT EXISTS {table} (
            platform        VARCHAR,
            transaction_id  VARCHAR,
            donor_email     VARCHAR,
            amount          FLOAT,
            currency        VARCHAR,
            transaction_date DATE,
            is_recurring    BOOLEAN,
            metadata        VARIANT,
            loaded_at       TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
        )
    """)

    records = df.to_dict("records")
    cursor.executemany(
        f"""
        INSERT INTO {table}
            (platform, transaction_id, donor_email, amount, currency,
             transaction_date, is_recurring, metadata)
        SELECT %s, %s, %s, %s, %s, %s, %s, PARSE_JSON(%s)
        """,
        [(r["platform"], r["transaction_id"], r["donor_email"], r["amount"],
          r["currency"], r["transaction_date"], r["is_recurring"], r["metadata"])
         for r in records],
    )

    log.info(f"Loaded {len(records)} rows into {table}")
    cursor.close()
    conn.close()


if __name__ == "__main__":
    frames = []

    stripe_df = fetch_stripe_donations(days_back=1)
    if not stripe_df.empty:
        frames.append(stripe_df)

    # Add CSV sources as needed:
    # frames.append(load_csv_donations("exports/venmo_march.csv", "venmo"))
    # frames.append(load_csv_donations("exports/offline_checks.csv", "offline"))

    if frames:
        all_donations = pd.concat(frames, ignore_index=True)
        write_to_snowflake(all_donations)
    else:
        log.info("No new donations to load")
