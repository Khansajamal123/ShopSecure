import pytest

from core.config import ATTACK_TYPES, FEATURE_COLUMNS
from core.generator import TrafficGenerator


def test_generated_records_use_supported_profiles_and_schema():
    generator = TrafficGenerator(seed=7)

    for label in ("BENIGN", *ATTACK_TYPES):
        records = generator.make_records(label, 25)
        assert len(records) == 25
        assert {record["label"] for record in records} == {label}
        assert all(set(FEATURE_COLUMNS).issubset(record) for record in records)
        assert all(
            record["source"]
            in {
                "192.0.2.21",
                "198.51.100.42",
                "203.0.113.17",
            }
            for record in records
        )


def test_generator_is_reproducible():
    first = TrafficGenerator(seed=123).make_records("SYN_FLOOD", 10)
    second = TrafficGenerator(seed=123).make_records("SYN_FLOOD", 10)

    assert first == second


def test_invalid_profile_and_count_are_rejected():
    generator = TrafficGenerator(seed=1)

    with pytest.raises(ValueError):
        generator.make_records("NOT_A_PROFILE", 1)

    with pytest.raises(ValueError):
        generator.make_records("BENIGN", -1)
