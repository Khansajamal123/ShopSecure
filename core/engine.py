"""Fitted detection engine: K-Means plus post-hoc interpretation.

Labels are never model inputs. They are used only after fitting, on the
training split, to give each cluster a readable name, and on the held-out
split to evaluate.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.decomposition import PCA
from sklearn.model_selection import train_test_split

from core.clustering import ClusteringModel, build_model
from core.config import FEATURE_COLUMNS, RANDOM_SEED

log = logging.getLogger("shopsecure.engine")

FEATURES = list(FEATURE_COLUMNS)


@dataclass
class Engine:
    """Everything needed to score synthetic flow records."""

    model: ClusteringModel
    train: pd.DataFrame
    test: pd.DataFrame
    cluster_names: dict[int, str]
    threshold: float
    benign_mean: pd.Series
    benign_std: pd.Series
    pca: PCA

    def matrix(self, frame: pd.DataFrame) -> np.ndarray:
        return self.model.preprocessor.transform(frame[FEATURES])

    def score(self, frame: pd.DataFrame) -> pd.DataFrame:
        """Cluster, name, distance and flag for every record.

        A record is flagged when its cluster is mainly attack traffic in the
        training data, or when it is unusually far from every centroid.
        """
        distances = self.model.kmeans.transform(self.matrix(frame))
        cluster = distances.argmin(axis=1)
        nearest = distances.min(axis=1)
        name = np.array([self.cluster_names[int(c)] for c in cluster])
        novel = nearest > self.threshold
        return pd.DataFrame(
            {
                "cluster": cluster,
                "pattern": name,
                "anomaly_score": nearest,
                "novel": novel,
                "flagged": (name != "BENIGN") | novel,
            }
        )

    def explain(self, frame: pd.DataFrame, top: int = 5) -> list[tuple[str, float]]:
        """Features of a batch furthest from benign traffic, in std. deviations."""
        numeric = [c for c in FEATURES if c not in ("protocol", "destination_port")]
        z = (frame[numeric].median() - self.benign_mean[numeric]) / self.benign_std[
            numeric
        ]
        ranked = z.abs().sort_values(ascending=False).head(top).index
        return [(str(c), round(float(z[c]), 2)) for c in ranked]

    def project(self, frame: pd.DataFrame) -> np.ndarray:
        return self.pca.transform(self.matrix(frame))


def build_engine(data: pd.DataFrame, k: int = 6) -> Engine:
    """Fit on a 70% split with a fixed seed and derive post-hoc helpers."""
    train, test = train_test_split(
        data, test_size=0.3, random_state=RANDOM_SEED, stratify=data["label"]
    )
    model = build_model(k).fit(train)
    matrix = model.preprocessor.transform(train[FEATURES])
    clusters = model.kmeans.predict(matrix)
    labels = train["label"].to_numpy()
    names = {c: str(pd.Series(labels[clusters == c]).mode().iloc[0]) for c in range(k)}
    benign = train["label"].to_numpy() == "BENIGN"
    nearest = model.kmeans.transform(matrix[benign]).min(axis=1)
    benign_rows = train.loc[train["label"] == "BENIGN", FEATURES]
    log.info("Engine fitted: k=%s train=%s test=%s", k, len(train), len(test))
    return Engine(
        model=model,
        train=train.reset_index(drop=True),
        test=test.reset_index(drop=True),
        cluster_names=names,
        threshold=float(np.percentile(nearest, 99)),
        benign_mean=benign_rows.mean(),
        benign_std=benign_rows.std().replace(0, 1),
        pca=PCA(n_components=2, random_state=RANDOM_SEED).fit(matrix),
    )
