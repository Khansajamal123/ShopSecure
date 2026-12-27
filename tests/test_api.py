import pytest

import app


@pytest.fixture()
def client():
    app.STORE.reset()
    app.app.config.update(TESTING=True)
    with app.app.test_client() as test_client:
        yield test_client
    app.STORE.reset()


def test_status_and_reset(client):
    response = client.get("/api/status")
    assert response.status_code == 200
    assert response.get_json()["alert_active"] is False

    response = client.post("/api/reset")
    assert response.status_code == 200
    assert response.get_json()["total_records"] == 0


def test_simulate_normal_and_summary_routes(client):
    response = client.post(
        "/api/simulate",
        json={"attack_type": "SYN_FLOOD", "trigger": "pytest"},
    )
    assert response.status_code == 200
    simulated = response.get_json()
    assert simulated["alert_active"] is True
    assert simulated["attack_records"] == 100
    assert simulated["total_records"] == 100

    response = client.post("/api/normal")
    assert response.status_code == 200
    assert response.get_json()["alert_active"] is False

    response = client.get("/api/summary")
    assert response.status_code == 200
    summary = response.get_json()
    assert summary["rows"] == 6300
    assert summary["features"] == 13
    assert set(summary["cluster_sizes"])


def test_invalid_attack_type_is_rejected(client):
    response = client.post(
        "/api/simulate",
        json={"attack_type": "NOT_REAL", "trigger": "pytest"},
    )
    assert response.status_code == 400
    assert "supported" in response.get_json()["error"]
