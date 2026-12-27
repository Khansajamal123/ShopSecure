"""One card per attack type."""

from __future__ import annotations

import streamlit as st

from ui import nav

CARDS = {
    "SYN flood": (
        "Sends many TCP connection requests and never completes the handshake, filling the server's connection table.",
        "High SYN flag count, very few reply packets, short flows, port 80 or 443.",
        "SYN cookies, connection limits, upstream filtering.",
    ),
    "UDP flood": (
        "Fires large numbers of UDP datagrams to use up bandwidth and processing.",
        "UDP protocol, very high packet rate, almost no TCP flags.",
        "Rate limiting, dropping unused UDP ports, scrubbing services.",
    ),
    "HTTP flood": (
        "Many real-looking web requests that make the application do expensive work.",
        "Port 80, repeated requests, higher ACK counts, short idle times.",
        "Challenge pages, web application firewall, caching.",
    ),
    "ICMP flood": (
        "Overwhelms a target with ping (echo request) packets.",
        "ICMP protocol, port 0, extreme packet rate.",
        "Rate limit or filter ICMP at the network edge.",
    ),
    "DNS amplification": (
        "Small spoofed DNS queries make open resolvers send much larger answers to the victim.",
        "UDP port 53, large packets, many bytes per second.",
        "Source address validation, closing open resolvers, upstream mitigation.",
    ),
}


def render() -> None:
    nav.header(
        "Learn",
        "How each attack works, what gives it away and how to defend",
        "5 attack types",
    )
    columns = st.columns(2)
    for index, (name, (how, signs, defence)) in enumerate(CARDS.items()):
        with columns[index % 2], st.container(key=f"card_learn{index}"):
            st.subheader(name)
            st.markdown(
                f"**How it works.** {how}\n\n**Telltale features.** {signs}\n\n**Common defences.** {defence}"
            )
