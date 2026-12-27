"""How good is the model, and where does it fail?"""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from core.analytics import model_evaluation
from core.clustering import compare_k_values
from core.mining import compare_models, robustness
from ui import nav, state, theme


@st.cache_data(show_spinner="Comparing k = 2 to 10...")
def _k_values():
    return pd.DataFrame(compare_k_values(state.data())).T.rename_axis("k").reset_index()


@st.cache_data(show_spinner="Comparing models...")
def _models():
    return compare_models(state.engine())


@st.cache_data(show_spinner="Running robustness tests...")
def _robust():
    return robustness(state.engine())


def render() -> None:
    engine = state.engine()
    nav.header(
        "Model Evaluation",
        "Measured on records the model did not train on",
        "K-Means, k = 6",
    )
    result = model_evaluation(engine.model, engine.test)
    a, b, c, d = st.columns(4)
    a.metric("Adjusted Rand Index", result["ari"])
    b.metric("Normalised Mutual Info", result["nmi"])
    c.metric("Anomaly threshold", f"{engine.threshold:.2f}")
    d.metric("Held-out records", f"{len(engine.test):,}")
    st.info(
        "Scores this high happen because the synthetic profiles are deliberately distinct. They do not show real-world detection performance."
    )

    tabs = st.tabs(
        [
            "Choosing k",
            "Label heatmap",
            "Model comparison",
            "Robustness",
            "Anomaly score",
        ]
    )
    with tabs[0]:
        table = _k_values()
        a, b = st.columns(2)
        for column, key, title in (
            (a, "inertia", "Elbow: within-cluster error"),
            (b, "silhouette", "Silhouette: separation"),
        ):
            with column:
                fig = px.line(table, x="k", y=key, markers=True, title=title)
                fig.add_vline(x=6, line_dash="dot", line_color=theme.RED)
                theme.plot(fig)
        st.write(
            "The error curve flattens after k = 6 and the silhouette score peaks there. Both use only the features, not the labels."
        )
    with tabs[1]:
        heat = pd.DataFrame(result["heatmap"]).T.fillna(0).sort_index()
        heat.index = [f"Cluster {i}" for i in heat.index]
        theme.plot(
            px.imshow(
                heat,
                text_auto=True,
                aspect="auto",
                color_continuous_scale=["#14060a", "#ff2d55", "#ffb020"],
            ),
            380,
        )
        st.write("Each row is a cluster. A clean cluster has one bright cell.")
    with tabs[2]:
        table = _models()
        st.dataframe(table.style.format(precision=4), hide_index=True, width="stretch")
        melted = table.melt(
            "model", ["precision", "recall", "F1", "false positive rate"]
        )
        theme.plot(
            px.bar(melted, x="variable", y="value", color="model", barmode="group"), 340
        )
        st.write(
            "The task is attack vs benign on the same held-out records. Cluster-to-label mapping uses training data only. K-Means stays the main method. Run times vary by machine."
        )
    with tabs[3]:
        table = _robust()
        st.dataframe(
            table.style.format(
                {"attack records caught": "{:.1%}", "benign records flagged": "{:.1%}"}
            ),
            hide_index=True,
            width="stretch",
        )
        worst = table.loc[table["attack records caught"].idxmin()]
        noisy = table.loc[table["benign records flagged"].idxmax()]
        st.write(
            f"Weakest detection: **{worst['scenario']}** ({worst['attack records caught']:.1%} caught). "
            f"Most false alarms: **{noisy['scenario']}** ({noisy['benign records flagged']:.1%} of benign records). "
            "These are perturbations of synthetic data; real evasive attacks can do far better against this model."
        )
    with tabs[4]:
        scores = engine.score(engine.test)
        frame = pd.DataFrame(
            {
                "distance to nearest centroid": scores["anomaly_score"],
                "label": engine.test["label"],
            }
        )
        fig = px.histogram(
            frame, x="distance to nearest centroid", color="label", nbins=80
        )
        fig.add_vline(
            x=engine.threshold,
            line_dash="dash",
            line_color="#fff",
            annotation_text="threshold",
        )
        theme.plot(fig, 360)
        st.write(
            "The threshold is the 99th percentile of benign training distances. It catches records unlike **any** cluster. "
            "A known attack sits close to its own cluster, so it is flagged by the cluster's name, not by this score."
        )
