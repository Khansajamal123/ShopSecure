"""Flask entry point for the ShopSecure academic simulation."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd
from flask import Flask, jsonify, render_template, request
from flask.typing import ResponseReturnValue

from core.clustering import build_model
from core.config import ATTACK_TYPES, FEATURE_COLUMNS, SOURCE_LABELS
from core.data import load_dataset
from core.generator import TrafficGenerator
from core.simulation import SimulationStore

ROOT = Path(__file__).resolve().parent
app = Flask(__name__)

DATA = load_dataset()
MODEL = build_model(cluster_count=6)
MODEL.fit(DATA)
GENERATOR = TrafficGenerator()
STORE = SimulationStore(random_seed=42)


def cluster_records(records: list[dict[str, object]]) -> dict[str, int]:
    """Assign a batch to clusters without using labels as training inputs."""

    frame = pd.DataFrame(records)
    predictions = MODEL.predict(frame)
    counts: dict[str, int] = {}
    for cluster in predictions:
        key = str(cluster)
        counts[key] = counts.get(key, 0) + 1
    return counts


def count_sources(records: list[dict[str, object]]) -> dict[str, int]:
    counts = {str(source["address"]): 0 for source in SOURCE_LABELS}
    for record in records:
        source = str(record.get("source", ""))
        if source in counts:
            counts[source] += 1
    return counts


def batch_metrics(records: list[dict[str, object]]) -> tuple[int, int]:
    pps = int(
        sum(float(record["flow_packets_s"]) for record in records) / len(records)
    )
    load = min(99, max(76, int(pps / 15)))
    return pps, load


@app.get("/")
def home() -> str:
    return render_template("index.html")


@app.get("/api/status")
def status() -> ResponseReturnValue:
    return jsonify(STORE.snapshot())


@app.post("/api/simulate")
def simulate() -> ResponseReturnValue:
    body = request.get_json(silent=True) or {}
    requested = body.get("attack_type")
    trigger = str(body.get("trigger", "Manual control panel"))

    if requested in (None, "", "RANDOM"):
        attack = STORE.next_attack_type()
    elif requested in ATTACK_TYPES:
        attack = str(requested)
    else:
        return jsonify(
            {"error": "Choose a supported simulated attack type."}
        ), 400

    records = GENERATOR.make_records(attack, 100)
    clusters = cluster_records(records)
    source_counts = count_sources(records)
    pps, load = batch_metrics(records)
    errors = STORE.random_int(8, 35)
    current = STORE.snapshot()

    history = list(current["traffic_history"])
    history.append({"time": pd.Timestamp.now().strftime("%H:%M:%S"), "rps": pps})
    history = history[-30:]

    values: dict[str, Any] = {
        "running": True,
        "attack_type": attack,
        "requests_per_second": pps,
        "server_load": load,
        "total_records": int(current["total_records"]) + len(records),
        "attack_records": int(current["attack_records"]) + len(records),
        "customer_errors": int(current["customer_errors"]) + errors,
        "alert_active": True,
        "last_clusters": clusters,
        "source_counts": source_counts,
        "traffic_history": history,
        "last_trigger": trigger,
        "scenario_number": int(current["scenario_number"]) + 1,
        "last_message": (
            f"SECURITY ALERT: {attack.replace('_', ' ')} pattern simulated "
            f"after {trigger}. Generated {len(records)} synthetic flow records; "
            f"{errors} illustrative customer request errors added. "
            "No network traffic was sent."
        ),
    }
    STORE.update(values)
    STORE.add_event(
        "ALERT",
        f"{attack.replace('_', ' ')} pattern detected in synthetic flow records",
        attack,
        trigger,
    )
    return jsonify(STORE.snapshot())


@app.post("/api/telemetry")
def telemetry() -> ResponseReturnValue:
    current = STORE.snapshot()
    if not current["alert_active"]:
        return jsonify(current)

    attack = str(current["attack_type"])
    records = GENERATOR.make_records(attack, 20)
    clusters = cluster_records(records)
    source_counts = count_sources(records)
    pps, load = batch_metrics(records)
    load = min(99, max(76, int((pps + STORE.random_int(-40, 40)) / 15)))
    errors = STORE.random_int(1, 5)

    history = list(current["traffic_history"])
    history.append(
        {"time": pd.Timestamp.now().strftime("%H:%M:%S"), "rps": pps}
    )
    history = history[-30:]

    values: dict[str, Any] = {
        "requests_per_second": pps,
        "server_load": load,
        "total_records": int(current["total_records"]) + len(records),
        "attack_records": int(current["attack_records"]) + len(records),
        "customer_errors": int(current["customer_errors"]) + errors,
        "last_clusters": clusters,
        "source_counts": source_counts,
        "traffic_history": history,
        "last_message": (
            f"LIVE SIMULATION: generated {len(records)} additional "
            f"{attack.replace('_', ' ')} flow records; {errors} "
            "illustrative request errors. No network traffic was sent."
        ),
    }
    STORE.update(values)
    updated = STORE.snapshot()

    recent_events = list(updated["recent_events"])
    if recent_events and recent_events[0]["type"] == "ALERT":
        recent_events[0]["message"] = (
            f"{attack.replace('_', ' ')} · "
            f"{updated['attack_records']} synthetic records · "
            f"{updated['customer_errors']} illustrative errors"
        )
        STORE.update({"recent_events": recent_events})
    return jsonify(STORE.snapshot())


@app.post("/api/normal")
def normal() -> ResponseReturnValue:
    records = GENERATOR.make_records("BENIGN", 50)
    clusters = cluster_records(records)
    source_counts = count_sources(records)
    current = STORE.snapshot()
    history = list(current["traffic_history"])
    history.append(
        {"time": pd.Timestamp.now().strftime("%H:%M:%S"), "rps": 35}
    )
    history = history[-30:]
    STORE.update(
        {
            "running": False,
            "attack_type": "BENIGN",
            "requests_per_second": 35,
            "server_load": 22,
            "customer_errors": 0,
            "alert_active": False,
            "total_records": int(current["total_records"]) + len(records),
            "normal_records": int(current["normal_records"]) + len(records),
            "last_clusters": clusters,
            "source_counts": source_counts,
            "traffic_history": history,
            "last_trigger": "Recovery / normal traffic",
            "last_message": (
                "RECOVERY: simulated customer errors cleared and normal traffic "
                "restored. Generated 50 benign synthetic records."
            ),
        }
    )
    STORE.add_event(
        "RECOVERY",
        "Normal simulated traffic restored; illustrative errors cleared",
    )
    return jsonify(STORE.snapshot())


@app.post("/api/reset")
def reset() -> ResponseReturnValue:
    return jsonify(STORE.reset())


@app.get("/api/summary")
def summary() -> ResponseReturnValue:
    labels = DATA["label"].value_counts().to_dict()
    cluster_labels = DATA.assign(
        cluster=MODEL.kmeans.fit_predict(
            MODEL.preprocessor.transform(DATA[list(FEATURE_COLUMNS)])
        )
    )
    cluster_sizes = (
        cluster_labels.groupby("cluster", sort=True).size().to_dict()
    )
    return jsonify(
        {
            "rows": len(DATA),
            "features": len(FEATURE_COLUMNS),
            "labels": labels,
            "cluster_sizes": {
                str(int(key)): int(value)
                for key, value in cluster_sizes.items()
            },
        }
    )


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
