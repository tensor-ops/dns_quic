# DNS in the QUIC Crowd: Multi-ISP Encrypted DNS Traffic Classification

**Indian Institute of Information Technology, Allahabad (IIIT-A)**  
*Department of Information Technology*

**Team Members:**
- **Kunal Singla** (`IIT2023239`)
- **Siddhartha Srivastava** (`IIT2023504`)
- **Parth Agrawal** (`IIT2023506`)

---

## 1. Project Overview
Modern encrypted DNS protocols—**DoH** (RFC 8484), **DoH/3** (RFC 9114), and **DoQ** (RFC 9250)—conceal query domain names inside TLS 1.3 and QUIC payloads. This project investigates whether a passive network observer can still distinguish encrypted DNS flows from ordinary encrypted web traffic (**HTTPS_WEB**, **HTTP3_WEB**) across multiple real-world Indian ISPs (**Reliance Jio** and **Airtel**) using **only observable packet metadata** (packet lengths and inter-arrival time gaps) with zero payload, IP, port, or SNI leakage.

---

## 2. Repository Structure

```text
DNS_QUIC/
├── README.md                              # Complete project documentation, collection & execution guide
├── requirements.txt                       # Python dependencies
├── collector/
│   ├── verified_collector.py              # Live wire-level traffic generator & tcpdump/dpkt extractor
│   └── VERIFIED_COLLECTOR_RUNBOOK.md      # Detailed Linux setup, hardware config (GRO off), and runbook
├── dataset/
│   ├── unified_jio_airtel_dataset.csv     # Unified Multi-ISP dataset (101,310 packets across Jio + Airtel)
│   ├── jio_combined_dataset.csv           # Consolidated Jio dataset (53,486 packets)
│   ├── airtel_combined_dataset.csv        # Consolidated Airtel dataset (47,824 packets)
│   ├── dataset_summary.csv                # Packet & session counts per ISP and traffic class
│   └── per_class/                         # Individual class CSVs for Jio and Airtel
├── src/
│   ├── prepare_dataset.py                 # Validates and merges per-class CSVs into unified datasets
│   ├── train_and_evaluate.py              # Trains & evaluates XGBoost, Random Forest, Decision Tree, and MLP
│   └── generate_insights.py               # Generates plots and results/RESULTS_AND_INSIGHTS.md
└── results/
    ├── RESULTS_AND_INSIGHTS.md            # Complete summary of results, insights, and conclusions
    ├── master_results_summary.csv         # 5-class classification metrics across all 5 scenarios
    ├── binary_dns_vs_web_results.csv      # Binary DNS vs Web metrics & Low-FPR surveillance analysis
    ├── feature_ablation_results.csv       # Size-Only vs Timing-Only vs All-Features ablation results
    ├── feature_importance.csv             # Feature importances across tree-based classifiers
    ├── plots/                             # Publication-quality charts and ROC curves
    └── per_scenario/                      # Confusion matrices and classification reports per scenario & model
```

---

## 3. Dataset Summary
The unified dataset combines verified wire-level captures across **5 encrypted traffic classes** and **2 Tier-1 Indian ISPs** (`101,310` total packets, `3,230` isolated sessions, `0` nulls, `0` kernel packet drops):

| Traffic Class | Category | Transport / Port | Jio Packets | Airtel Packets | Unified Total | Share |
|---|---|---:|---:|---:|---:|---:|
| **DOH** | Encrypted DNS | TCP / 443 | 10,017 | 6,415 | **16,432** | 16.22% |
| **DOH3** | Encrypted DNS | UDP / 443 | 10,014 | 10,018 | **20,032** | 19.77% |
| **DOQ** | Encrypted DNS | UDP / 853 | 10,002 | 10,007 | **20,009** | 19.75% |
| **HTTP3_WEB** | Encrypted Web | UDP / 443 | 11,309 | 10,265 | **21,574** | 21.30% |
| **HTTPS_WEB** | Encrypted Web | TCP / 443 | 12,144 | 11,119 | **23,263** | 22.96% |
| **TOTAL** | **All 5 Classes** | **TCP + UDP** | **53,486** | **47,824** | **101,310** | **100.00%** |

### Observable Features Used (Zero-Leakage Guarantee)
1. `Current packet size` ($L_i$): IPv4 total wire packet length in bytes.
2. `Previous packet size` ($L_{i-1}$): Preceding packet size in the session.
3. `Current time gap` ($\Delta T_i$): Elapsed inter-arrival time since previous packet (seconds).
4. `Previous time gap` ($\Delta T_{i-1}$): Preceding inter-arrival time gap (seconds).

*(IP addresses, port numbers `443`/`853`, SNI strings, ALPN tokens, and application payloads are strictly excluded from all ML models.)*

---

## 4. How to Collect the Dataset (`verified_collector.py`)
Full details are provided in [`collector/VERIFIED_COLLECTOR_RUNBOOK.md`](collector/VERIFIED_COLLECTOR_RUNBOOK.md).

### A. System Prerequisites (Linux Node, Python 3.11+)
```bash
sudo apt update
sudo apt install -y python3-venv python3-pip tcpdump ethtool
pip install aioquic dnspython dpkt certifi pandas
```

### B. Disable Generic Receive Offload (Required for Physical MTU Fidelity)
Before capturing, find your active network interface and disable GRO so the Linux kernel does not coalesce TCP segments beyond the 1500-byte physical MTU:
```bash
ip route get 1.1.1.1 | awk '{print $5; exit}'   # e.g., wlo1 or eth0
sudo ethtool -K wlo1 gro off
```

### C. Run Live Multi-Protocol Collection
Run the collector separately on each target network (e.g., `--network jio` and `--network airtel`):
```bash
sudo python3 collector/verified_collector.py \
  --network airtel \
  --interface wlo1 \
  --target 10000 \
  --max-attempts-per-class 2000 \
  --output ./captures
```
- Captures each session in isolation with a strict 5-tuple BPF filter via `tcpdump`.
- Verifies application-level ground truth (`NOERROR`/`NXDOMAIN` for DNS; `HTTP 200` for web) and rejects any capture with kernel drops, fragmentation, or non-monotonic timestamps.
- Automatically exports per-class CSVs and combined ISP datasets upon completion.

---

## 5. How to Run the ML Pipeline & Reproduce All Results

### Step 1: Install Dependencies
```bash
cd DNS_QUIC
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### Step 2: Build the Unified Multi-ISP Dataset
Validates all per-class CSVs in `dataset/per_class/` and builds `unified_jio_airtel_dataset.csv`, `jio_combined_dataset.csv`, `airtel_combined_dataset.csv`, and `dataset_summary.csv`:
```bash
python3 src/prepare_dataset.py
```

### Step 3: Train & Evaluate ML Models (`XGBoost`, `Random Forest`, `Decision Tree`, `MLP`)
Executes all 5-class scenarios (`UNIFIED_MULTI_ISP`, `JIO_ONLY`, `AIRTEL_ONLY`, `CROSS_JIO_TO_AIRTEL`, `CROSS_AIRTEL_TO_JIO`), binary DNS-vs-Web detection with Low-FPR surveillance analysis, feature importance extraction, and feature ablation:
```bash
python3 src/train_and_evaluate.py
```

### Step 4: Generate Visualizations & Final Insights Report
Produces publication-ready figures in `results/plots/` and compiles `results/RESULTS_AND_INSIGHTS.md`:
```bash
python3 src/generate_insights.py
```

---

## 6. Key Findings Summary
- **5-Class Protocol Classification (Unified Multi-ISP):** **XGBoost** achieves **94.63% test accuracy** (`94.89%` 5-fold CV) and **Random Forest** achieves **94.24%**, outperforming **Decision Tree** (`93.72%`) and **MLP** (`84.71%`).
- **Intra-ISP Performance:** **XGBoost** reaches **95.71%** on Jio and **93.98%** on Airtel.
- **Cross-ISP Generalization:** Without any retraining or fine-tuning on the target network, **Random Forest** transfers from **Jio → Airtel at 88.91%**, while **XGBoost** transfers from **Airtel → Jio at 81.51%**.
- **Encrypted DNS vs. Web (Binary Surveillance):** **XGBoost** achieves **96.00% accuracy** (`0.9908` ROC-AUC), capturing **83.67%** of encrypted DNS packets while keeping web false positives at $\le 1.0\%$.
- **Packet Sizes Are the Invariant Anchor:** `Current packet size` (`38.07%`) and `Previous packet size` (`34.62%`) account for **72.69%** of Random Forest classification importance. Under `Size-Only` ablation, Jio → Airtel cross-network accuracy remains **87.74%** (vs. **39.09%** for `Timing-Only`).

For complete tables, confusion matrices, and plots, see [`results/RESULTS_AND_INSIGHTS.md`](results/RESULTS_AND_INSIGHTS.md).
