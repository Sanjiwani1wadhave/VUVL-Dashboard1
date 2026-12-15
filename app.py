import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path

st.set_page_config(
    page_title="VUVL Dashboard",
    page_icon="⚡",
    layout="wide"
)

st.title("⚡ VUVL Dashboard")
st.caption("Electricity Consumer Complaint Analysis")

# Load dataset
@st.cache_data
def load_data():
    file = Path("dockets_combined.csv")
    if not file.exists():
        return pd.DataFrame()

    df = pd.read_csv(file)
    df.columns = df.columns.str.strip()

    df["LOGGED_AT"] = pd.to_datetime(
        df["LOGGED_AT"], format="mixed",
        dayfirst=True, errors="coerce"
    )

    df["CLOSED_AT"] = pd.to_datetime(
        df["CLOSED_AT"], format="mixed",
        dayfirst=True, errors="coerce"
    )

    for col in ["NATURE", "SUBDIVISION", "STATUS", "MODE"]:
        df[col] = df[col].fillna("Unknown").astype(str).str.strip()

    df["STATUS"] = df["STATUS"].str.upper()
    df["NATURE"] = df["NATURE"].str.upper()
    df["SUBDIVISION"] = df["SUBDIVISION"].str.upper()

    df["DATE"] = df["LOGGED_AT"].dt.date

    df["RESOLUTION_HOURS"] = (
        df["CLOSED_AT"] - df["LOGGED_AT"]
    ).dt.total_seconds() / 3600

    return df

df = load_data()

if df.empty:
    st.error("Dataset not found. Check CSV file in GitHub.")
    st.stop()

# Sidebar filters
st.sidebar.header("Dashboard Filters")

valid_dates = df["DATE"].dropna()

if not valid_dates.empty:
    date_range = st.sidebar.date_input(
        "Select Date Range",
        value=(valid_dates.min(), valid_dates.max())
    )

    if isinstance(date_range, tuple) and len(date_range) == 2:
        start, end = date_range
        df = df[
            df["DATE"].between(start, end)
        ]

nature_options = sorted(df["NATURE"].unique())
area_options = sorted(df["SUBDIVISION"].unique())
status_options = sorted(df["STATUS"].unique())

selected_nature = st.sidebar.multiselect(
    "Complaint Category", nature_options
)

selected_area = st.sidebar.multiselect(
    "Area / Subdivision", area_options
)

selected_status = st.sidebar.multiselect(
    "Complaint Status", status_options
)

if selected_nature:
    df = df[df["NATURE"].isin(selected_nature)]

if selected_area:
    df = df[df["SUBDIVISION"].isin(selected_area)]

if selected_status:
    df = df[df["STATUS"].isin(selected_status)]

# KPI metrics
total = len(df)
closed = (df["STATUS"] == "CLOSED").sum()
open_cases = df["STATUS"].isin(
    ["OPEN", "IN PROGRESS"]
).sum()

resolution = df["RESOLUTION_HOURS"].dropna()
avg_resolution = (
    resolution.mean() if not resolution.empty else 0
)

c1, c2, c3, c4 = st.columns(4)

c1.metric("Total Complaints", f"{total:,}")
c2.metric("Closed Complaints", f"{closed:,}")
c3.metric("Open Complaints", f"{open_cases:,}")
c4.metric("Avg Resolution Hours", f"{avg_resolution:.2f}")

st.divider()

# Daily trend
st.subheader("📈 Daily Complaint Trend")

daily = (
    df.dropna(subset=["DATE"])
    .groupby("DATE")
    .size()
    .reset_index(name="Complaints")
)

if not daily.empty:
    fig = px.line(
        daily, x="DATE", y="Complaints",
        markers=True,
        title="Complaints Logged Per Day"
    )
    st.plotly_chart(fig, use_container_width=True)

# Category analysis
left, right = st.columns(2)

with left:
    st.subheader("Complaint Categories")
    category = (
        df.groupby("NATURE")
        .size()
        .reset_index(name="Count")
        .sort_values("Count", ascending=False)
    )

    fig = px.bar(
        category.head(10),
        x="Count", y="NATURE",
        orientation="h",
        title="Top 10 Complaint Categories"
    )
    st.plotly_chart(fig, use_container_width=True)

with right:
        st.subheader("Area-wise Complaints")

        areas = (
            df.groupby("SUBDIVISION")
            .size()
            .reset_index(name="Count")
            .sort_values("Count", ascending=False)
        )

        fig = px.bar(
            areas.head(10),
            x="SUBDIVISION", y="Count",
            title="Top 10 Areas"
        )
        st.plotly_chart(fig, use_container_width=True)

        # Ranked table
        st.subheader("🏆 Area-wise Complaint Ranking")

        ranking = (
            df.groupby("SUBDIVISION")
            .agg(
                Total_Complaints=("DOCKET_NO", "count"),
                Closed=("STATUS", lambda x: (x == "CLOSED").sum()),
                Open=("STATUS", lambda x: x.isin(
                    ["OPEN", "IN PROGRESS"]
                ).sum())
            )
        )
    )
    .reset_index()
    .sort_values("Total_Complaints", ascending=False)
)

ranking = (
            df.groupby("SUBDIVISION")
            .agg(
                Total_Complaints=("DOCKET_NO", "count"),
                Closed=("STATUS", lambda x: (x == "CLOSED").sum()),
                Open=("STATUS", lambda x: x.isin(
                    ["OPEN", "IN PROGRESS"]
                ).sum())
            )
            .reset_index()
            .sort_values("Total_Complaints", ascending=False)
        )

        ranking.insert(0, "Rank", range(1, len(ranking) + 1))

        st.dataframe(
            ranking,
            use_container_width=True,
            hide_index=True
        )

        # Status distribution
        st.subheader("Complaint Status Distribution")

        status_data = (
            df.groupby("STATUS")
            .size()
            .reset_index(name="Count")
        )

        fig = px.pie(
            status_data,
            names="STATUS",
            values="Count",
            hole=0.45
        )

        st.plotly_chart(fig, use_container_width=True)

# Data table
st.subheader("📋 Complaint Records")

display_cols = [
    "DOCKET_NO", "LOGGED_AT", "CLOSED_AT",
    "NATURE", "SUBDIVISION", "STATUS",
    "MODE", "CONS_CAT"
]

st.dataframe(
    df[display_cols],
    use_container_width=True,
    hide_index=True
)

# Download filtered data
st.download_button(
    "Download Filtered CSV",
    data=df.to_csv(index=False).encode("utf-8"),
    file_name="vuvl_filtered_data.csv",
    mime="text/csv"
)

st.caption("VUVL Dashboard | Complaint Analytics")
    fig…
