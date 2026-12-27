"""Analytics for Phase 2 without Flask or Streamlit dependencies."""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.decomposition import PCA
from sklearn.metrics import (
    adjusted_rand_score,
    normalized_mutual_info_score,
)

from core.config import FEATURE_COLUMNS, RANDOM_SEED


def cluster_explorer(
    model: object, data: pd.DataFrame, limit: int = 1800
) -> dict[str, object]:
    """Create a PCA projection and post-hoc cluster/label summaries."""

    frame = data[list(FEATURE_COLUMNS)].copy()
    matrix = model.preprocessor.transform(frame)
    assignments = np.asarray(model.kmeans.predict(matrix), dtype=int)

    indices = np.arange(len(frame))
    if len(indices) > limit:
        rng = np.random.default_rng(RANDOM_SEED)
        indices = rng.choice(indices, size=limit, replace=False)

    projection = PCA(n_components=2, random_state=RANDOM_SEED).fit_transform(
        matrix[indices]
    )
    points = [
        {
            "x": round(float(projection[row, 0]), 4),
            "y": round(float(projection[row, 1]), 4),
            "cluster": int(assignments[index]),
            "label": str(data.iloc[index]["label"]),
        }
        for row, index in enumerate(indices)
    ]

    clusters: dict[str, object] = {}
    for cluster in sorted(np.unique(assignments)):
        rows = assignments == cluster
        cluster_frame = data.loc[rows, list(FEATURE_COLUMNS)]
        mix = data.loc[rows, "label"].value_counts().to_dict()
        clusters[str(int(cluster))] = {
            "size": int(rows.sum()),
            "averages": {
                column: round(float(cluster_frame[column].mean()), 4)
                for column in FEATURE_COLUMNS
            },
            "label_mix": mix,
        }

    return {"points": points, "clusters": clusters}


def model_evaluation(
    model: object, data: pd.DataFrame
) -> dict[str, object]:
    """Report unsupervised clustering quality and post-hoc label agreement."""

    matrix = model.preprocessor.transform(data[list(FEATURE_COLUMNS)])
    assignments = np.asarray(model.kmeans.predict(matrix), dtype=int)
    labels = data["label"].astype(str)

    heatmap: dict[str, dict[str, int]] = {}
    for cluster in sorted(np.unique(assignments)):
        mix = labels.iloc[np.flatnonzero(assignments == cluster)].value_counts()
        heatmap[str(int(cluster))] = {
            str(label): int(count) for label, count in mix.items()
        }

    return {
        "ari": round(float(adjusted_rand_score(labels, assignments)), 4),
        "nmi": round(float(normalized_mutual_info_score(labels, assignments)), 4),
        "heatmap": heatmap,
        "explanation": (
            "ARI and NMI compare post-hoc label agreement only; they do not "
            "change or train the unsupervised K-Means model."
        ),
    }


def anomaly_summary(
    model: object, data: pd.DataFrame
) -> dict[str, object]:
    """Derive an anomaly threshold from benign-record distances."""

    matrix = model.preprocessor.transform(data[list(FEATURE_COLUMNS)])
    benign_matrix = model.preprocessor.transform(
        data.loc[data["label"] == "BENIGN", list(FEATURE_COLUMNS)]
    )
    benign_assignments = model.kmeans.predict(benign_matrix)
    distances = np.linalg.norm(
        benign_matrix - model.kmeans.cluster_centers_[benign_assignments],
        axis=1,
    )
    threshold = float(np.percentile(distances, 95))

    all_assignments = model.kmeans.predict(matrix)
    all_distances = np.linalg.norm(
        matrix - model.kmeans.cluster_centers_[all_assignments],
        axis=1,
    )

    return {
        "threshold": round(threshold, 4),
        "benign_median": round(float(np.median(distances)), 4),
        "benign_p95": round(threshold, 4),
        "above_threshold": int(np.sum(all_distances > threshold)),
        "limits": (
            "This threshold is illustrative. It uses one percentile of synthetic "
            "benign distances and may miss novel attacks or flag unusual "
            "benign traffic."
        ),
    }


def explain_record(
    model: object, data: pd.DataFrame, record: dict[str, object]
) -> dict[str, object]:
    """Explain an alert by feature distance from the benign mean."""

    benign = data.loc[data["label"] == "BENIGN", list(FEATURE_COLUMNS)]
    benign_mean = benign.mean(numeric_only=True)
    frame = pd.DataFrame([record])[list(FEATURE_COLUMNS)].astype(float)
    difference = (frame.iloc[0] - benign_mean).abs()
    scale = benign.std(numeric_only=True).replace(0, 1)
    standardized = difference / scale
    ranked = standardized.sort_values(ascending=False).head(5)

    matrix = model.preprocessor.transform(frame)
    assignment = int(model.kmeans.predict(matrix)[0])
    centroid = model.kmeans.cluster_centers_[assignment]
    distance = float(np.linalg.norm(matrix[0] - centroid))

    return {
        "cluster": assignment,
        "distance_to_centroid": round(distance, 4),
        "top_features": [
            {
                "feature": feature,
                "standardized_distance": round(float(standardized[feature]), 4),
            }
            for feature in ranked.index
        ],
    }


def validate_uploaded_csv(
    frame: pd.DataFrame,
    max_rows: int = 10000,
) -> tuple[pd.DataFrame, list[str]]:
    """Validate in-memory upload shape and types."""

    errors: list[str] = []
    missing = [column for column in FEATURE_COLUMNS if column not in frame.columns]
    extra = [column for column in frame.columns if column not in FEATURE_COLUMNS]
    if missing:
        errors.append(f"Missing columns: {', '.join(missing)}")
    if extra:
        errors.append(
            f"Unexpected columns: {', '.join(extra)}; label is not required"
        )
    if len(frame) > max_rows:
        errors.append(f"Upload exceeds the {max_rows}-row limit")
    if frame.empty:
        errors.append("Upload contains no data rows")
    if missing:
        return frame, errors

    selected = frame[list(FEATURE_COLUMNS)].copy()
    for column in FEATURE_COLUMNS:
        selected[column] = pd.to_numeric(selected[column], errors="coerce")
    if selected.isna().any().any():
        errors.append("Features must be numeric and cannot contain missing values")
    return selected, errors
