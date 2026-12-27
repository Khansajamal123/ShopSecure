"""Reproducible synthetic record generator that resamples the teaching CSV.

Records are drawn (with replacement) from the rows of each label, so every
generated feature follows the dataset's own per-label distribution.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from core.config import ATTACK_TYPES, FEATURE_COLUMNS, RANDOM_SEED, SOURCE_LABELS
from core.data import load_dataset


class TrafficGenerator:
    """Generate synthetic flow records per label. No network traffic is sent."""

    def __init__(
        self, seed: int = RANDOM_SEED, dataset: pd.DataFrame | None = None
    ) -> None:
        self.dataset = dataset if dataset is not None else load_dataset()
        self.rng = np.random.default_rng(seed)
        self.profiles = {
            str(label): group[list(FEATURE_COLUMNS)].reset_index(drop=True)
            for label, group in self.dataset.groupby("label", sort=True)
        }

    def make_frame(self, label: str, count: int = 80) -> pd.DataFrame:
        """Return `count` records for one label as a DataFrame."""
        if label not in self.profiles:
            raise ValueError(f"Unsupported simulated profile: {label}")
        if count < 0:
            raise ValueError("count cannot be negative")
        profile = self.profiles[label]
        rows = self.rng.integers(0, len(profile), size=count)
        frame = profile.iloc[rows].reset_index(drop=True)
        frame["label"] = label
        return frame

    def make_records(self, label: str, count: int = 80) -> list[dict[str, object]]:
        """Return records as dictionaries with a fictional demo source."""
        records = self.make_frame(label, count).to_dict("records")
        for index, record in enumerate(records):
            source = SOURCE_LABELS[int(self.rng.integers(len(SOURCE_LABELS)))]
            record["source"] = source["address"]
            record["source_name"] = source["name"]
            record["record_index"] = index
        return records

    def attack_types(self) -> tuple[str, ...]:
        return ATTACK_TYPES


ATTACK_PROFILES = {label: {"label": label} for label in ("BENIGN", *ATTACK_TYPES)}

_default: TrafficGenerator | None = None


def make_records(
    label: str, count: int = 80, generator: TrafficGenerator | None = None
) -> list[dict[str, object]]:
    """Compatibility function for existing callers."""
    global _default
    if generator is None:
        _default = _default or TrafficGenerator()
        generator = _default
    return generator.make_records(label, count)
