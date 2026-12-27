"""PCA view of the clusters, with the latest live window overlaid."""

from __future__ import annotations

import numpy as np
import plotly.graph_objects as go
import streamlit as st

from core.config import FEATURE_COLUMNS, RANDOM_SEED
from ui import nav, state, theme


@st.cache_data
def _points():
    engine = state.engine()
    sample = engine.train.sample(1800, random_state=RANDOM_SEED)
    xy = engine.project(sample)
    return xy, engine.score(sample)["cluster"].to_numpy()


def render() -> None:
    session, engine = state.soc(), state.engine()
    nav.header(
        "Cluster Explorer",
        "Thirteen features projected to two dimensions with PCA",
        f"{engine.model.kmeans.n_clusters} clusters",
    )
    xy, clusters = _points()
    names = engine.cluster_names
    with st.container(key="card_scatter"):
        fig = go.Figure()
        for c, name in names.items():
            rows = clusters == c
            fig.add_scattergl(
                x=xy[rows, 0],
                y=xy[rows, 1],
                mode="markers",
                name=f"{c}: {name}",
                marker={"size": 6, "opacity": 0.6, "color": theme.CLUSTER_COLORS[c]},
            )
        live = engine.project(session.batch)
        fig.add_scattergl(
            x=live[:, 0],
            y=live[:, 1],
            mode="markers",
            name="Latest live window",
            marker={"size": 10, "symbol": "diamond-open", "color": "#ffffff"},
        )
        theme.plot(fig, 500)
        st.caption(
            "White diamonds are the newest simulated records. PCA flattens the data, so distances here are approximate."
        )

    centers = engine.project(engine.train)
    assigned = engine.score(engine.train)["cluster"].to_numpy()
    chosen = st.pills(
        "Inspect a cluster",
        list(names),
        default=0,
        format_func=lambda c: f"{c}: {names[c]}",
    )
    if chosen is None:
        return
    rows = assigned == chosen
    frame = engine.train[rows]
    a, b = st.columns([1.4, 1])
    with a, st.container(key="card_avg"):
        st.metric("Records in cluster (training split)", f"{int(rows.sum()):,}")
        summary = frame[list(FEATURE_COLUMNS)].mean().to_frame("cluster average")
        summary["all traffic average"] = engine.train[list(FEATURE_COLUMNS)].mean()
        st.dataframe(
            summary.drop(["protocol", "destination_port"]).round(2), width="stretch"
        )
    with b, st.container(key="card_mix"):
        st.markdown("**Label mix** (checked after clustering)")
        mix = frame["label"].value_counts()
        fig = go.Figure(go.Pie(labels=mix.index, values=mix.values, hole=0.65))
        theme.plot(fig, 300)
        centre = np.round(centers[rows].mean(axis=0), 2)
        st.caption(f"Cluster centre in PCA space: ({centre[0]}, {centre[1]})")
