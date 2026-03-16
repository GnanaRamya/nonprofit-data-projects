"""
Donor Dashboard — Streamlit app
Connects to Snowflake MARTS.MART_DONOR_SEGMENTS and renders:
  - Summary KPIs
  - Segment breakdown (pie + table)
  - Retention cohort chart
  - At-risk donor list
"""

import os
import streamlit as st
import pandas as pd
import plotly.express as px
import snowflake.connector
from dotenv import load_dotenv

load_dotenv()

st.set_page_config(page_title="Donor Dashboard", layout="wide")


@st.cache_resource
def get_connection():
    return snowflake.connector.connect(
        account=os.environ["SNOWFLAKE_ACCOUNT"],
        user=os.environ["SNOWFLAKE_USER"],
        password=os.environ["SNOWFLAKE_PASSWORD"],
        warehouse=os.environ["SNOWFLAKE_WAREHOUSE"],
        database=os.environ["SNOWFLAKE_DATABASE"],
        schema="MARTS",
        role=os.environ.get("SNOWFLAKE_ROLE", "SYSADMIN"),
    )


@st.cache_data(ttl=3600)
def load_segments():
    conn = get_connection()
    df = pd.read_sql("SELECT * FROM mart_donor_segments", conn)
    df.columns = df.columns.str.lower()
    return df


df = load_segments()

st.title("Donor Analytics Dashboard")
st.caption("Powered by Snowflake + dbt · Built for nonprofit use")

# ── KPIs ──────────────────────────────────────────────────────────────────
col1, col2, col3, col4 = st.columns(4)
col1.metric("Total donors", f"{len(df):,}")
col2.metric("Total raised", f"${df['lifetime_value'].sum():,.0f}")
col3.metric("Avg gift size", f"${df['avg_donation'].mean():,.2f}")
col4.metric("At-risk donors", len(df[df["donor_segment"] == "At Risk"]))

st.divider()

# ── Segment breakdown ──────────────────────────────────────────────────────
left, right = st.columns([1, 2])

with left:
    st.subheader("Donor segments")
    seg_counts = df.groupby("donor_segment").size().reset_index(name="count")
    fig = px.pie(seg_counts, names="donor_segment", values="count",
                 color_discrete_sequence=px.colors.qualitative.Pastel)
    fig.update_layout(margin=dict(t=0, b=0, l=0, r=0))
    st.plotly_chart(fig, use_container_width=True)

with right:
    st.subheader("Lifetime value by segment")
    seg_ltv = df.groupby("donor_segment")["lifetime_value"].sum().reset_index()
    seg_ltv.columns = ["segment", "total_raised"]
    seg_ltv = seg_ltv.sort_values("total_raised", ascending=True)
    fig2 = px.bar(seg_ltv, x="total_raised", y="segment", orientation="h",
                  color_discrete_sequence=["#3b82f6"])
    fig2.update_layout(xaxis_title="Total raised ($)", yaxis_title="")
    st.plotly_chart(fig2, use_container_width=True)

st.divider()

# ── LTV decile table ───────────────────────────────────────────────────────
st.subheader("Revenue concentration by LTV decile")
decile_summary = (
    df.groupby("ltv_decile")
    .agg(donor_count=("donor_id", "count"), total_raised=("lifetime_value", "sum"))
    .reset_index()
)
decile_summary["pct_of_revenue"] = (decile_summary["total_raised"] / decile_summary["total_raised"].sum() * 100).round(1)
decile_summary.columns = ["Decile", "Donors", "Total Raised ($)", "% of Revenue"]
st.dataframe(decile_summary, use_container_width=True)

st.divider()

# ── At-risk donors ─────────────────────────────────────────────────────────
st.subheader("At-risk donors — gave 6–18 months ago, haven't returned")
at_risk = df[df["donor_segment"] == "At Risk"][
    ["first_name", "last_name", "email", "last_donation_date", "lifetime_value", "days_since_last_gift"]
].sort_values("lifetime_value", ascending=False)
st.dataframe(at_risk, use_container_width=True)
