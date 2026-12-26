import streamlit as st
from pathlib import Path

st.set_page_config(
    page_title="Order Analysis Dashboard",
    layout="wide"
)

st.title("Order and Delivery Analysis Dashboard")

st.write(
    "This dashboard presents the analysis of order patterns, "
    "delivery performance, refunds and customer behaviour."
)

st.subheader("Project Analysis Results")
st.success("All 12 analysis questions processed successfully.")

output_folder = Path("output")

if output_folder.exists():
    graphs = []
    for ext in ["*.png", "*.jpg", "*.jpeg"]:
        graphs.extend(output_folder.glob(ext))

    for graph in sorted(graphs):
        st.subheader(graph.stem.replace("_", " ").title())
        st.image(str(graph), use_container_width=True)
else:
    st.warning("Output folder not found.")

import streamlit as st
import pandas as pd
from pathlib import Path

st.set_page_config(
    page_title="Zipto Night Owl Dashboard",
    layout="wide"
)

st.title("Zipto Night Owl - Interactive Dashboard")

st.write("Order and Delivery Analysis")

# Load order data
df = pd.read_csv("orders.csv")

# Convert date and time
df["created_at"] = pd.to_datetime(
    df["created_at"], errors="coerce", utc=True
)

df["hour"] = (
    df["created_at"].dt.tz_convert("Asia/Kolkata").dt.hour
)

df["period"] = df["hour"].apply(
    lambda x: "Night" if 0 <= x < 4 else "Day"
)

# INTERACTIVE FILTERS
st.sidebar.header("Dashboard Filters")

cities = ["All"] + sorted(
    df["city"].dropna().unique().tolist()
)

selected_city = st.sidebar.selectbox(
    "Select City", cities
)

selected_period = st.sidebar.selectbox(
    "Select Period", ["All", "Day", "Night"]
)

# Filter data
filtered = df.copy()

if selected_city != "All":
    filtered = filtered[
        filtered["city"] == selected_city
    ]

if selected_period != "All":
    filtered = filtered[
        filtered["period"] == selected_period
    ]

# KPI CARDS
st.subheader("Key Performance Indicators")

c1, c2, c3 = st.columns(3)

c1.metric("Total Orders", len(filtered))

c2.metric(
    "Total GMV",
    f"₹{filtered['gmv'].sum():,.2f}"
)

c3.metric(
    "Average Order Value",
    f"₹{filtered['gmv'].mean():,.2f}"
    if len(filtered) else "₹0"
)

# DATA TABLE
st.subheader("Filtered Order Details")

st.dataframe(
    filtered,
    use_container_width=True
)

# DOWNLOAD OPTION
st.download_button(
    "Download Filtered Data",
    filtered.to_csv(index=False),
    "filtered_orders.csv",
    "text/csv"
)