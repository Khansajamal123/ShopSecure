"""CSV and PDF session reports built in memory."""

from __future__ import annotations

import io

import pandas as pd
from reportlab.graphics.charts.barcharts import VerticalBarChart
from reportlab.graphics.shapes import Drawing
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table

from core.soc import SocSession

LIMITATION = (
    "Academic simulation with synthetic data. Results do not prove real-world "
    "detection performance."
)


def _safe(value: object) -> str:
    """Stop spreadsheet programs treating user text as a formula."""
    text = str(value)
    return f"'{text}" if text.startswith(("=", "+", "-", "@")) else text


def incident_rows(session: SocSession) -> list[dict[str, object]]:
    return [
        {
            "incident": i.ref,
            "attack": i.attack,
            "severity": i.severity,
            "state": i.state,
            "opened": i.opened_at,
            "time to detect (s)": i.detect_seconds,
            "time to recover (s)": i.recover_seconds,
            "peak packets/s": i.peak_pps,
            "notes": _safe(" | ".join(i.notes)),
        }
        for i in session.incidents
    ]


def csv_report(session: SocSession) -> str:
    out = io.StringIO()
    out.write(f"# {LIMITATION}\n\n# Metrics\n")
    pd.DataFrame([session.totals]).to_csv(out, index=False)
    out.write("\n# Incidents\n")
    pd.DataFrame(incident_rows(session)).to_csv(out, index=False)
    out.write("\n# Timeline\n")
    pd.DataFrame(session.events).to_csv(out, index=False)
    return out.getvalue()


def pdf_report(session: SocSession) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, title="ShopSecure Simulation Report")
    styles = getSampleStyleSheet()
    style = [
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#ffe4d1")),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#d0c4bd")),
    ]
    story = [
        Paragraph("ShopSecure Simulation Report", styles["Title"]),
        Paragraph(LIMITATION, styles["Italic"]),
        Spacer(1, 12),
        Paragraph("Session metrics", styles["Heading2"]),
        Table([list(session.totals), list(session.totals.values())], style=style),
    ]
    if session.incidents:
        rows = incident_rows(session)
        keys = [
            "incident",
            "attack",
            "severity",
            "state",
            "time to detect (s)",
            "time to recover (s)",
        ]
        story += [
            Paragraph("Incidents", styles["Heading2"]),
            Table(
                [keys] + [["-" if r[k] is None else r[k] for k in keys] for r in rows],
                style=style,
            ),
        ]
    if not session.scores.empty:
        counts = session.scores["cluster"].value_counts().sort_index()
        chart = VerticalBarChart()
        chart.x, chart.y, chart.width, chart.height = 30, 20, 400, 120
        chart.data = [counts.tolist()]
        chart.categoryAxis.categoryNames = [f"Cluster {c}" for c in counts.index]
        chart.valueAxis.valueMin = 0
        chart.bars[0].fillColor = colors.HexColor("#ff7a1a")
        drawing = Drawing(460, 160)
        drawing.add(chart)
        story += [Paragraph("Latest window by cluster", styles["Heading2"]), drawing]
    story += [
        Paragraph("Timeline (latest 25)", styles["Heading2"]),
        Table(
            [["time", "type", "message"]]
            + [[e["time"], e["type"], e["message"]] for e in session.events[:25]],
            style=style,
        ),
    ]
    doc.build(story)
    return buffer.getvalue()
