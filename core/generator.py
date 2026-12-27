"""Reproducible empirical synthetic record generator."""

from __future__ import annotations

import random
from dataclasses import dataclass

import pandas as pd

from core.config import ATTACK_TYPES, FEATURE_COLUMNS, RANDOM_SEED, SOURCE_LABELS
from core.data import load_dataset


@dataclass(frozen=True)
class Profile:
    label: str
    frame: pd.DataFrame


class TrafficGenerator:
    """Generate batches using empirical per-label feature distributions."""

    def __init__(
        self, seed: int = RANDOM_SEED, dataset: pd.DataFrame | None = None
    ) -> None:
        self.dataset = dataset if dataset is not None else load_dataset()
        self.base_seed = seed
        self.random = random.Random(seed)
        self.profiles = {
            label: Profile(label=label, frame=group)
            for label, group in self.dataset.groupby("label", sort=True)
        }

    def make_records(self, label: str, count: int = 80) -> list[dict[str, object]]:
        if label not in self.profiles:
            raise ValueError(f"Unsupported simulated profile: {label}")
        if count < 0:
            raise ValueError("count cannot be negative")

        profile = self.profiles[label]
        records: list[dict[str, object]] = []
        for index in range(count):
            sampled = profile.frame[list(FEATURE_COLUMNS)].sample(
                n=1, random_state=self.random.randrange(2**32)
            ).iloc[0]
            record: dict[str, object] = {
                column: self._clean_value(column, sampled[column])
                for column in FEATURE_COLUMNS
            }
            record["label"] = label
            record["source"] = SOURCE_LABELS[
                self.random.randrange(len(SOURCE_LABELS))
            ]["address"]
            record["source_name"] = SOURCE_LABELS[
                SOURCE_LABELS.index(
                    next(
                        item
                        for item in SOURCE_LABELS
                        if item["address"] == record["source"]
                    )
                )
            ]["name"]
            record["record_index"] = index
            records.append(record)
        return records

    @staticmethod
    def _clean_value(column: str, value: object) -> int | float:
        if column in {"protocol", "destination_port"}:
            return int(value)
        if column in {
            "total_fwd_packets",
            "total_bwd_packets",
            "total_bytes",
            "syn_flag_count",
            "ack_flag_count",
        }:
            return int(value)
        return round(float(value), 6)

    def attack_types(self) -> tuple[str, ...]:
        return ATTACK_TYPES


ATTACK_PROFILES = {
    label: {"label": label} for label in ("BENIGN", *ATTACK_TYPES)
}

DEFAULT_GENERATOR = TrafficGenerator()


def make_records(
    label: str, count: int = 80, generator: TrafficGenerator | None = None
) -> list[dict[str, object]]:
    """Compatibility function for existing callers."""

    return (generator or DEFAULT_GENERATOR).make_records(label, count)
