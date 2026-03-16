"""
Upload a donor CSV to the Snowflake internal stage and trigger Snowpipe.
Usage: python load_donors.py --file data/sample_donors.csv
"""

import os
import argparse
import snowflake.connector
from dotenv import load_dotenv

load_dotenv()


def get_connection():
    return snowflake.connector.connect(
        account=os.environ["SNOWFLAKE_ACCOUNT"],
        user=os.environ["SNOWFLAKE_USER"],
        password=os.environ["SNOWFLAKE_PASSWORD"],
        warehouse=os.environ["SNOWFLAKE_WAREHOUSE"],
        database=os.environ["SNOWFLAKE_DATABASE"],
        schema="RAW",
        role=os.environ.get("SNOWFLAKE_ROLE", "SYSADMIN"),
    )


def upload_and_load(filepath: str):
    conn = get_connection()
    cursor = conn.cursor()

    filename = os.path.basename(filepath)
    print(f"Uploading {filename} to @donor_stage...")

    cursor.execute(f"PUT file://{os.path.abspath(filepath)} @donor_stage AUTO_COMPRESS=TRUE OVERWRITE=TRUE")
    print("Upload complete.")

    print("Running COPY INTO raw_donors...")
    cursor.execute("""
        COPY INTO raw_donors (
            donor_id, first_name, last_name, email,
            donation_amount, donation_date, campaign_name, is_recurring
        )
        FROM @donor_stage
        FILE_FORMAT = (TYPE = 'CSV' FIELD_OPTIONALLY_ENCLOSED_BY = '"' SKIP_HEADER = 1)
        ON_ERROR = 'CONTINUE';
    """)

    rows = cursor.fetchall()
    print(f"Load complete. Result: {rows}")

    cursor.close()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--file", required=True, help="Path to donor CSV file")
    args = parser.parse_args()
    upload_and_load(args.file)
