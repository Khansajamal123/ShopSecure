"""Thread-safe in-memory state for a single Flask demo session."""

from __future__ import annotations

import random
import threading
from copy import deepcopy
from datetime import datetime

from core.config import ATTACK_TYPES


def initial_state() -> dict[str, object]:
    return {
        "running": False,
        "attack_type": "BENIGN",
        "requests_per_second": 25,
        "server_load": 18,
        "total_records": 0,
        "normal_records": 0,
        "attack_records": 0,
        "customer_errors": 0,
        "alert_active": False,
        "last_clusters": {},
        "source_counts": {},
        "traffic_history": [],
        "defences": {
            "rate_limit": False,
            "source_block": False,
            "challenge": False,
        },
        "last_message": "System ready. No simulation running.",
        "last_trigger": "None",
        "scenario_number": 0,
        "recent_events": [],
    }


class SimulationStore:
    """Store state safely across concurrent Flask requests."""

    def __init__(self, random_seed: int = 42) -> None:
        self._lock = threading.RLock()
        self._state = initial_state()
        self._random = random.Random(random_seed)
        self._scenario_bag: list[str] = []

    def snapshot(self) -> dict[str, object]:
        with self._lock:
            return deepcopy(self._state)

    def update(self, values: dict[str, object]) -> dict[str, object]:
        with self._lock:
            self._state.update(values)
            return deepcopy(self._state)

    def reset(self) -> dict[str, object]:
        with self._lock:
            self._state = initial_state()
            self._scenario_bag.clear()
            return deepcopy(self._state)

    def add_event(
        self,
        event_type: str,
        message: str,
        attack_type: str = "BENIGN",
        trigger: str = "",
    ) -> dict[str, object]:
        event = {
            "time": datetime.now().strftime("%H:%M:%S"),
            "type": event_type,
            "attack_type": attack_type,
            "trigger": trigger,
            "message": message,
        }
        with self._lock:
            self._state["recent_events"].insert(0, event)
            del self._state["recent_events"][12:]
            return deepcopy(self._state)

    def next_attack_type(self) -> str:
        with self._lock:
            if not self._scenario_bag:
                self._scenario_bag = list(ATTACK_TYPES)
                self._random.shuffle(self._scenario_bag)
                previous = self._state.get("attack_type")
                if (
                    len(self._scenario_bag) > 1
                    and self._scenario_bag[-1] == previous
                ):
                    self._scenario_bag[0], self._scenario_bag[-1] = (
                        self._scenario_bag[-1],
                        self._scenario_bag[0],
                    )
            return self._scenario_bag.pop()

    def random_int(self, minimum: int, maximum: int) -> int:
        with self._lock:
            return self._random.randint(minimum, maximum)
