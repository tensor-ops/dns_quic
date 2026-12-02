# Verified Traffic Collector (verified_collector.py) — Complete Runbook & Reproduction Guide

A complete, end-to-end guide on how to configure, execute, and verify the `verified_collector.py` multi-protocol dataset collection on any Linux system.

---

## 1. Overview & Architecture

### What is `verified_collector.py`?
`verified_collector.py` is a research-grade network traffic measurement engine. It generates **100% genuine live wire traffic** across five encrypted protocols, captures each conversation in isolation using kernel-level packet filters, and extracts observable metadata features without synthetic simulation.

### The 5 Monitored Traffic Classes
| Class | Protocol Stack | Transport | Port | Live Server / Resolver |
| :--- | :--- | :--- | :--- | :--- |
| **`DOQ`** | DNS over QUIC (RFC 9250) | UDP | `853` | `dns.adguard-dns.com` |
| **`DOH3`** | DNS over HTTP/3 (RFC 9114) | UDP | `443` | `cloudflare-dns.com` |
| **`DOH`** | DNS over HTTPS (RFC 8484, HTTP/1.1) | TCP | `443` | `cloudflare-dns.com` |
| **`HTTPS_WEB`**| Standard Web Browsing (TLS 1.3 / HTTP/1.1) | TCP | `443` | `cloudflare.com`, `google.com` |
| **`HTTP3_WEB`**| Modern Web Browsing (QUIC / HTTP/3) | UDP | `443` | `cloudflare.com`, `google.com` |

---

## 2. How the Collector Works Internally

```
+-----------------------------------------------------------------------------------+
|                            verified_collector.py Loop                             |
+-----------------------------------------------------------------------------------+
                                         |
     1. Reserve local ephemeral port & resolve remote IPv4 target
                                         |
     2. Spawn isolated tcpdump process with strict 5-tuple BPF filter:
        "ip and <proto> and ((src <local>:<lport> and dst <remote>:<rport>) or ...)"
                                         |
     3. Generate real protocol request:
        - DOQ / DOH3 / DOH: Query real public domains (example.com, bbc.com, etc.)
        - HTTPS_WEB / HTTP3_WEB: Fetch actual web assets
                                         |
     4. Ground-Truth Application Verification:
        - DNS: Validate valid NOERROR/NXDOMAIN response code
        - HTTP: Validate HTTP 200 OK and payload integrity
                                         |
     5. Terminate tcpdump cleanly (SIGINT) -> Quality Check:
        - Assert 0 kernel packet drops
        - Assert bidirectional packet capture (forward and reverse)
        - Assert strictly monotonic timestamps
        - Assert packet length <= interface MTU
                                         |
     6. Feature Extraction via dpkt:
        - Extracts wire packet size (IPv4 Total Length)
        - Calculates inter-arrival time gaps (Δt)
        - Writes to packets.csv & saves raw .pcap to disk
                                         |
     7. Shuffle and repeat until target packet count is met across all classes
+-----------------------------------------------------------------------------------+
```

---

## 3. Extracted Features

For every recorded wire packet, the collector extracts:
- **`Current packet size`**: IPv4 header total length on the wire (bytes).
- **`Previous packet size`**: Size of the immediately preceding packet in the session.
- **`Current time gap`**: Elapsed time (seconds, high-precision Decimal) since the previous packet.
- **`Previous time gap`**: Previous inter-arrival time gap.
- **Metadata tags**: `direction` (+1 client-to-server, -1 server-to-client), `traffic_class`, `binary_label` (1 for DNS, 0 for Web), `network`, `run_id`, `session_id`, `packet_index`, `timestamp_epoch_s`.

---

## 4. System Prerequisites

The system must run **Linux** (kernel 5.15+ recommended) with Python 3.11+.

### Step 1: Install System Packages
Open a terminal and run:
```bash
sudo apt update
sudo apt install -y python3-venv python3-pip tcpdump ethtool
```

### Step 2: Create and Prepare Python Virtual Environment
```bash
# Navigate to your workspace directory
cd /home/siddhartha/Desktop/dnsquic

# Create virtual environment (if not already created)
python3 -m venv venv

# Activate virtual environment
source venv/bin/activate

# Install required Python libraries
pip install dpkt aioquic dnspython certifi
```

---

## 5. Network Hardware Configuration (Crucial Step!)

### Disable Generic Receive Offload (GRO)
On Linux systems, Wi-Fi and Ethernet drivers have **Generic Receive Offload (`GRO`)** enabled by default. GRO merges incoming TCP packets into "super-packets" (> 1500 bytes) in kernel RAM before `tcpdump` captures them. 

Because `verified_collector.py` enforces authentic physical MTU boundaries ($\le 1500$ bytes), GRO will cause `HTTPS_WEB` sessions to be rejected.

1. Find your active network interface name:
   ```bash
   ip route get 1.1.1.1 | awk '{print $5; exit}'
   # Example output: wlo1 or eth0
   ```

2. Turn GRO off on that interface:
   ```bash
   sudo ethtool -K wlo1 gro off
   ```
   *(Replace `wlo1` with your interface name if different).*

---

## 6. Running the Collector

Run the collector using `sudo` with the virtual environment's Python binary:

```bash
sudo /home/siddhartha/Desktop/dnsquic/venv/bin/python3 \
  /home/siddhartha/Desktop/dnsquic/dns_quic/collector/verified_collector.py \
  --network PRYG-Airtel \
  --interface wlo1 \
  --target 5000 \
  --max-attempts-per-class 2000 \
  --output /home/siddhartha/Desktop/dnsquic/dns_quic/output/
```

### Command Flags Breakdown:
- `--network <NAME>`: Descriptive ISP/Network tag attached to every row (e.g., `PRYG-Airtel`, `Jio-5G`).
- `--interface <IFACE>`: The physical capture interface (e.g., `wlo1`). Do **not** use `any`.
- `--target <COUNT>`: Minimum required packet rows per class (e.g., `5000`).
- `--max-attempts-per-class <COUNT>`: Safety upper bound on session attempts to avoid infinite loops.
- `--output <DIR>`: Root folder where PCAPs, logs, and CSVs will be stored.

---

## 7. Monitoring & Stopping

### Live Monitoring
The script outputs live progress to stdout:
```
DOQ: accepted 18 packets; {'attempts': 15, 'accepted_sessions': 14, 'packet_rows': 260}
HTTP3_WEB: accepted 1121 packets; {'attempts': 5, 'accepted_sessions': 5, 'packet_rows': 5230}
```

### Graceful Termination
To stop early or once sufficient packets are gathered:
- Press **`Ctrl + C`** in the terminal where it is running.
- The script catches `SIGINT`, writes `summary.json`, flushes `packets.csv`, and exits cleanly without corrupting any data.

---

## 8. Post-Collection: Splitting Into Per-Class Datasets

After collection completes, run this quick script to generate both the combined master dataset and clean per-class CSVs:

```python
import pandas as pd
from pathlib import Path

# Path to the raw packets.csv generated by the run
src = Path("/home/siddhartha/Desktop/dnsquic/dns_quic/output/pryg-airtel/<RUN_ID>/packets.csv")
out_dir = Path("/home/siddhartha/Desktop/dnsquic/dns_quic/output/pryg_airtel_dataset")
out_dir.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(src)

# Save Master Dataset
df.to_csv(out_dir / "final_multiprotocol_dataset_pryg_airtel.csv", index=False)

# Save Individual Class Datasets
for cls in df["traffic_class"].unique():
    sub = df[df["traffic_class"] == cls]
    sub.to_csv(out_dir / f"dataset_{cls.lower()}_pryg_airtel.csv", index=False)
    print(f"{cls}: {len(sub)} rows saved.")
```

---

## 9. Output Directory Structure

```
dns_quic/output/
├── pryg_airtel_dataset/                  <-- Final ML-Ready CSV Files
│   ├── dataset_doq_pryg_airtel.csv       (4,182 packet rows)
│   ├── dataset_doh3_pryg_airtel.csv      (4,953 packet rows)
│   ├── dataset_doh_pryg_airtel.csv       (3,391 packet rows)
│   ├── dataset_http3_web_pryg_airtel.csv (6,021 packet rows)
│   ├── dataset_https_web_pryg_airtel.csv (6,692 packet rows)
│   └── final_multiprotocol_dataset_pryg_airtel.csv (25,239 total rows)
│
└── pryg-airtel/
    └── <RUN_TIMESTAMP>_<RUN_HASH>/       <-- Raw Capture Run Directory
        ├── packets.csv                   (Raw unmerged packet dataset)
        ├── run.json                      (Full execution config & metadata)
        ├── sessions.jsonl                (Per-session audit log & ground truth)
        ├── summary.json                  (Execution summary)
        └── pcaps/                        (Raw .pcap binary captures for every session)
```
