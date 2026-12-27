"""Cached resources (shared, read-only) and per-user session state."""

from __future__ import annotations

import time

import streamlit as st

from core.data import load_dataset
from core.engine import Engine, build_engine
from core.soc import TICK_SECONDS, SocSession


@st.cache_data
def data():
    return load_dataset()


@st.cache_resource(show_spinner="Training K-Means on the synthetic dataset...")
def engine() -> Engine:
    return build_engine(data())


def soc() -> SocSession:
    if "soc" not in st.session_state:
        st.session_state.soc = SocSession(engine())
        st.session_state.last_tick = 0.0
    return st.session_state.soc


def advance() -> None:
    """Advance the simulation at most once per tick interval."""
    session = soc()
    now = time.monotonic()
    if session.live and now - st.session_state.last_tick >= TICK_SECONDS * 0.9:
        st.session_state.last_tick = now
        session.tick()


def signature() -> tuple:
    """Changes to this require a full page rerun (theme, siren, controls)."""
    s = soc()
    incident = s.current_incident
    return (
        s.attack,
        s.outage,
        s.demo_stage,
        tuple(s.defences.values()),
        (incident.number, incident.state) if incident else None,
    )
