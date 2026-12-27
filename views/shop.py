"""The storefront: a separate website look with its own top menu."""

from __future__ import annotations

import streamlit as st

from ui import components, state

PRODUCTS = [
    {
        "id": "nova",
        "name": "Nova Headphones",
        "price": 129.0,
        "category": "Audio",
        "art": "headphones",
        "blurb": "Over-ear, wireless, 40 hour battery.",
    },
    {
        "id": "pulse",
        "name": "Pulse Watch",
        "price": 179.0,
        "category": "Wearables",
        "art": "watch",
        "blurb": "Heart rate, GPS and a week of charge.",
    },
    {
        "id": "snap",
        "name": "Snap Mini Camera",
        "price": 219.0,
        "category": "Creator",
        "art": "camera",
        "blurb": "Pocket size with 4K video.",
    },
    {
        "id": "boom",
        "name": "Ember Speaker",
        "price": 89.0,
        "category": "Audio",
        "art": "speaker",
        "blurb": "Room-filling sound, splash resistant.",
    },
    {
        "id": "keys",
        "name": "Glow Keyboard",
        "price": 109.0,
        "category": "Creator",
        "art": "keyboard",
        "blurb": "Mechanical keys with orange backlight.",
    },
    {
        "id": "buds",
        "name": "Arc Earbuds",
        "price": 69.0,
        "category": "Audio",
        "art": "earbuds",
        "blurb": "Light, clear and always in the case.",
    },
]


def _launch() -> None:
    session = state.soc()
    if session.attack is None:
        session.launch()


def render() -> None:
    session = state.soc()
    st.session_state.setdefault("cart", {})
    result = components.shop(
        {
            "products": PRODUCTS,
            "cart": st.session_state.cart,
            "attack": session.attack.replace("_", " ") if session.attack else None,
            "outage": session.outage,
        },
        on_cart_change=lambda: None,
        on_go_change=lambda: None,
        on_launch_change=_launch,
    )
    if result.cart is not None:
        st.session_state.cart = dict(result.cart)
    if result.go:
        st.switch_page(st.session_state.pages[result.go])

    if st.session_state.get("auto_incident") and session.attack is None:
        st.session_state.auto_armed = False

        @st.fragment(run_every="15s")
        def auto() -> None:
            if st.session_state.auto_armed:
                _launch()
                st.rerun()
            st.session_state.auto_armed = True

        auto()
