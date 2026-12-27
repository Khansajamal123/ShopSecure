"""Custom animated pieces built with st.components.v2."""

from __future__ import annotations

from pathlib import Path

import streamlit as st

ASSETS = Path(__file__).resolve().parent / "web"


def _read(name: str) -> str:
    return (ASSETS / name).read_text(encoding="utf-8")


_scene = st.components.v2.component(
    "ss_scene",
    html='<div class="wrap"></div>',
    css=_read("scene.css"),
    js=_read("scene.js"),
)
_siren = st.components.v2.component(
    "ss_siren",
    html="<button type='button'></button>",
    css=_read("siren.css"),
    js=_read("siren.js"),
)
_shop = st.components.v2.component(
    "ss_shop", html='<div id="shop"></div>', css=_read("shop.css"), js=_read("shop.js")
)


def scene(kind: str, data: dict, key: str) -> None:
    """kind is 'banner' (3D shield core) or 'globe' (attack map)."""
    _scene(data={"kind": kind, **data}, key=key)


def siren(active: bool) -> None:
    _siren(data={"active": active}, key="siren")


def shop(data: dict, **callbacks):
    return _shop(data=data, key="shopfront", **callbacks)
