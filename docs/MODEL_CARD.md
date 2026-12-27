# Model card: ShopSecure K-Means 2.0.0

**Purpose.** Teaching demo of DDoS pattern discovery. Not for protecting real systems.

**Data.** 6,300 synthetic flow records, 13 features, 6 labels. Split 70/30 (stratified, seed 42): 4410 train, 1890 held out.

**Method.** log1p on skewed features, one-hot for protocol and destination port, standard scaling, K-Means (k = 6, n_init 20). Labels are never model inputs; they name clusters (training split) and evaluate.

**Flagging rule.** A record is flagged if its cluster is mostly attack traffic in training, or it is further from every centroid than the 99th percentile of benign training records.

**Held-out results.** ARI 0.997, NMI 0.9962.

## Preprocessing, before and after (full dataset)
| pipeline | silhouette | ARI | NMI |
|---|---|---|---|
| Before: raw features, standard scaling | 0.4913 | 0.8532 | 0.8899 |
| After: log transform + one-hot + scaling | 0.5735 | 0.9982 | 0.9973 |

## Model comparison (held-out, attack vs benign)
| model | precision | recall | F1 | false positive rate | seconds | how it flags |
|---|---|---|---|---|---|---|
| K-Means (main) | 0.9985 | 1.0000 | 0.9993 | 0.0037 | 0.0429 | cluster is mostly attack in training |
| Gaussian Mixture | 0.9782 | 0.9956 | 0.9868 | 0.0556 | 0.0458 | component is mostly attack in training |
| DBSCAN | 0.9982 | 0.8000 | 0.8882 | 0.0037 | 0.1146 | noise point or attack-dominated cluster |
| Isolation Forest | 0.9684 | 0.9985 | 0.9832 | 0.0815 | 0.1444 | outlier vs benign-only training |

## Robustness
| scenario | attack records caught | benign records flagged |
|---|---|---|
| Baseline (held-out data) | 1.0000 | 0.0130 |
| Measurement noise | 1.0000 | 0.0741 |
| Overlapping profiles (60% benign) | 0.9496 | 0.0130 |
| Low-and-slow attack | 0.9867 | 0.0130 |
| Mixed traffic (10% attack) | 1.0000 | 0.0130 |
| SYN FLOOD never seen in training | 1.0000 | 0.0148 |
| UDP FLOOD never seen in training | 1.0000 | 0.0148 |
| HTTP FLOOD never seen in training | 0.9926 | 0.0111 |
| ICMP FLOOD never seen in training | 1.0000 | 0.0130 |
| DNS AMPLIFICATION never seen in training | 1.0000 | 0.0185 |

## Limitations
- The synthetic profiles are deliberately distinct, so scores are far higher than real traffic would give.
- Robustness tests perturb synthetic data. An adaptive attacker is not modelled.
- Defence strengths, server load and customer errors are illustrative, not measured.
- k = 6 matches the number of labels; elbow and silhouette (features only) also point to 6.
- Source addresses and locations are fictional.
