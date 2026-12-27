"""Data-mining analyses: exploration, rules, comparison, robustness and drift."""

from __future__ import annotations

import time
from itertools import combinations

import numpy as np
import pandas as pd
from sklearn.cluster import DBSCAN, KMeans
from sklearn.ensemble import IsolationForest
from sklearn.metrics import (
    adjusted_rand_score,
    normalized_mutual_info_score,
    precision_recall_fscore_support,
    silhouette_score,
)
from sklearn.mixture import GaussianMixture
from sklearn.neighbors import NearestNeighbors
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier, export_text

from core.config import ATTACK_TYPES, FEATURE_COLUMNS, RANDOM_SEED
from core.engine import Engine, build_engine

FEATURES = list(FEATURE_COLUMNS)
NUMERIC = [c for c in FEATURES if c not in ("protocol", "destination_port")]


def quality_report(data: pd.DataFrame) -> pd.DataFrame:
    """Per-feature data understanding table."""
    return pd.DataFrame(
        {
            "missing": data[FEATURES].isna().sum(),
            "unique": data[FEATURES].nunique(),
            "min": data[FEATURES].min(),
            "median": data[FEATURES].median(),
            "max": data[FEATURES].max(),
            "skew": data[FEATURES].skew().round(2),
        }
    )


def preprocessing_comparison(data: pd.DataFrame, k: int = 6) -> pd.DataFrame:
    """K-Means quality with naive scaling against the engineered pipeline."""
    from core.preprocess import build_preprocessor

    variants = {
        "Before: raw features, standard scaling": StandardScaler().fit_transform(
            data[FEATURES]
        ),
        "After: log transform + one-hot + scaling": build_preprocessor().fit_transform(
            data[FEATURES]
        ),
    }
    rows = []
    for name, matrix in variants.items():
        labels = KMeans(k, random_state=RANDOM_SEED, n_init=10).fit_predict(matrix)
        rows.append(
            {
                "pipeline": name,
                "silhouette": silhouette_score(
                    matrix, labels, sample_size=3000, random_state=RANDOM_SEED
                ),
                "ARI": adjusted_rand_score(data["label"], labels),
                "NMI": normalized_mutual_info_score(data["label"], labels),
            }
        )
    return pd.DataFrame(rows)


def association_rules(
    data: pd.DataFrame, min_support: float = 0.08, min_confidence: float = 0.9
) -> pd.DataFrame:
    """Apriori-style rules `conditions -> label` over discretised features.

    Numeric features are cut into low / mid / high thirds. Rules describe the
    synthetic dataset; they are not used by K-Means.
    """
    items: dict[str, np.ndarray] = {}
    for column in NUMERIC:
        bins = pd.qcut(data[column], 3, duplicates="drop")
        codes = bins.cat.codes.to_numpy()
        names = ["low", "mid", "high"] if len(bins.cat.categories) == 3 else None
        for code in range(len(bins.cat.categories)):
            level = names[code] if names else f"bin{code + 1}"
            items[f"{column}={level}"] = codes == code
    for column in ("protocol", "destination_port"):
        for value, share in data[column].value_counts(normalize=True).items():
            if share >= min_support:
                items[f"{column}={value}"] = (data[column] == value).to_numpy()

    total = len(data)
    base = data["label"].value_counts(normalize=True)
    frequent = {
        (name,): mask
        for name, mask in items.items()
        if mask.sum() >= min_support * total
    }
    singles = list(frequent)
    for size in (2, 3):
        previous = [key for key in frequent if len(key) == size - 1]
        for key, (item,) in ((a, b) for a in previous for b in singles):
            if item <= key[-1] or item.split("=")[0] in {k.split("=")[0] for k in key}:
                continue
            candidate = (*key, item)
            if any(sub not in frequent for sub in combinations(candidate, size - 1)):
                continue
            mask = frequent[key] & items[item]
            if mask.sum() >= min_support * total:
                frequent[candidate] = mask

    rules = []
    labels = data["label"].to_numpy()
    for label in base.index:
        hit = labels == label
        for key, mask in frequent.items():
            both = int((mask & hit).sum())
            support = both / total
            confidence = both / mask.sum()
            if support >= min_support / 2 and confidence >= min_confidence:
                rules.append(
                    {
                        "if": "  AND  ".join(key),
                        "then": label,
                        "support": round(support, 3),
                        "confidence": round(confidence, 3),
                        "lift": round(confidence / base[label], 2),
                        "length": len(key),
                    }
                )
    frame = pd.DataFrame(rules)
    if frame.empty:
        return frame
    return (
        frame.sort_values(
            ["length", "confidence", "support"], ascending=[True, False, False]
        )
        .groupby("then", sort=False)
        .head(4)
        .drop(columns="length")
        .reset_index(drop=True)
    )


def decision_tree(engine: Engine) -> tuple[str, float]:
    """A shallow supervised tree, shown only as a readable contrast to K-Means."""
    tree = DecisionTreeClassifier(max_depth=4, random_state=RANDOM_SEED)
    tree.fit(engine.train[FEATURES], engine.train["label"])
    accuracy = float(tree.score(engine.test[FEATURES], engine.test["label"]))
    return export_text(tree, feature_names=FEATURES), accuracy


def _binary(truth: np.ndarray, flagged: np.ndarray) -> dict[str, float]:
    precision, recall, f1, _ = precision_recall_fscore_support(
        truth, flagged, average="binary", zero_division=0
    )
    negatives = ~truth
    fpr = float((flagged & negatives).sum() / max(negatives.sum(), 1))
    return {
        "precision": float(precision),
        "recall": float(recall),
        "F1": float(f1),
        "false positive rate": fpr,
    }


def compare_models(engine: Engine) -> pd.DataFrame:
    """Attack-vs-benign detection on the same held-out records."""
    train_x, test_x = engine.matrix(engine.train), engine.matrix(engine.test)
    train_y = engine.train["label"].to_numpy()
    truth = engine.test["label"].to_numpy() != "BENIGN"
    rows = []

    def names_for(assignments: np.ndarray) -> dict[int, str]:
        return {
            int(c): pd.Series(train_y[assignments == c]).mode().iloc[0]
            for c in np.unique(assignments)
        }

    def add(name: str, note: str, run) -> None:
        start = time.perf_counter()
        flagged = run()
        rows.append(
            {
                "model": name,
                **_binary(truth, flagged),
                "seconds": time.perf_counter() - start,
                "how it flags": note,
            }
        )

    def kmeans() -> np.ndarray:
        model = KMeans(6, random_state=RANDOM_SEED, n_init=20).fit(train_x)
        names = names_for(model.labels_)
        return np.array([names[int(c)] != "BENIGN" for c in model.predict(test_x)])

    def gmm() -> np.ndarray:
        model = GaussianMixture(
            6, random_state=RANDOM_SEED, covariance_type="diag", reg_covar=1e-4
        ).fit(train_x)
        names = names_for(model.predict(train_x))
        return np.array(
            [names.get(int(c), "UNKNOWN") != "BENIGN" for c in model.predict(test_x)]
        )

    def dbscan() -> np.ndarray:
        model = DBSCAN(eps=2.2, min_samples=10).fit(train_x)
        core = model.core_sample_indices_
        names = names_for(model.labels_)
        near = NearestNeighbors(n_neighbors=1).fit(train_x[core])
        distance, index = near.kneighbors(test_x)
        labels = np.where(
            distance[:, 0] <= model.eps, model.labels_[core][index[:, 0]], -1
        )
        return np.array([c == -1 or names[int(c)] != "BENIGN" for c in labels])

    def forest() -> np.ndarray:
        model = IsolationForest(random_state=RANDOM_SEED, n_estimators=200)
        model.fit(train_x[train_y == "BENIGN"])
        return model.predict(test_x) == -1

    add("K-Means (main)", "cluster is mostly attack in training", kmeans)
    add("Gaussian Mixture", "component is mostly attack in training", gmm)
    add("DBSCAN", "noise point or attack-dominated cluster", dbscan)
    add("Isolation Forest", "outlier vs benign-only training", forest)
    return pd.DataFrame(rows)


def robustness(engine: Engine) -> pd.DataFrame:
    """Stress the detector and show where it fails."""
    rng = np.random.default_rng(RANDOM_SEED)
    test = engine.test
    attacks = test[test["label"] != "BENIGN"].reset_index(drop=True)
    benign = test[test["label"] == "BENIGN"].reset_index(drop=True)
    rows = []

    def add(name: str, attack_frame: pd.DataFrame, clean: pd.DataFrame) -> None:
        rows.append(
            {
                "scenario": name,
                "attack records caught": float(
                    engine.score(attack_frame)["flagged"].mean()
                ),
                "benign records flagged": float(engine.score(clean)["flagged"].mean()),
            }
        )

    add("Baseline (held-out data)", attacks, benign)

    def noisy(frame: pd.DataFrame) -> pd.DataFrame:
        out = frame.copy()
        out[NUMERIC] = out[NUMERIC] * rng.lognormal(0, 0.5, (len(out), len(NUMERIC)))
        return out

    add("Measurement noise", noisy(attacks), noisy(benign))

    overlap = attacks.copy()
    partner = benign.sample(len(attacks), replace=True, random_state=RANDOM_SEED)
    overlap[NUMERIC] = (
        0.4 * attacks[NUMERIC].to_numpy() + 0.6 * partner[NUMERIC].to_numpy()
    )
    add("Overlapping profiles (60% benign)", overlap, benign)

    slow = attacks.copy()
    for column in (
        "flow_packets_s",
        "flow_bytes_s",
        "total_fwd_packets",
        "syn_flag_count",
    ):
        slow[column] = slow[column] * 0.08
    slow["flow_duration_s"] *= 8
    add("Low-and-slow attack", slow, benign)

    mixed = attacks.sample(max(len(benign) // 9, 1), random_state=RANDOM_SEED)
    add("Mixed traffic (10% attack)", mixed, benign)

    for attack in ATTACK_TYPES:
        partial = build_engine(
            pd.concat([engine.train, engine.test]).query("label != @attack")
        )
        unseen = test[test["label"] == attack]
        rows.append(
            {
                "scenario": f"{attack.replace('_', ' ')} never seen in training",
                "attack records caught": float(partial.score(unseen)["flagged"].mean()),
                "benign records flagged": float(
                    partial.score(benign)["flagged"].mean()
                ),
            }
        )
    return pd.DataFrame(rows)


def drift(engine: Engine, batch: pd.DataFrame) -> pd.DataFrame:
    """Population Stability Index of a batch against benign training traffic."""
    reference = engine.train[engine.train["label"] == "BENIGN"]
    rows = []
    for column in NUMERIC:
        edges = np.unique(np.quantile(reference[column], np.linspace(0, 1, 6)))[1:-1]
        size = len(edges) + 1
        expected = np.bincount(
            np.searchsorted(edges, reference[column]), minlength=size
        )
        actual = np.bincount(np.searchsorted(edges, batch[column]), minlength=size)
        e = (expected + 0.5) / (expected.sum() + 0.5 * size)
        a = (actual + 0.5) / (actual.sum() + 0.5 * size)
        psi = float(((a - e) * np.log(a / e)).sum())
        status = "drifted" if psi > 0.25 else "watch" if psi > 0.1 else "stable"
        rows.append({"feature": column, "PSI": round(psi, 3), "status": status})
    return pd.DataFrame(rows).sort_values("PSI", ascending=False).reset_index(drop=True)
