"""Train the K-Means engine with a fixed seed and save model + metrics."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import joblib
import sklearn

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core.analytics import model_evaluation  # noqa: E402
from core.data import load_dataset  # noqa: E402
from core.engine import build_engine  # noqa: E402
from core.mining import (  # noqa: E402
    compare_models,
    preprocessing_comparison,
    robustness,
)

VERSION = "2.0.0"


def main() -> None:
    data = load_dataset()
    engine = build_engine(data)
    evaluation = model_evaluation(engine.model, engine.test)
    metrics = {
        "version": VERSION,
        "scikit_learn": sklearn.__version__,
        "k": 6,
        "train_rows": len(engine.train),
        "test_rows": len(engine.test),
        "test_ari": evaluation["ari"],
        "test_nmi": evaluation["nmi"],
        "cluster_names": engine.cluster_names,
        "preprocessing": preprocessing_comparison(data).round(4).to_dict("records"),
        "models": compare_models(engine).round(4).to_dict("records"),
        "robustness": robustness(engine).round(4).to_dict("records"),
    }
    out = ROOT / "models"
    out.mkdir(exist_ok=True)
    joblib.dump(engine.model.kmeans, out / f"kmeans-{VERSION}.joblib")
    (out / "metrics.json").write_text(json.dumps(metrics, indent=2))
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
