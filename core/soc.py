"""Per-user SOC simulation: traffic windows, detection, defence and incidents.

All values are simulation state. Nothing here touches a network.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

import numpy as np
import pandas as pd

from core.config import ATTACK_TYPES, RANDOM_SEED
from core.engine import Engine
from core.generator import TrafficGenerator

TICK_SECONDS = 2
WINDOW = 3  # sliding window length, in ticks
CONFIRM = 2  # windows over threshold needed to open an incident
ALERT_SHARE = 0.30
BATCH = 60

# Fictional sources using IP ranges reserved for documentation (RFC 5737).
BOTNET = (
    ("192.0.2.14", "New York, US", 40.7, -74.0),
    ("198.51.100.23", "Sao Paulo, BR", -23.5, -46.6),
    ("203.0.113.8", "London, UK", 51.5, -0.1),
    ("192.0.2.77", "Lagos, NG", 6.5, 3.4),
    ("198.51.100.90", "Moscow, RU", 55.7, 37.6),
    ("203.0.113.45", "Mumbai, IN", 19.0, 72.8),
    ("192.0.2.131", "Beijing, CN", 39.9, 116.4),
    ("198.51.100.201", "Sydney, AU", -33.9, 151.2),
)

DEFENCES = {
    "rate_limit": "Rate limiting",
    "source_block": "Source blocking",
    "challenge": "Challenge page",
}

# Illustrative share of attack records each control removes. Not measured.
EFFECT = {
    "rate_limit": dict.fromkeys(ATTACK_TYPES, 0.55),
    "source_block": {
        **dict.fromkeys(ATTACK_TYPES, 0.60),
        "DNS_AMPLIFICATION": 0.35,
    },
    "challenge": {**dict.fromkeys(ATTACK_TYPES, 0.10), "HTTP_FLOOD": 0.85},
}

DEMO_STAGES = (
    ("normal", 3),
    ("attack", 2),
    ("detection", 4),
    ("defence", 5),
    ("recovery", 4),
)


@dataclass
class Incident:
    number: int
    attack: str
    severity: str
    opened_at: str
    detect_seconds: int
    state: str = "open"
    recover_seconds: int | None = None
    peak_pps: int = 0
    notes: list[str] = field(default_factory=list)

    @property
    def ref(self) -> str:
        return f"INC-{self.number:03d}"


class SocSession:
    """State for one browser session."""

    def __init__(self, engine: Engine, seed: int = RANDOM_SEED) -> None:
        self.engine = engine
        self.generator = TrafficGenerator(seed, dataset=engine.test)
        self.rng = np.random.default_rng(seed)
        self.reset()

    def reset(self) -> None:
        self.attack: str | None = None
        self.single_source = False
        self.defences = dict.fromkeys(DEFENCES, False)
        self.tick_count = 0
        self.attack_tick = 0
        self.history: list[dict[str, float]] = []
        self.shares: list[float] = []
        self.over = 0
        self.incidents: list[Incident] = []
        self.events: list[dict[str, str]] = []
        self.batch = pd.DataFrame()
        self.scores = pd.DataFrame()
        self.sources: dict[str, int] = {}
        self.totals = {"records": 0, "flagged": 0, "blocked": 0}
        self.demo: int | None = None
        for _ in range(20):
            self.tick()
        self.totals = {"records": 0, "flagged": 0, "blocked": 0}
        self.log("SYSTEM", "Monitoring started")

    # ---- actions -----------------------------------------------------------
    def log(self, kind: str, message: str) -> None:
        self.events.insert(
            0,
            {
                "time": datetime.now().strftime("%H:%M:%S"),
                "type": kind,
                "message": message,
            },
        )
        del self.events[200:]

    def launch(self, attack: str | None = None) -> str:
        """Start a simulated attack profile. Random when none is given."""
        if attack is None:
            attack = str(self.rng.choice([a for a in ATTACK_TYPES if a != self.attack]))
        if attack not in ATTACK_TYPES:
            raise ValueError(f"Unsupported simulated attack: {attack}")
        self.attack = attack
        self.attack_tick = self.tick_count
        self.defences = dict.fromkeys(DEFENCES, False)
        self.over = 0
        self.log("ATTACK", f"Simulated {attack.replace('_', ' ')} started")
        return attack

    def set_defence(self, name: str, enabled: bool) -> None:
        if name not in DEFENCES:
            raise ValueError(f"Unknown defence: {name}")
        if self.defences[name] == enabled:
            return
        self.defences[name] = enabled
        self.log("DEFENCE", f"{DEFENCES[name]} {'enabled' if enabled else 'disabled'}")
        if enabled and self.current_incident:
            self.current_incident.state = "mitigated"

    def recover(self) -> None:
        if self.attack is None:
            return
        incident = self.current_incident
        if incident:
            incident.state = "closed"
            incident.recover_seconds = (
                self.tick_count - self.attack_tick
            ) * TICK_SECONDS
        self.attack = None
        self.defences = dict.fromkeys(DEFENCES, False)
        self.over = 0
        self.shares.clear()
        self.log("RECOVERY", "Normal simulated traffic restored")

    def start_demo(self) -> None:
        self.recover()
        self.demo = 0
        self.log("DEMO", "Guided demo started")

    @property
    def demo_stage(self) -> str | None:
        if self.demo is None:
            return None
        remaining = self.demo
        for name, length in DEMO_STAGES:
            if remaining < length:
                return name
            remaining -= length
        return None

    @property
    def live(self) -> bool:
        return self.attack is not None or self.demo is not None

    @property
    def current_incident(self) -> Incident | None:
        if self.incidents and self.incidents[-1].state != "closed":
            return self.incidents[-1]
        return None

    @property
    def mitigation(self) -> float:
        """Combined share of attack records removed by active controls."""
        if not self.attack:
            return 0.0
        remaining = 1.0
        for name, enabled in self.defences.items():
            if enabled:
                remaining *= 1 - EFFECT[name][self.attack]
        return 1 - remaining

    @property
    def outage(self) -> bool:
        """Whether the demo shop should show request errors."""
        return self.attack is not None and self.mitigation < 0.7

    # ---- simulation step ---------------------------------------------------
    def _demo_step(self) -> None:
        before = self.demo_stage
        self.demo = (self.demo or 0) + 1
        stage = self.demo_stage
        if stage == before:
            return
        if stage == "attack":
            self.launch("SYN_FLOOD")
        elif stage == "defence":
            self.set_defence("rate_limit", True)
            self.set_defence("source_block", True)
        elif stage == "recovery":
            self.recover()
        elif stage is None:
            self.demo = None
            self.log("DEMO", "Guided demo finished")

    def tick(self) -> None:
        """Score one window of synthetic records and update state."""
        if self.demo is not None:
            self._demo_step()
        self.tick_count += 1
        offered_attack = int(BATCH * 0.85) if self.attack else 0
        passed = int(round(offered_attack * (1 - self.mitigation)))
        parts = [self.generator.make_frame("BENIGN", BATCH - offered_attack)]
        if passed:
            parts.append(self.generator.make_frame(self.attack, passed))
        self.batch = pd.concat(parts, ignore_index=True)
        self.scores = self.engine.score(self.batch)

        share = float(self.scores["flagged"].mean())
        self.shares = [*self.shares, share][-WINDOW:]
        window_share = float(np.mean(self.shares))
        self.over = self.over + 1 if window_share >= ALERT_SHARE else 0

        pps = float(
            self.batch["flow_packets_s"].median()
            if share < 0.5
            else self.batch["flow_packets_s"].quantile(0.75)
        )
        offered = pps
        if self.attack:
            offered = float(
                self.generator.make_frame(self.attack, 40)["flow_packets_s"].median()
            )
            pps = offered * (1 - self.mitigation) + 35 * self.mitigation
        load = min(99.0, 16 + pps / 16)
        self.history.append(
            {
                "tick": self.tick_count,
                "pps": pps,
                "offered": offered,
                "flagged": share * 100,
                "load": load,
            }
        )
        del self.history[:-90]
        self.totals["records"] += len(self.batch)
        self.totals["flagged"] += int(self.scores["flagged"].sum())
        self.totals["blocked"] += offered_attack - passed

        self.sources = {}
        if self.attack and passed:
            pool = BOTNET[4:5] if self.single_source else BOTNET
            weights = self.rng.dirichlet(np.full(len(pool), 6.0))
            for source, count in zip(
                pool, self.rng.multinomial(passed, weights), strict=True
            ):
                self.sources[source[0]] = int(count)

        incident = self.current_incident
        if self.attack and incident is None and self.over >= CONFIRM:
            incident = Incident(
                number=len(self.incidents) + 1,
                attack=self.attack,
                severity="critical"
                if offered > 700
                else "high"
                if offered > 250
                else "medium",
                opened_at=datetime.now().strftime("%H:%M:%S"),
                detect_seconds=(self.tick_count - self.attack_tick) * TICK_SECONDS,
            )
            self.incidents.append(incident)
            self.log(
                "ALERT",
                f"{incident.ref} confirmed after {CONFIRM} windows "
                f"({window_share:.0%} of records flagged)",
            )
        if incident:
            incident.peak_pps = max(incident.peak_pps, int(offered))

    @property
    def verdict(self) -> str:
        """Most common attack pattern among flagged records in the last batch."""
        if self.scores.empty:
            return "BENIGN"
        flagged = self.scores[
            self.scores["flagged"] & (self.scores["pattern"] != "BENIGN")
        ]
        if len(flagged) < 0.2 * len(self.scores):
            return "BENIGN"
        return str(flagged["pattern"].mode().iloc[0])
