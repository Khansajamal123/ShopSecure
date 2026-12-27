"""Command Center: live simulation, detection and defence."""

from __future__ import annotations

import html
import math

import plotly.graph_objects as go
import streamlit as st

from core.config import ATTACK_TYPES
from core.soc import BOTNET, DEFENCES
from ui import components, nav, state, theme


def nice(text: str) -> str:
    return (
        text.replace("_", " ")
        .title()
        .replace("Syn", "SYN")
        .replace("Udp", "UDP")
        .replace("Http", "HTTP")
        .replace("Icmp", "ICMP")
        .replace("Dns", "DNS")
    )


def _controls() -> None:
    session = state.soc()
    with st.container(key="card_controls"):
        st.subheader("Launch a simulated attack")
        columns = st.columns(len(ATTACK_TYPES))
        for column, attack in zip(columns, ATTACK_TYPES, strict=True):
            column.button(
                nice(attack),
                key=f"a_{attack}",
                on_click=session.launch,
                args=(attack,),
                type="primary" if session.attack == attack else "secondary",
                width="stretch",
            )
        a, b, c, d = st.columns([1.3, 1, 1, 1], vertical_alignment="center")
        st.session_state.setdefault("source_mode", "Many (DDoS)")
        a.segmented_control(
            "Source",
            ["Many (DDoS)", "One (DoS)"],
            key="source_mode",
            label_visibility="collapsed",
        )
        session.single_source = st.session_state.source_mode == "One (DoS)"
        b.button(
            "Guided demo",
            on_click=session.start_demo,
            width="stretch",
            disabled=session.demo is not None,
        )
        c.button(
            "Recover",
            on_click=session.recover,
            width="stretch",
            disabled=session.attack is None,
        )
        d.button("Reset session", on_click=session.reset, width="stretch")
        st.markdown("**Simulated defences**")
        columns = st.columns(len(DEFENCES))
        for column, (name, label) in zip(columns, DEFENCES.items(), strict=True):
            st.session_state[f"d_{name}"] = session.defences[name]
            column.toggle(
                label,
                key=f"d_{name}",
                disabled=session.attack is None,
                on_change=lambda n=name: session.set_defence(
                    n, st.session_state[f"d_{n}"]
                ),
            )
        st.caption(
            "Defences only change simulation state. Their strengths are illustrative, not measured."
        )


def _traffic_chart(session) -> None:
    history = session.history
    x = [h["tick"] for h in history]
    fig = go.Figure()
    fig.add_scatter(
        x=x,
        y=[h["offered"] for h in history],
        name="Without defence",
        line={"color": "#ffd166", "dash": "dot", "width": 2},
    )
    fig.add_scatter(
        x=x,
        y=[h["pps"] for h in history],
        name="Reaching server",
        line={"color": theme.CRIMSON if session.attack else theme.ORANGE, "width": 3},
        fill="tozeroy",
    )
    fig.update_xaxes(title="simulation window")
    theme.plot(fig, 280)


def _live() -> None:
    session = state.soc()
    state.advance()
    if state.signature() != st.session_state.command_signature:
        st.rerun()
    latest = session.history[-1]
    attack = session.attack
    verdict = nice(session.verdict)
    active = list(session.sources)

    left, right = st.columns([1, 1])
    with left:
        components.scene("banner", {"attack": attack, "verdict": verdict}, "banner")
    with right:
        components.scene(
            "globe",
            {
                "attack": attack,
                "sources": active,
                "mitigation": session.mitigation,
                "outage": session.outage,
            },
            "globe",
        )

    kpis = (
        ("Packets / sec (per flow)", f"{latest['pps']:.0f}"),
        ("Records flagged", f"{latest['flagged']:.0f}%"),
        ("Server load (illustrative)", f"{latest['load']:.0f}%"),
        ("Records blocked", f"{session.totals['blocked']:,}"),
    )
    st.html(
        '<div class="kpis">'
        + "".join(
            f'<div class="kpi"><small>{k}</small><b>{v}</b></div>' for k, v in kpis
        )
        + "</div>"
    )

    left, right = st.columns([1.6, 1])
    with left, st.container(key="card_traffic", height="stretch"):
        st.subheader("Live traffic")
        _traffic_chart(session)
    with right, st.container(key="card_why", height="stretch"):
        st.subheader("What differs from normal")
        if not attack:
            st.html(
                '<div class="empty">Traffic looks normal. Launch an attack to see which features move.</div>'
            )
        else:
            flagged = session.batch[session.scores["flagged"].to_numpy()]
            why = session.engine.explain(flagged) if len(flagged) else []
            st.html(
                "".join(
                    f'<span class="muted">{f.replace("_", " ")} ({z:+.1f} std. dev.)</span>'
                    f'<div class="bar"><i style="width:{min(100, 100 * math.log1p(abs(z)) / math.log1p(100)):.0f}%"></i></div>'
                    for f, z in why
                )
                or '<div class="empty">Blocked before scoring.</div>'
            )

    left, right = st.columns([1.6, 1])
    with left, st.container(key="card_sources", height="stretch"):
        st.subheader("Attacker sources (simulated)")
        if session.sources:
            status = "Attacking" if session.outage else "Contained"
            places = {b[0]: b[1] for b in BOTNET}
            st.html(
                '<div class="scroll"><table class="tbl"><tr><th>IP address</th><th>Location</th><th>Records</th><th>Status</th></tr>'
                + "".join(
                    f'<tr><td>{ip}</td><td>{places[ip]}</td><td>{n}</td><td style="color:var(--c)">{status}</td></tr>'
                    for ip, n in sorted(session.sources.items(), key=lambda i: -i[1])
                )
                + "</table></div>"
            )
        else:
            st.html('<div class="empty">No attack sources.</div>')
        st.caption(
            "Fictional data using IP ranges reserved for documentation. Real sources are often spoofed or hijacked machines."
        )
    with right, st.container(key="card_feed", height="stretch"):
        st.subheader("Event feed")
        st.html(
            '<div class="feed">'
            + "".join(
                f"<div><b>{e['type']}</b>{e['time']}  {html.escape(e['message'])}</div>"
                for e in session.events[:7]
            )
            + "</div>"
        )


def render() -> None:
    session = state.soc()
    if session.demo_stage:
        status = f"Guided demo: {session.demo_stage}"
    elif session.attack:
        status = (
            "Under simulated attack: " if session.outage else "Defence active: "
        ) + nice(session.attack)
    else:
        status = "All systems normal"
    nav.header("Command Center", "Simulated live traffic scored by K-Means", status)
    st.session_state.command_signature = state.signature()
    _controls()
    st.fragment(_live, run_every="2s" if session.live else None)()
    left, right = st.columns(2)
    with left, st.container(key="card_dos"):
        st.markdown(
            "**DoS: denial of service**\n\n- One source\n- Smaller traffic volume\n- Easier to trace and block"
        )
    with right, st.container(key="card_ddos"):
        st.markdown(
            "**DDoS: distributed denial of service**\n\n- Many hijacked machines (a botnet)\n- Much larger traffic volume\n- Harder to block, needs layered defence"
        )
