"""K-Means model loading and evaluation helpers."""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score

from core.config import FEATURE_COLUMNS, RANDOM_SEED
from core.preprocess import build_preprocessor


@dataclass(frozen=True)
class ClusteringModel:
    preprocessor: object
    kmeans: KMeans
    feature_columns: tuple[str, ...] = FEATURE_COLUMNS

    def fit(self, frame: pd.DataFrame) -> ClusteringModel:
        matrix = self.preprocessor.fit_transform(frame[list(FEATURE_COLUMNS)])
        self.kmeans.fit(matrix)
        return self

    def predict(self, frame: pd.DataFrame) -> list[int]:
        matrix = self.preprocessor.transform(frame[list(FEATURE_COLUMNS)])
        return [int(value) for value in self.kmeans.predict(matrix)]


def build_model(cluster_count: int = 6) -> ClusteringModel:
    return ClusteringModel(
        preprocessor=build_preprocessor(),
        kmeans=KMeans(
            n_clusters=cluster_count,
            random_state=RANDOM_SEED,
            n_init=20,
        ),
    )


def compare_k_values(
    frame: pd.DataFrame, minimum: int = 2, maximum: int = 10
) -> dict[int, dict[str, float]]:
    """Compare unsupervised cluster counts on the preprocessed dataset."""

    preprocessor = build_preprocessor()
    matrix = preprocessor.fit_transform(frame[list(FEATURE_COLUMNS)])
    results: dict[int, dict[str, float]] = {}
    for count in range(minimum, maximum + 1):
        model = KMeans(
            n_clusters=count,
            random_state=RANDOM_SEED,
            n_init=20,
        )
        labels = model.fit_predict(matrix)
        results[count] = {
            "inertia": float(model.inertia_),
            "silhouette": float(silhouette_score(matrix, labels)),
        }
    return results
