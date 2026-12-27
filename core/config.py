"""Central configuration for ShopSecure."""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "data" / "ddos_synthetic_dataset.csv"

FEATURE_COLUMNS = (
    "flow_duration_s",
    "total_fwd_packets",
    "total_bwd_packets",
    "total_bytes",
    "flow_packets_s",
    "flow_bytes_s",
    "packet_length_mean",
    "syn_flag_count",
    "ack_flag_count",
    "protocol",
    "destination_port",
    "active_mean_ms",
    "idle_mean_ms",
)

CATEGORICAL_COLUMNS = ("protocol", "destination_port")
NUMERIC_COLUMNS = tuple(
    column for column in FEATURE_COLUMNS if column not in CATEGORICAL_COLUMNS
)

SKEWED_LOG_COLUMNS = (
    "flow_duration_s",
    "total_fwd_packets",
    "total_bwd_packets",
    "total_bytes",
    "flow_packets_s",
    "flow_bytes_s",
    "packet_length_mean",
    "syn_flag_count",
    "ack_flag_count",
    "active_mean_ms",
    "idle_mean_ms",
)

RANDOM_SEED = 42
ATTACK_TYPES = (
    "SYN_FLOOD",
    "UDP_FLOOD",
    "HTTP_FLOOD",
    "ICMP_FLOOD",
    "DNS_AMPLIFICATION",
)
SOURCE_LABELS = (
    {"address": "192.0.2.21", "name": "Demo source A"},
    {"address": "198.51.100.42", "name": "Demo source B"},
    {"address": "203.0.113.17", "name": "Demo source C"},
)
