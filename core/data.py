"""Dataset loading and validation."""

from __future__ import annotations

import pandas as pd

from core.config import DATA_PATH, FEATURE_COLUMNS


def load_dataset() -> pd.DataFrame:
    """Load the unchanged synthetic CSV and validate its teaching schema."""

    frame = pd.read_csv(DATA_PATH)
    missing = set(FEATURE_COLUMNS) - set(frame.columns)
    if missing:
        raise ValueError(f"Dataset is missing required columns: {sorted(missing)}")
    if "label" not in frame.columns:
        raise ValueError("Dataset is missing the label column")
    if frame[list(FEATURE_COLUMNS)].isna().any().any():
        raise ValueError("Dataset contains missing feature values")
    return frame
