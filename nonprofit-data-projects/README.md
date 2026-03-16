# nonprofit-data-projects

Three data engineering projects I built for nonprofits in my spare time using tools I work with daily at my job — Snowflake, Streamlit, dbt, Python. No special budget. No enterprise licenses. Just the free tiers and some weekend hours.

I'm Ramya — Senior Data Engineer at T-Mobile. I spend my days building ELT pipelines and Snowflake data platforms at scale. One conversation with a nonprofit director who had three years of donor data sitting untouched in CSVs sent me down this path.

These aren't polished, production-grade apps. They're working projects. Take what's useful, adapt it, break it, improve it.

---

## Projects

| # | Project | Stack | What It Does |
|---|---------|-------|--------------|
| 1 | [Donor Dashboard](./project1-donor-dashboard) | Snowflake + Streamlit + dbt | Segment donors, track retention, surface top givers |
| 2 | [Donation Analytics](./project2-donation-analytics) | Snowflake + Azure ADF + Power BI | Unify 5 platforms, track recurring vs one-time, geo heatmap |
| 3 | [Community Survey Analysis](./project3-survey-analysis) | Snowflake Cortex AI + Streamlit | Sentiment analysis on open-text responses, no-SQL explorer |

---

## Why I built these

Only 19% of nonprofits raise more than half their revenue digitally (NonProfit PRO, 2025). That's not a fundraising problem. That's a data problem.

The same pipeline I build for telecom at T-Mobile works just as well for a food bank. The same Streamlit dashboard I deploy for enterprise analytics can help a nonprofit director understand their community for the first time. The tools are the same. The cost difference is real.

---

## Prerequisites

- Snowflake account (free trial works for all three projects)
- Python 3.10+
- dbt Core (`pip install dbt-snowflake`)
- Streamlit (`pip install streamlit`)
- `.env` file with your Snowflake credentials (see `.env.example`)

---

## Setup

```bash
git clone https://github.com/nimmagadda-ramya/nonprofit-data-projects
cd nonprofit-data-projects
pip install -r requirements.txt
cp .env.example .env
# fill in your Snowflake credentials in .env
```

Each project has its own README with step-by-step setup.

---

## Questions / collaboration

If you're a nonprofit and want help setting any of this up — reach out on [LinkedIn](https://www.linkedin.com/in/nimmagadda-ramya). Happy to help.

If you're a data engineer who wants to contribute — PRs welcome.

---

*SnowPro Core Certified | SnowConvert Certified Developer | 8+ years data engineering*
