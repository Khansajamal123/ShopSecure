"""Preprocessing pipeline for the unsupervised K-Means model."""

from __future__ import annotations

from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from core.config import (
    CATEGORICAL_COLUMNS,
    NUMERIC_COLUMNS,
    SKEWED_LOG_COLUMNS,
)


def build_preprocessor() -> ColumnTransformer:
    """Build numeric and categorical preprocessing without label information."""

    numeric_columns = list(NUMERIC_COLUMNS)
    log_indices = [numeric_columns.index(column) for column in SKEWED_LOG_COLUMNS]
    numeric_pipeline = _NumericPipeline(log_indices)

    return ColumnTransformer(
        transformers=[
            ("numeric", numeric_pipeline, numeric_columns),
            (
                "categorical",
                OneHotEncoder(handle_unknown="ignore", sparse_output=False),
                list(CATEGORICAL_COLUMNS),
            ),
        ],
        remainder="drop",
        sparse_threshold=0,
    )


class _NumericPipeline(StandardScaler):
    """Apply log1p to selected skewed features before scaling."""

    def __init__(self, log_indices: list[int]) -> None:
        super().__init__()
        self.log_indices = log_indices

    def fit(self, x, y=None):
        import numpy as np
        from numpy import log1p

        transformed = np.asarray(x).copy()
        transformed[:, self.log_indices] = log1p(
            transformed[:, self.log_indices].clip(min=0)
        )
        return super().fit(transformed, y)

    def transform(self, x):
        import numpy as np
        from numpy import log1p

        transformed = np.asarray(x).copy()
        transformed[:, self.log_indices] = log1p(
            transformed[:, self.log_indices].clip(min=0)
        )
        return super().transform(transformed)

