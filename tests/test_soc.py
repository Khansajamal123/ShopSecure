import pytest

from core.config import ATTACK_TYPES
from core.data import load_dataset
from core.engine import build_engine
from core.mining import association_rules, compare_models, drift
from core.reports import csv_report, pdf_report
from core.soc import SocSession


@pytest.fixture(scope="module")
def engine():
    return build_engine(load_dataset())


@pytest.mark.parametrize("attack", ATTACK_TYPES)
def test_each_attack_is_detected_and_recovers(engine, attack):
    session = SocSession(engine)
    assert session.current_incident is None
    session.launch(attack)
    for _ in range(4):
        session.tick()
    assert session.verdict == attack
    assert session.current_incident.detect_seconds > 0
    session.recover()
    assert session.incidents[-1].state == "closed"
    assert session.incidents[-1].recover_seconds > 0


def test_defence_reduces_offered_traffic(engine):
    session = SocSession(engine)
    session.launch("HTTP_FLOOD")
    session.set_defence("challenge", True)
    session.tick()
    assert session.history[-1]["pps"] < session.history[-1]["offered"]
    assert not session.outage


def test_guided_demo_runs_to_completion(engine):
    session = SocSession(engine)
    session.start_demo()
    for _ in range(30):
        session.tick()
    assert session.demo is None and session.attack is None
    assert session.incidents[-1].state == "closed"


def test_sessions_are_independent(engine):
    first, second = SocSession(engine), SocSession(engine)
    first.launch("UDP_FLOOD")
    assert second.attack is None


def test_reports_neutralise_formulas(engine):
    session = SocSession(engine)
    session.launch("SYN_FLOOD")
    for _ in range(4):
        session.tick()
    session.incidents[-1].notes.append("=HYPERLINK(1)")
    assert "'=HYPERLINK(1)" in csv_report(session)
    assert pdf_report(session).startswith(b"%PDF")


def test_mining_outputs(engine):
    data = load_dataset()
    assert not association_rules(data).empty
    assert len(compare_models(engine)) == 4
    assert len(drift(engine, data.head(50))) == 11
