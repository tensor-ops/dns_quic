# Experimental Results, Insights & Conclusions

## 1. Unified Multi-ISP Dataset Overview
- **Total Verified Wire Packets:** **101,310 packets** across **3,230 isolated sessions** (`0` null values, `0` kernel drops).
- **Networks Covered:** Reliance Jio (**53,486 packets**, 1,686 sessions) and Airtel (**47,824 packets**, 1,544 sessions).
- **5 Encrypted Protocol Classes:** `DOH` (16,432), `DOH3` (20,032), `DOQ` (20,009), `HTTP3_WEB` (21,574), `HTTPS_WEB` (23,263).
- **Zero-Leakage Guarantee:** Only 4 observable packet-level metadata features (`Current packet size`, `Previous packet size`, `Current time gap`, `Previous time gap`) were used for primary evaluation; ports, IPs, SNI, and payloads were never fed to the classifiers.

## 2. 5-Class Multi-Protocol Classification Results

### A. Unified Multi-ISP Dataset (Jio + Airtel — 101,310 Packets)
| Model | Train Acc | Val Acc | Test Acc | Macro-F1 | Weighted-F1 | 5-Fold CV | Train Time |
|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| **XGBoost** | 95.80% | 94.93% | **94.63%** | 94.50% | 94.60% | 94.89% ± 0.16% | 2.67s |
| **Random_Forest** | 98.06% | 94.50% | **94.24%** | 94.11% | 94.22% | 94.45% ± 0.16% | 2.44s |
| **Decision_Tree** | 96.80% | 93.76% | **93.72%** | 93.57% | 93.69% | 93.98% ± 0.21% | 0.21s |
| **MLP** | 84.69% | 84.28% | **84.71%** | 84.43% | 84.68% | 84.90% ± 0.93% | 10.44s |

### B. Same-Network Evaluation (Jio Only vs. Airtel Only)
| Scenario | Best Model | Test Acc | Macro-F1 | 5-Fold CV |
|---|---|---:|---:|---:|
| **Jio Only (53,486 packets)** | **XGBoost** | **95.71%** | 95.69% | 95.78% ± 0.15% |
| **Airtel Only (47,824 packets)** | **XGBoost** | **93.98%** | 93.64% | 93.97% ± 0.16% |

### C. Cross-Network Generalization (Unseen Carrier Transfer)
| Direction | Best Model | Cross-Net Acc | Macro-F1 | Runner-up Model (Acc) |
|---|---|---:|---:|---|
| **Jio → Airtel** (Train Jio, Test Airtel) | **Random_Forest** | **88.91%** | 87.54% | Decision_Tree (84.15%) |
| **Airtel → Jio** (Train Airtel, Test Jio) | **XGBoost** | **81.51%** | 81.26% | Decision_Tree (78.28%) |

## 3. Binary Encrypted DNS Detection & Low-FPR Surveillance Analysis
*Classifying Cluster A (`DOH`, `DOH3`, `DOQ`) vs. Cluster B (`HTTP3_WEB`, `HTTPS_WEB`) on the Unified Dataset:*

| Model | Accuracy | DNS Precision | DNS Recall | ROC-AUC | Web FPR | Recall @ 1.0% FPR | Recall @ 0.5% FPR |
|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| **XGBoost** | **96.00%** | 96.85% | 95.95% | 0.9908 | 3.94% | 83.67% | 68.13% |
| **Random_Forest** | **95.58%** | 96.27% | 95.78% | 0.9871 | 4.67% | 80.24% | 56.95% |
| **Decision_Tree** | **95.08%** | 95.95% | 95.19% | 0.9609 | 5.06% | 0.00% | 0.00% |
| **MLP** | **89.84%** | 89.74% | 92.32% | 0.9472 | 13.29% | 35.92% | 22.51% |

## 4. Feature Importance & Ablation Insights
### Random Forest Feature Importance (Unified Dataset)
| Feature | Relative Importance (%) |
|---|---:|
| `Current packet size` | **38.07%** |
| `Previous packet size` | **34.62%** |
| `Current time gap` | **15.27%** |
| `Previous time gap` | **12.03%** |

### Feature Ablation (Random Forest — Size vs. Timing vs. +Direction)
| Feature Configuration | Unified (70/30) | Jio Same-Net | Cross: Jio → Airtel | Cross: Airtel → Jio |
|---|---:|---:|---:|---:|
| **All 4 Features (Size + Timing)** | 94.37% | 95.43% | **89.08%** | **79.49%** |
| **Size-Only (L_i, L_{i-1})** | 89.47% | 89.84% | **87.74%** | **71.80%** |
| **Timing-Only (dT_i, dT_{i-1})** | 58.79% | 66.49% | **39.09%** | **48.15%** |
| **All 4 Features + Direction** | 94.64% | 95.52% | **89.97%** | **78.72%** |

## 5. Key Insights & Final Conclusions
1. **High Multi-Protocol Distinguishability:** Even when stripping all ports (443/853), IPs, SNIs, and payloads, tree ensembles (**XGBoost**) separate all 5 modern encrypted protocols on the unified multi-ISP dataset with **94.63% accuracy** (**94.50% Macro-F1**).
2. **Encrypted DNS Cannot Hide Among Web Traffic:** In binary detection (Encrypted DNS vs. Encrypted Web), **XGBoost** achieves **96.00% accuracy** and **0.9908 ROC-AUC**, catching **83.67%** of DNS packets at $\le 1.0\%$ web false-alarm rate.
3. **Strong Cross-Carrier Generalization on Verified Captures:** Because `verified_collector.py` enforces strict MTU bounds (`gro off`), clean bidirectional captures, and authentic wire packet lengths, models trained solely on Jio transfer directly to unseen Airtel traffic at **88.91%** (Random_Forest), and Airtel → Jio achieves **81.51%** (XGBoost).
4. **Packet Sizes Are the Protocol Anchor:** Packet size features (`Current packet size` and `Previous packet size`) dominate classification importance and retain strong accuracy even when timing features are removed completely—proving that RFC-dictated handshake and DNS payload size transitions remain an invariant fingerprint across mobile and fiber networks.
5. **Tree Models Outperform Neural Networks on Tabular Wire Metadata:** XGBoost and Random Forest outperform MLP across every intra-network and cross-network benchmark while training in under 3 seconds, confirming that axis-aligned decision boundaries match discrete protocol packet-size thresholds.
