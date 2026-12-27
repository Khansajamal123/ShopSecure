"""Cluster an uploaded CSV. Files stay in memory only."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from core.analytics import validate_uploaded_csv
from core.config import FEATURE_COLUMNS
from ui import nav, state, theme


def render() -> None:
    engine = state.engine()
    nav.header(
        "Analyse CSV",
        "Upload records with the same 13 features",
        "Nothing is saved to disk",
    )
    sample = engine.test[list(FEATURE_COLUMNS)].sample(50, random_state=1)
    st.download_button(
        "Download a sample file to try",
        sample.to_csv(index=False),
        "sample.csv",
        "text/csv",
    )
    upload = st.file_uploader("CSV file (up to 1 MB, 10,000 rows)", type="csv")
    if upload is None:
        st.html('<div class="empty">No file yet.</div>')
        return
    if upload.size > 1_000_000:
        st.error("CSV file exceeds the 1 MB limit.")
        return
    try:
        frame = pd.read_csv(upload)
    except (ValueError, UnicodeDecodeError) as error:
        st.error(f"Could not read this CSV: {error}")
        return
    if "label" in frame.columns:
        frame = frame.drop(columns="label")
        st.info("The label column was removed; it is never a model input.")
    frame, errors = validate_uploaded_csv(frame)
    if errors:
        st.error(". ".join(errors))
        return
    with st.spinner("Scoring..."):
        result = pd.concat([frame.reset_index(drop=True), engine.score(frame)], axis=1)
    a, b, c = st.columns(3)
    a.metric("Records", f"{len(result):,}")
    b.metric("Flagged", f"{result['flagged'].mean():.0%}")
    c.metric("Unusual (beyond threshold)", int(result["novel"].sum()))
    counts = result["pattern"].value_counts()
    theme.plot(
        px.bar(
            x=counts.index,
            y=counts.values,
            labels={"x": "cluster pattern", "y": "records"},
        ),
        300,
    )
    st.dataframe(result, hide_index=True, width="stretch")
    st.download_button(
        "Download results",
        result.to_csv(index=False),
        "shopsecure-clusters.csv",
        "text/csv",
    )
    st.caption(
        "Academic simulation. These results do not prove real-world detection performance."
    )
