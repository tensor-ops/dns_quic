#!/usr/bin/env python3
"""
Dataset Consolidation & Verification Script
Combines verified per-class packet captures from Jio and Airtel into:
  - dataset/jio_combined_dataset.csv
  - dataset/airtel_combined_dataset.csv
  - dataset/unified_jio_airtel_dataset.csv
  - dataset/dataset_summary.csv
"""

from pathlib import Path
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent.parent
DATASET_DIR = ROOT_DIR / "dataset"
PER_CLASS_DIR = DATASET_DIR / "per_class"

CLASSES = ["DOH", "DOH3", "DOQ", "HTTP3_WEB", "HTTPS_WEB"]
CORE_FEATURES = [
    "Current packet size",
    "Previous packet size",
    "Current time gap",
    "Previous time gap",
]
REQUIRED_COLS = CORE_FEATURES + [
    "direction",
    "traffic_class",
    "binary_label",
    "network",
    "run_id",
    "session_id",
    "packet_index",
    "timestamp_epoch_s",
]


def load_isp_files(isp: str) -> pd.DataFrame:
    files = sorted(PER_CLASS_DIR.glob(f"{isp}_*.csv"))
    if not files:
        raise FileNotFoundError(f"No CSV files found for ISP '{isp}' in {PER_CLASS_DIR}")

    frames = []
    for f in files:
        df = pd.read_csv(f)
        missing = [c for c in REQUIRED_COLS if c not in df.columns]
        if missing:
            raise ValueError(f"{f.name} missing required columns: {missing}")
        if df[CORE_FEATURES].isnull().any().any():
            raise ValueError(f"{f.name} contains null values in core feature columns")
        frames.append(df)

    combined = pd.concat(frames, ignore_index=True)
    combined = combined[combined["traffic_class"].isin(CLASSES)].copy()
    return combined


def build_summary(df_jio: pd.DataFrame, df_airtel: pd.DataFrame, df_unified: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for name, sub in [("Jio", df_jio), ("Airtel", df_airtel), ("Unified (Jio + Airtel)", df_unified)]:
        for cls in CLASSES:
            cls_df = sub[sub["traffic_class"] == cls]
            rows.append({
                "dataset": name,
                "traffic_class": cls,
                "binary_type": "Encrypted DNS" if cls in {"DOH", "DOH3", "DOQ"} else "Encrypted Web",
                "packet_count": len(cls_df),
                "session_count": int(cls_df["session_id"].nunique()),
                "share_pct": round(100.0 * len(cls_df) / len(sub), 2) if len(sub) else 0.0,
            })
        rows.append({
            "dataset": name,
            "traffic_class": "TOTAL",
            "binary_type": "All Classes",
            "packet_count": len(sub),
            "session_count": int(sub["session_id"].nunique()),
            "share_pct": 100.0,
        })
    return pd.DataFrame(rows)


def main():
    print(f"Loading per-class CSV files from: {PER_CLASS_DIR}")
    df_jio = load_isp_files("jio")
    df_airtel = load_isp_files("airtel")
    df_unified = pd.concat([df_jio, df_airtel], ignore_index=True)

    # Save consolidated datasets
    jio_out = DATASET_DIR / "jio_combined_dataset.csv"
    airtel_out = DATASET_DIR / "airtel_combined_dataset.csv"
    unified_out = DATASET_DIR / "unified_jio_airtel_dataset.csv"
    summary_out = DATASET_DIR / "dataset_summary.csv"

    df_jio.to_csv(jio_out, index=False)
    df_airtel.to_csv(airtel_out, index=False)
    df_unified.to_csv(unified_out, index=False)

    summary_df = build_summary(df_jio, df_airtel, df_unified)
    summary_df.to_csv(summary_out, index=False)

    print("\n=== Dataset Consolidation Complete ===")
    print(f"  Jio Combined Dataset    : {len(df_jio):,} packets ({df_jio['session_id'].nunique():,} sessions) -> {jio_out.name}")
    print(f"  Airtel Combined Dataset : {len(df_airtel):,} packets ({df_airtel['session_id'].nunique():,} sessions) -> {airtel_out.name}")
    print(f"  Unified Multi-ISP Set   : {len(df_unified):,} packets ({df_unified['session_id'].nunique():,} sessions) -> {unified_out.name}")
    print(f"  Null count across data  : {int(df_unified[REQUIRED_COLS].isnull().sum().sum())}")
    print("\nClass Breakdown (Unified):")
    print(summary_df[summary_df["dataset"] == "Unified (Jio + Airtel)"].to_string(index=False))


if __name__ == "__main__":
    main()
