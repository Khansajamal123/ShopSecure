from core.clustering import build_model, compare_k_values
from core.data import load_dataset


def test_model_uses_features_without_labels():
    data = load_dataset()
    model = build_model(6)
    model.fit(data)

    assignments = model.predict(data.head(20))
    assert len(assignments) == 20
    assert all(isinstance(value, int) for value in assignments)


def test_k_comparison_returns_elbow_and_silhouette_for_k_2_to_10():
    results = compare_k_values(load_dataset(), 2, 10)

    assert set(results) == set(range(2, 11))
    assert all(result["inertia"] > 0 for result in results.values())
    assert all(-1 <= result["silhouette"] <= 1 for result in results.values())
