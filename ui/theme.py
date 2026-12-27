"""Neon orange/red design tokens and page CSS."""

from __future__ import annotations

import plotly.express as px
import streamlit as st

ORANGE, RED, CRIMSON, GREEN, AMBER = (
    "#ff7a1a",
    "#ff2d55",
    "#ff2338",
    "#32d583",
    "#ffb020",
)
MUTED, TEXT = "#a8969b", "#eef4ff"
CLUSTER_COLORS = ["#ff7a1a", "#ff2d55", "#ffd166", "#b56cff", "#32d583", "#4cc9f0"]

px.defaults.color_discrete_sequence = CLUSTER_COLORS

BASE_CSS = """
@font-face{font-family:'Permanent Marker';font-weight:400;font-display:swap;src:url('app/static/fonts/marker.woff2') format('woff2')}
@font-face{font-family:'Space Grotesk';font-weight:500;font-display:swap;src:url('app/static/fonts/grotesk-500.woff2') format('woff2')}
@font-face{font-family:'Space Grotesk';font-weight:700;font-display:swap;src:url('app/static/fonts/grotesk-700.woff2') format('woff2')}
@font-face{font-family:'Inter';font-weight:400;font-display:swap;src:url('app/static/fonts/inter-400.woff2') format('woff2')}
@font-face{font-family:'Inter';font-weight:600;font-display:swap;src:url('app/static/fonts/inter-600.woff2') format('woff2')}
:root{--c:#ff7a1a;--v:#ff2d55;--m:#a8969b;--line:#ffffff1a;--r:22px;--s:8px;--glow:0 0 34px color-mix(in srgb,var(--c) 28%,transparent)}
.stApp{background:radial-gradient(900px 600px at 85% 0,#4a0712,transparent),radial-gradient(800px 600px at 0 70%,#33100a,transparent),#070103;font-family:Inter,system-ui,sans-serif}
h1,h2,h3,h4{font-family:"Space Grotesk",system-ui,sans-serif!important;letter-spacing:-.5px}
header[data-testid="stHeader"]{background:transparent}
[data-testid="stMainBlockContainer"]{padding:3rem 2rem 4rem;max-width:1400px}
[class*="st-key-card"]{background:linear-gradient(160deg,#ffffff10,#ffffff04);border:1px solid var(--line);border-radius:var(--r);padding:20px;backdrop-filter:blur(14px);transition:border-color .25s,box-shadow .25s;animation:ssin .4s ease both}
[class*="st-key-card"]:hover{border-color:var(--c);box-shadow:var(--glow)}
.stButton button,.stDownloadButton button{border-radius:12px;border:1px solid #ffffff22;background:#ffffff10;transition:transform .2s,box-shadow .2s,border-color .2s}
.stButton button:hover,.stDownloadButton button:hover{transform:translateY(-2px);border-color:var(--c);box-shadow:0 10px 28px color-mix(in srgb,var(--c) 40%,transparent);color:#fff}
.stButton button[kind="primary"]{background:linear-gradient(110deg,var(--c),var(--v));border-color:transparent;color:#fff}
.kpis{display:grid;grid-template-columns:repeat(4,1fr);gap:14px}
.kpi{border:1px solid var(--line);border-radius:18px;padding:16px 18px;background:linear-gradient(160deg,#ffffff10,#ffffff04)}
.kpi small{color:var(--m);font-size:12px}.kpi b{display:block;font:700 34px "Space Grotesk";color:var(--c);text-shadow:0 0 22px color-mix(in srgb,var(--c) 60%,transparent)}
.pill{display:inline-block;border:1px solid var(--c);color:var(--c);border-radius:99px;padding:6px 14px;font-size:13px;box-shadow:0 0 20px color-mix(in srgb,var(--c) 40%,transparent)}
.pagehead{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;border-bottom:1px solid var(--line);padding-bottom:14px;margin-bottom:6px}
.pagehead h1{font-size:30px;margin:0;padding:0}.pagehead p{margin:0;color:var(--m);font-size:14px}
.tbl{width:100%;border-collapse:collapse;font-size:13px}.tbl th{color:var(--m);font-weight:500}.tbl td,.tbl th{text-align:left;padding:8px;border-bottom:1px solid #ffffff12;border-left:0;border-right:0;border-top:0}
.scroll{overflow-x:auto}.muted{color:var(--m);font-size:13px}
.bar{height:8px;border-radius:9px;background:#ffffff12;margin:6px 0 14px}.bar i{display:block;height:100%;border-radius:9px;background:linear-gradient(90deg,var(--c),var(--v));animation:ssgrow .4s ease both}
.feed div{padding:8px 0;border-bottom:1px solid #ffffff12;font-size:13px;animation:ssin .4s both}.feed b{color:var(--c);margin-right:8px;font-size:12px}
.empty{border:1px dashed #ffffff30;border-radius:16px;padding:28px;text-align:center;color:var(--m)}
.st-key-atkflash{position:fixed;inset:0;pointer-events:none;box-shadow:inset 0 0 130px #ff233877;z-index:99;animation:ssbreathe 2.4s ease-in-out infinite;height:100vh}
@keyframes ssin{from{opacity:0;transform:translateY(14px)}}
@keyframes ssgrow{from{width:0}}
@keyframes ssbreathe{50%{opacity:.3}}
@media(max-width:850px){.kpis{grid-template-columns:1fr 1fr}[data-testid="stMainBlockContainer"]{padding:3rem 1rem}}
@media(prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}
"""


def apply(attacking: bool, extra: str = "") -> None:
    """Inject the theme; accent turns red while an attack is simulated."""
    alert = ":root{--c:#ff2338;--v:#ff6b4a}" if attacking else ""
    st.html(f"<style>{BASE_CSS}{alert}{extra}</style>")


def plot(fig, height: int = 320):
    """Render a Plotly figure with the shared dark style."""
    fig.update_layout(
        height=height,
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={"family": "Inter, sans-serif", "color": TEXT, "size": 12},
        margin={"l": 8, "r": 8, "t": 32, "b": 8},
        legend={"orientation": "h", "y": 1.14, "x": 0},
        colorway=CLUSTER_COLORS,
    )
    fig.update_xaxes(gridcolor="rgba(255,255,255,0.07)", zeroline=False)
    fig.update_yaxes(gridcolor="rgba(255,255,255,0.07)", zeroline=False)
    return st.plotly_chart(
        fig, width="stretch", theme=None, config={"displayModeBar": False}
    )
