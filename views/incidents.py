"""Incident management and session reports."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from core.reports import csv_report, incident_rows, pdf_report
from ui import nav, state

STATES = ["open", "acknowledged", "mitigated", "closed"]


def render() -> None:
    session = state.soc()
    nav.header(
        "Incidents",
        "Severity, state, notes and response times",
        f"{sum(i.state != 'closed' for i in session.incidents)} active",
    )
    if not session.incidents:
        st.html(
            '<div class="empty">No incidents yet. Launch an attack in the Command Center; an incident opens after two sliding windows stay above the alert threshold.</div>'
        )
        st.page_link(st.session_state.pages["command"], label="Go to Command Center")
    else:
        closed = [i for i in session.incidents if i.recover_seconds is not None]
        a, b, c = st.columns(3)
        a.metric("Incidents", len(session.incidents))
        b.metric(
            "Mean time to detect",
            f"{sum(i.detect_seconds for i in session.incidents) / len(session.incidents):.0f} s",
        )
        c.metric(
            "Mean time to recover",
            f"{sum(i.recover_seconds for i in closed) / len(closed):.0f} s"
            if closed
            else "-",
        )
        with st.container(key="card_table"):
            f1, f2 = st.columns(2)
            severity = f1.multiselect("Severity", ["critical", "high", "medium"])
            status = f2.multiselect("State", STATES)
            table = pd.DataFrame(incident_rows(session))
            if severity:
                table = table[table["severity"].isin(severity)]
            if status:
                table = table[table["state"].isin(status)]
            st.dataframe(table, hide_index=True, width="stretch")
        with st.container(key="card_work"):
            by_ref = {i.ref: i for i in session.incidents}
            ref = st.selectbox("Work on incident", list(by_ref)[::-1])
            incident = by_ref[ref]
            columns = st.columns(3)
            for column, (label, target) in zip(
                columns,
                (
                    ("Acknowledge", "acknowledged"),
                    ("Mark mitigated", "mitigated"),
                    ("Close and recover", "closed"),
                ),
                strict=True,
            ):
                if column.button(
                    label,
                    width="stretch",
                    disabled=STATES.index(incident.state) >= STATES.index(target),
                ):
                    if target == "closed" and incident is session.current_incident:
                        session.recover()
                    else:
                        incident.state = target
                    session.log("INCIDENT", f"{incident.ref} {target}")
                    st.rerun()
            with st.form("note", clear_on_submit=True):
                note = st.text_area("Analyst note", max_chars=500)
                if st.form_submit_button("Add note") and note.strip():
                    incident.notes.append(note.strip())
                    st.rerun()
            for text in incident.notes:
                st.text(f"• {text}")
    with st.container(key="card_report"):
        st.subheader("Session report")
        a, b = st.columns(2)
        a.download_button(
            "Download CSV report",
            csv_report(session),
            "shopsecure-report.csv",
            "text/csv",
            width="stretch",
            on_click="ignore",
        )
        b.download_button(
            "Download PDF report",
            pdf_report(session),
            "shopsecure-report.pdf",
            "application/pdf",
            width="stretch",
            on_click="ignore",
        )
