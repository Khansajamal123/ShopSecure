from io import BytesIO

import pandas as pd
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


def test_phase2_explorer_evaluation_and_reports(client):
    explorer = client.get("/api/explorer")
    assert explorer.status_code == 200
    assert "points" in explorer.get_json()

    evaluation = client.get("/api/evaluation")
    assert evaluation.status_code == 200
    payload = evaluation.get_json()
    assert set(payload["k_values"]) == {str(key) for key in range(2, 11)}
    assert "threshold" in payload["anomaly"]

    csv_report = client.get("/api/report/csv")
    assert csv_report.status_code == 200
    assert csv_report.mimetype == "text/csv"

    pdf_report = client.get("/api/report/pdf")
    assert pdf_report.status_code == 200
    assert pdf_report.mimetype == "application/pdf"


def test_upload_analysis_validates_and_returns_csv(client):
    frame = app.DATA.head(5).drop(columns=["label"])
    buffer = BytesIO()
    frame.to_csv(buffer, index=False)
    buffer.seek(0)

    response = client.post(
        "/api/analyse",
        data={"file": (buffer, "upload.csv")},
        content_type="multipart/form-data",
    )
    assert response.status_code == 200
    payload = response.get_json()
    assert payload["rows"] == 5
    assert len(payload["assignments"]) == 5
    assert "cluster" in payload["csv"]


def test_upload_rejects_missing_columns(client):
    frame = pd.DataFrame({"flow_duration_s": [1.0], "protocol": [6]})
    buffer = BytesIO()
    frame.to_csv(buffer, index=False)
    buffer.seek(0)

    response = client.post(
        "/api/analyse",
        data={"file": (buffer, "bad.csv")},
        content_type="multipart/form-data",
    )
    assert response.status_code == 400
    assert "Missing columns" in response.get_json()["error"]
