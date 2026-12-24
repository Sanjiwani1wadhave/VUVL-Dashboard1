import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path

# ---------------- PAGE CONFIG ----------------

st.set_page_config(
    page_title="VUVL Dashboard",
    page_icon="⚡",
    layout="wide"
)

st.title("⚡ VUVL Dashboard")
st.caption("Electricity Consumer Complaint Analysis")


# ---------------- LOAD DATA ----------------

@st.cache_data
def load_data():

    file = Path("dockets_combined_clean.csv")

    if not file.exists():
        return pd.DataFrame(), "Dataset file not found."

    try:
        df = pd.read_csv(file)
    except Exception as e:
        return pd.DataFrame(), f"CSV loading error: {e}"

    if df.empty:
        return pd.DataFrame(), "Dataset is empty."

    # Standardize column names
    df.columns = df.columns.str.strip().str.upper()

    # Required columns
    required_cols = ["LOGGED_AT", "STATUS"]

    missing = [
        col for col in required_cols
        if col not in df.columns
    ]

    if missing:
        return pd.DataFrame(), (
            f"Required columns missing: {missing}"
        )

    # Add optional columns if unavailable
    optional_cols = [
        "CLOSED_AT",
        "DOCKET_NO",
        "NATURE",
        "SUBDIVISION",
        "MODE",
        "CONS_CAT"
    ]

    for col in optional_cols:
        if col not in df.columns:
            df[col] = "Unknown"

    # Convert dates
    df["LOGGED_AT"] = pd.to_datetime(
        df["LOGGED_AT"],
        dayfirst=True,
        errors="coerce"
    )

    df["CLOSED_AT"] = pd.to_datetime(
        df["CLOSED_AT"],
        dayfirst=True,
        errors="coerce"
    )

    # Clean text columns
    text_cols = [
        "NATURE",
        "SUBDIVISION",
        "STATUS",
        "MODE",
        "CONS_CAT"
    ]

    for col in text_cols:
        df[col] = (
            df[col]
            .fillna("Unknown")
            .astype(str)
            .str.strip()
        )

    # Standardize values
    df["STATUS"] = df["STATUS"].str.upper()
    df["NATURE"] = df["NATURE"].str.upper()
    df["SUBDIVISION"] = df["SUBDIVISION"].str.upper()

    # Date column
    df["DATE"] = df["LOGGED_AT"].dt.date

    # Resolution time
    df["RESOLUTION_HOURS"] = (
        df["CLOSED_AT"] - df["LOGGED_AT"]
    ).dt.total_seconds() / 3600

    return df, None


df, error = load_data()

if error:
    st.error(error)
    st.info(
        "Make sure dockets_combined_clean.csv "
        "is in the same repository folder as app.py."
    )
    st.stop()


# ---------------- SIDEBAR FILTERS ----------------

st.sidebar.header("Dashboard Filters")

valid_dates = df["DATE"].dropna()

if not valid_dates.empty:

    date_range = st.sidebar.date_input(
        "Select Date Range",
        value=(
            valid_dates.min(),
            valid_dates.max()
        )
    )

    if isinstance(date_range, (tuple, list)):

        if len(date_range) == 2:
            start, end = date_range
            df = df[
                df["DATE"].between(start, end)
            ]

        elif len(date_range) == 1:
            df = df[df["DATE"] == date_range[0]]

    else:
        df = df[df["DATE"] == date_range]


nature_options = sorted(df["NATURE"].unique())
area_options = sorted(df["SUBDIVISION"].unique())
status_options = sorted(df["STATUS"].unique())


selected_nature = st.sidebar.multiselect(
    "Complaint Category",
    nature_options
)

selected_area = st.sidebar.multiselect(
    "Area / Subdivision",
    area_options
)

selected_status = st.sidebar.multiselect(
    "Complaint Status",
    status_options
)


if selected_nature:
    df = df[
        df["NATURE"].isin(selected_nature)
    ]

if selected_area:
    df = df[
        df["SUBDIVISION"].isin(selected_area)
    ]

if selected_status:
    df = df[
        df["STATUS"].isin(selected_status)
    ]


# ---------------- KPI METRICS ----------------

total = len(df)

closed = (
    df["STATUS"] == "CLOSED"
).sum()

open_cases = df["STATUS"].isin(
    ["OPEN", "IN PROGRESS"]
).sum()

resolution = df.loc[
    df["RESOLUTION_HOURS"] >= 0,
    "RESOLUTION_HOURS"
].dropna()

avg_resolution = (
    resolution.mean()
    if not resolution.empty
    else 0
)


c1, c2, c3, c4 = st.columns(4)

c1.metric(
    "Total Complaints",
    f"{total:,}"
)

c2.metric(
    "Closed Complaints",
    f"{closed:,}"
)

c3.metric(
    "Open Complaints",
    f"{open_cases:,}"
)

c4.metric(
    "Avg Resolution Hours",
    f"{avg_resolution:.2f}"
)

st.divider()


# ---------------- EMPTY FILTER CHECK ----------------

if df.empty:

    st.warning(
        "No complaint records found for the selected filters."
    )

    st.stop()


# ---------------- DAILY COMPLAINT TREND ----------------

st.subheader("📈 Daily Complaint Trend")

daily = (
    df.dropna(subset=["DATE"])
    .groupby("DATE")
    .size()
    .reset_index(name="Complaints")
    .sort_values("DATE")
)

if not daily.empty:

    fig = px.line(
        daily,
        x="DATE",
        y="Complaints",
        markers=True,
        title="Complaints Logged Per Day"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )


# ---------------- CATEGORY ANALYSIS ----------------

left, right = st.columns(2)


with left:

    st.subheader("Complaint Categories")

    category = (
        df.groupby("NATURE")
        .size()
        .reset_index(name="Count")
        .sort_values(
            "Count",
            ascending=False
        )
    )

    if not category.empty:

        fig = px.bar(
            category.head(10),
            x="Count",
            y="NATURE",
            orientation="h",
            title="Top 10 Complaint Categories"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )


with right:

    st.subheader("Area-wise Complaints")

    areas = (
        df.groupby("SUBDIVISION")
        .size()
        .reset_index(name="Count")
        .sort_values(
            "Count",
            ascending=False
        )
    )

    if not areas.empty:

        fig = px.bar(
            areas.head(10),
            x="SUBDIVISION",
            y="Count",
            title="Top 10 Areas"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )


# ---------------- AREA-WISE RANKING ----------------

st.subheader("🏆 Area-wise Complaint Ranking")

ranking = (
    df.groupby("SUBDIVISION")
    .agg(
        Total_Complaints=("STATUS", "size"),

        Closed=(
            "STATUS",
            lambda x: (x == "CLOSED").sum()
        ),

        Open=(
            "STATUS",
            lambda x: x.isin(
                ["OPEN", "IN PROGRESS"]
            ).sum()
        )
    )
    .reset_index()
    .sort_values(
        "Total_Complaints",
        ascending=False
    )
)

ranking.insert(
    0,
    "Rank",
    range(1, len(ranking) + 1)
)

st.dataframe(
    ranking,
    use_container_width=True,
    hide_index=True
)


# ---------------- STATUS DISTRIBUTION ----------------

st.subheader("Complaint Status Distribution")

status_data = (
    df.groupby("STATUS")
    .size()
    .reset_index(name="Count")
)

if not status_data.empty:

    fig = px.pie(
        status_data,
        names="STATUS",
        values="Count",
        hole=0.45
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )


# ---------------- COMPLAINT RECORDS ----------------

st.subheader("📋 Complaint Records")

# Only approved columns are displayed
safe_columns = [
    "DOCKET_NO",
    "LOGGED_AT",
    "CLOSED_AT",
    "NATURE",
    "SUBDIVISION",
    "STATUS",
    "MODE",
    "CONS_CAT"
]

available_cols = [
    col for col in safe_columns
    if col in df.columns
]

st.dataframe(
    df[available_cols],
    use_container_width=True,
    hide_index=True
)


# ---------------- DOWNLOAD FILTERED DATA ----------------

st.subheader("📥 Download Complaint Data")

# Export only approved columns.
# Names, phone numbers, email IDs and addresses
# are not included in this export.

export_df = df[available_cols].copy()

csv_data = export_df.to_csv(
    index=False
).encode("utf-8-sig")

st.download_button(
    label="Download Filtered CSV",
    data=csv_data,
    file_name="vuvl_filtered_data.csv",
    mime="text/csv"
)


# ---------------- FOOTER ----------------

st.divider()

st.caption(
    "VUVL Dashboard | Complaint Analytics"
)
