"""ShopSecure Streamlit app:  streamlit run streamlit_app.py

Academic simulation of DDoS pattern discovery with K-Means. No traffic is sent.
"""

from __future__ import annotations

import streamlit as st

from ui import nav, state, theme
from ui.components import siren
from views import analyse, command, evaluation, explorer, incidents, learn, mining, shop

st.set_page_config(page_title="ShopSecure", layout="wide", initial_sidebar_state="auto")

VIEWS = {
    "shop": (shop, "Shop website"),
    "command": (command, "Command Center"),
    "incidents": (incidents, "Incidents"),
    "explorer": (explorer, "Cluster Explorer"),
    "evaluation": (evaluation, "Model Evaluation"),
    "mining": (mining, "Data Mining Lab"),
    "analyse": (analyse, "Analyse CSV"),
    "learn": (learn, "Learn"),
}
pages = {
    key: st.Page(module.render, title=title, url_path=key, default=key == "shop")
    for key, (module, title) in VIEWS.items()
}
st.session_state.pages = pages
current = st.navigation(list(pages.values()), position="hidden")
key = next(k for k, page in pages.items() if page.title == current.title)

# Streamlit drops widget values on pages that do not draw the widget; keep these.
st.session_state.setdefault("auto_incident", False)
st.session_state.setdefault("source_mode", "Many (DDoS)")
for widget_key in ("auto_incident", "source_mode"):
    st.session_state[widget_key] = st.session_state[widget_key]

session = state.soc()
is_shop = key == "shop"
theme.apply(
    session.attack is not None,
    '[data-testid="stSidebar"],[data-testid="stSidebarCollapsedControl"]{display:none}'
    '[data-testid="stMainBlockContainer"]{padding-top:2.5rem}'
    if is_shop
    else nav.sidebar_css(key),
)
if not is_shop:
    nav.sidebar(pages)
    with st.sidebar:
        siren(session.attack is not None and session.outage)
        st.toggle(
            "Auto incident on shop",
            key="auto_incident",
            help="Starts a random simulated incident while the shop is open.",
        )
        st.caption("Academic simulation. No network traffic is sent.")
    if session.outage:
        st.container(key="atkflash")

current.run()

# Keep the simulation moving on pages that do not draw live data themselves.
if session.live and key != "command":
    before = state.signature()

    @st.fragment(run_every="2s")
    def heartbeat() -> None:
        state.advance()
        if state.signature() != before:
            st.rerun()

    heartbeat()
