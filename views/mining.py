"""The data-mining process, step by step."""

from __future__ import annotations

import plotly.express as px
import streamlit as st

from core.config import FEATURE_COLUMNS
from core.mining import (
    NUMERIC,
    association_rules,
    decision_tree,
    drift,
    preprocessing_comparison,
    quality_report,
)
from ui import nav, state, theme


@st.cache_data
def _preprocessing():
    return preprocessing_comparison(state.data())


@st.cache_data(show_spinner="Mining rules...")
def _rules(support: float, confidence: float):
    return association_rules(state.data(), support, confidence)


def render() -> None:
    data, engine, session = state.data(), state.engine(), state.soc()
    nav.header(
        "Data Mining Lab",
        "From raw records to patterns",
        f"{len(data):,} synthetic records",
    )
    st.html(
        '<div class="kpis">'
        + "".join(
            f'<div class="kpi"><small>Step {i}</small><b style="font-size:20px">{s}</b></div>'
            for i, s in enumerate(
                ("Understand", "Preprocess", "Mine patterns", "Evaluate and monitor"), 1
            )
        )
        + "</div>"
    )
    tabs = st.tabs(
        [
            "1. Data understanding",
            "2. Preprocessing",
            "3. Correlation",
            "4. Association rules",
            "5. Decision tree",
            "6. Drift",
        ]
    )
    with tabs[0]:
        counts = data["label"].value_counts()
        theme.plot(
            px.bar(
                x=counts.index, y=counts.values, labels={"x": "label", "y": "records"}
            ),
            280,
        )
        st.dataframe(quality_report(data), width="stretch")
        feature = st.selectbox(
            "Distribution of a feature", NUMERIC, index=NUMERIC.index("flow_packets_s")
        )
        theme.plot(
            px.box(
                data,
                x="label",
                y=feature,
                color="label",
                log_y=bool(data[feature].min() > 0),
            ),
            360,
        )
    with tabs[1]:
        st.markdown(
            "- **Log transform** on skewed counts and rates, so very large values do not dominate distance.\n"
            "- **One-hot encoding** for `protocol` and `destination_port`: they are categories, not quantities.\n"
            "- **Standard scaling** so every numeric feature has a comparable range.\n"
            "- **Labels removed** from model inputs."
        )
        st.dataframe(
            _preprocessing().style.format(precision=4), hide_index=True, width="stretch"
        )
    with tabs[2]:
        corr = data[NUMERIC].corr(method="spearman").round(2)
        theme.plot(
            px.imshow(
                corr,
                zmin=-1,
                zmax=1,
                aspect="auto",
                color_continuous_scale=["#4cc9f0", "#14060a", "#ff7a1a"],
            ),
            520,
        )
        st.caption(
            "Spearman rank correlation. Strongly correlated features carry overlapping information."
        )
    with tabs[3]:
        a, b = st.columns(2)
        support = a.slider("Minimum support", 0.05, 0.20, 0.08, 0.01)
        confidence = b.slider("Minimum confidence", 0.70, 1.00, 0.90, 0.01)
        rules = _rules(support, confidence)
        if rules.empty:
            st.html(
                '<div class="empty">No rules meet these thresholds. Lower support or confidence.</div>'
            )
        else:
            st.dataframe(rules, hide_index=True, width="stretch")
        st.caption(
            "Apriori-style mining of up to three conditions; numeric features are cut into low, mid and high thirds. Lift above 1 means the condition makes the label more likely."
        )
    with tabs[4]:
        text, accuracy = decision_tree(engine)
        st.metric("Held-out accuracy", f"{accuracy:.1%}")
        st.code(text, language="text")
        st.caption(
            "Supervised, so it uses labels. Shown to contrast classification with clustering; it is not part of detection."
        )
    with tabs[5]:
        st.markdown(
            f"Latest live window of **{len(session.batch)}** records compared with benign training traffic (Population Stability Index)."
        )
        table = drift(engine, session.batch[list(FEATURE_COLUMNS)])
        theme.plot(
            px.bar(
                table,
                x="feature",
                y="PSI",
                color="status",
                color_discrete_map={
                    "stable": "#32d583",
                    "watch": "#ffb020",
                    "drifted": "#ff2338",
                },
            ),
            320,
        )
        st.dataframe(table, hide_index=True, width="stretch")
        st.caption(
            "Above 0.1: watch. Above 0.25: drifted. Small windows make PSI noisy."
        )
