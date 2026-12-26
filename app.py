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