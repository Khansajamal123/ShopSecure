"""Sidebar menu for the dashboard pages."""

from __future__ import annotations

import streamlit as st

from ui.icons import data_uri

ITEMS = (
    ("shop", "Shop website", "bag"),
    ("command", "Command Center", "gauge"),
    ("incidents", "Incidents", "alert"),
    ("explorer", "Cluster Explorer", "scatter"),
    ("evaluation", "Model Evaluation", "check"),
    ("mining", "Data Mining Lab", "database"),
    ("analyse", "Analyse CSV", "upload"),
    ("learn", "Learn", "book"),
)


def sidebar_css(current: str) -> str:
    icons = "".join(
        f'.st-key-nav_{key} a::before{{-webkit-mask:url("{data_uri(icon)}") center/contain no-repeat;'
        f'mask:url("{data_uri(icon)}") center/contain no-repeat}}'
        for key, _, icon in ITEMS
    )
    return f"""
[data-testid="stSidebar"]{{background:#0d0407;border-right:1px solid var(--line)}}
[class*="st-key-nav_"] a{{padding:11px 14px;border-radius:12px;gap:12px;transition:background .2s}}
[class*="st-key-nav_"] a::before{{content:"";width:18px;height:18px;background:var(--m);flex:none}}
[class*="st-key-nav_"] a:hover{{background:#ffffff0d}}
.st-key-nav_{current} a{{background:linear-gradient(100deg,var(--c),var(--v))!important;box-shadow:var(--glow)}}
.st-key-nav_{current} a::before{{background:#fff}}
.brand{{font:700 21px "Space Grotesk";display:flex;gap:10px;align-items:center}}
.brand i{{width:26px;height:30px;background:linear-gradient(160deg,var(--c),var(--v));clip-path:polygon(50% 0,100% 18%,92% 72%,50% 100%,8% 72%,0 18%)}}
.brand small{{display:block;font:400 12px Inter;color:var(--m)}}
{icons}"""


def sidebar(pages: dict) -> None:
    with st.sidebar:
        st.html(
            '<div class="brand"><i></i><div>ShopSecure<small>Detect. Defend. Recover.</small></div></div>'
        )
        for key, label, _ in ITEMS:
            with st.container(key=f"nav_{key}"):
                st.page_link(pages[key], label=label, width="stretch")


def header(title: str, subtitle: str, status: str) -> None:
    st.html(
        f'<div class="pagehead"><div><h1>{title}</h1><p>{subtitle}</p></div>'
        f'<span class="pill">{status}</span></div>'
    )
