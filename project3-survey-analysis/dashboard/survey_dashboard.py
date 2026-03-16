"""
survey_dashboard.py — Community Survey Explorer

No SQL required. Program managers can filter, search, and explore
community survey responses without touching a database.

Reads from NONPROFIT_DB.CURATED.survey_with_sentiment
"""

import os
import streamlit as st
import pandas as pd
import plotly.express as px
import snowflake.connector
from dotenv import load_dotenv

load_dotenv()

st.set_page_config(page_title="Community Survey Explorer", layout="wide")


@st.cache_resource
def get_connection():
    return snowflake.connector.connect(
        account=os.environ["SNOWFLAKE_ACCOUNT"],
        user=os.environ["SNOWFLAKE_USER"],
        password=os.environ["SNOWFLAKE_PASSWORD"],
        warehouse=os.environ["SNOWFLAKE_WAREHOUSE"],
        database=os.environ["SNOWFLAKE_DATABASE"],
        schema="CURATED",
        role=os.environ.get("SNOWFLAKE_ROLE", "SYSADMIN"),
    )


@st.cache_data(ttl=1800)
def load_responses():
    conn = get_connection()
    df = pd.read_sql("SELECT * FROM survey_with_sentiment ORDER BY submitted_at DESC", conn)
    df.columns = df.columns.str.lower()
    df["submitted_at"] = pd.to_datetime(df["submitted_at"])
    return df


df = load_responses()

st.title("Community Survey Explorer")
st.caption("Powered by Snowflake Cortex AI · No SQL needed")

# ── Sidebar filters ────────────────────────────────────────────────────────
st.sidebar.header("Filters")

sentiments = st.sidebar.multiselect(
    "Sentiment",
    options=["positive", "neutral", "negative"],
    default=["positive", "neutral", "negative"],
)

date_range = st.sidebar.date_input(
    "Date range",
    value=[df["submitted_at"].min().date(), df["submitted_at"].max().date()],
)

keyword = st.sidebar.text_input("Keyword search in responses", "")

filtered = df[df["sentiment_label"].isin(sentiments)]

if len(date_range) == 2:
    filtered = filtered[
        (filtered["submitted_at"].dt.date >= date_range[0]) &
        (filtered["submitted_at"].dt.date <= date_range[1])
    ]

if keyword:
    filtered = filtered[filtered["answer_text"].str.contains(keyword, case=False, na=False)]

# ── KPIs ──────────────────────────────────────────────────────────────────
col1, col2, col3, col4 = st.columns(4)
col1.metric("Total responses", f"{len(filtered):,}")
col2.metric("Positive", f"{len(filtered[filtered['sentiment_label']=='positive']):,}")
col3.metric("Neutral", f"{len(filtered[filtered['sentiment_label']=='neutral']):,}")
col4.metric("Negative", f"{len(filtered[filtered['sentiment_label']=='negative']):,}")

st.divider()

# ── Sentiment breakdown ────────────────────────────────────────────────────
left, right = st.columns(2)

with left:
    st.subheader("Sentiment distribution")
    sentiment_counts = filtered["sentiment_label"].value_counts().reset_index()
    sentiment_counts.columns = ["sentiment", "count"]
    color_map = {"positive": "#22c55e", "neutral": "#94a3b8", "negative": "#ef4444"}
    fig = px.pie(sentiment_counts, names="sentiment", values="count",
                 color="sentiment", color_discrete_map=color_map)
    fig.update_layout(margin=dict(t=0, b=0, l=0, r=0))
    st.plotly_chart(fig, use_container_width=True)

with right:
    st.subheader("Sentiment over time")
    monthly = (
        filtered.groupby([filtered["submitted_at"].dt.to_period("M"), "sentiment_label"])
        .size()
        .reset_index(name="count")
    )
    monthly["submitted_at"] = monthly["submitted_at"].astype(str)
    fig2 = px.bar(monthly, x="submitted_at", y="count", color="sentiment_label",
                  color_discrete_map=color_map, barmode="stack")
    fig2.update_layout(xaxis_title="", yaxis_title="Responses")
    st.plotly_chart(fig2, use_container_width=True)

st.divider()

# ── Response explorer ──────────────────────────────────────────────────────
st.subheader(f"Responses ({len(filtered):,} shown)")

for _, row in filtered.head(50).iterrows():
    badge_color = {"positive": "green", "neutral": "gray", "negative": "red"}.get(row["sentiment_label"], "gray")
    with st.expander(f":{badge_color}[{row['sentiment_label'].upper()}]  ·  {row['submitted_at'].strftime('%b %d, %Y')}"):
        st.write(f"**Response:** {row['answer_text']}")
        if pd.notna(row.get("answer_summary")):
            st.caption(f"Summary: {row['answer_summary']}")
        st.caption(f"Sentiment score: {row['sentiment_score']:.3f}")

if len(filtered) > 50:
    st.info(f"Showing 50 of {len(filtered)} responses. Use filters to narrow down.")
