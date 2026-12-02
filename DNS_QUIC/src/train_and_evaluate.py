#!/usr/bin/env python3
"""
DNS in the QUIC Crowd — Master ML Training & Evaluation Pipeline
Models evaluated (4):
  1. XGBoost
  2. Random Forest
  3. Decision Tree
  4. MLP (Multi-Layer Perceptron with StandardScaler)

Scenarios evaluated:
  - 5-Class Multi-Protocol Classification:
      * UNIFIED_MULTI_ISP (Jio + Airtel: 101,310 packets)
      * JIO_ONLY (53,486 packets)
      * AIRTEL_ONLY (47,824 packets)
      * CROSS_JIO_TO_AIRTEL (Train on Jio -> Test on Airtel)
      * CROSS_AIRTEL_TO_JIO (Train on Airtel -> Test on Jio)
  - Binary Encrypted DNS vs. Encrypted Web Classification + Low-FPR Surveillance Analysis
  - Feature Importance Extraction (Random Forest, XGBoost, Decision Tree)
  - Feature Ablation Study (All 4 Features vs Size-Only vs Timing-Only vs +Direction)
"""

import time
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    auc,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier
from xgboost import XGBClassifier

ROOT_DIR = Path(__file__).resolve().parent.parent
DATASET_DIR = ROOT_DIR / "dataset"
RESULTS_DIR = ROOT_DIR / "results"
PER_SCENARIO_DIR = RESULTS_DIR / "per_scenario"
PLOTS_DIR = RESULTS_DIR / "plots"

CLASSES = ["DOH", "DOH3", "DOQ", "HTTP3_WEB", "HTTPS_WEB"]
CLASS_TO_ID = {c: i for i, c in enumerate(CLASSES)}
CORE_FEATURES = [
    "Current packet size",
    "Previous packet size",
    "Current time gap",
    "Previous time gap",
]


def get_models(num_classes: int = 5):
    objective = "binary:logistic" if num_classes == 2 else "multi:softprob"
    eval_metric = "logloss" if num_classes == 2 else "mlogloss"
    return {
        "XGBoost": XGBClassifier(
            n_estimators=200,
            max_depth=8,
            learning_rate=0.1,
            n_jobs=-1,
            random_state=42,
            objective=objective,
            eval_metric=eval_metric,
            tree_method="hist",
        ),
        "Random_Forest": RandomForestClassifier(
            n_estimators=200,
            n_jobs=-1,
            random_state=42,
        ),
        "Decision_Tree": DecisionTreeClassifier(
            max_depth=20,
            random_state=42,
        ),
        "MLP": make_pipeline(
            StandardScaler(),
            MLPClassifier(
                hidden_layer_sizes=(128, 64),
                max_iter=150,
                early_stopping=True,
                validation_fraction=0.1,
                random_state=42,
            ),
        ),
    }


def save_confusion_matrix(cm: np.ndarray, labels: list[str], out_png: Path, out_csv: Path, title: str):
    pd.DataFrame(cm, index=labels, columns=labels).to_csv(out_csv)
    fig, ax = plt.subplots(figsize=(7, 5.5))
    sns.heatmap(cm, annot=True, fmt="d", cmap="Blues", xticklabels=labels, yticklabels=labels, ax=ax)
    ax.set_xlabel("Predicted Class", fontsize=11)
    ax.set_ylabel("True Class", fontsize=11)
    ax.set_title(title, fontsize=12, fontweight="bold")
    plt.tight_layout()
    plt.savefig(out_png, dpi=150)
    plt.close()


def evaluate_multiclass_scenario(
    scenario_name: str,
    df: pd.DataFrame | None = None,
    cross: bool = False,
    df_train_ext: pd.DataFrame | None = None,
    df_test_ext: pd.DataFrame | None = None,
):
    print(f"\n=== Running 5-Class Scenario: {scenario_name} ===")
    scen_dir = PER_SCENARIO_DIR / scenario_name
    scen_dir.mkdir(parents=True, exist_ok=True)

    if not cross:
        X = df[CORE_FEATURES].values
        y = df["label"].values
        X_train, X_temp, y_train, y_temp = train_test_split(
            X, y, test_size=0.30, random_state=42, stratify=y
        )
        X_val, X_test, y_val, y_test = train_test_split(
            X_temp, y_temp, test_size=0.50, random_state=42, stratify=y_temp
        )
    else:
        X_all_tr = df_train_ext[CORE_FEATURES].values
        y_all_tr = df_train_ext["label"].values
        X_train, X_val, y_train, y_val = train_test_split(
            X_all_tr, y_all_tr, test_size=0.15, random_state=42, stratify=y_all_tr
        )
        X_test = df_test_ext[CORE_FEATURES].values
        y_test = df_test_ext["label"].values

    records = []
    models = get_models(num_classes=len(CLASSES))

    for model_name, clf in models.items():
        t0 = time.time()
        clf.fit(X_train, y_train)
        train_time = round(time.time() - t0, 2)

        y_pred_tr = clf.predict(X_train)
        y_pred_val = clf.predict(X_val)
        y_pred_te = clf.predict(X_test)

        train_acc = accuracy_score(y_train, y_pred_tr)
        val_acc = accuracy_score(y_val, y_pred_val)
        test_acc = accuracy_score(y_test, y_pred_te)
        f1_mac = f1_score(y_test, y_pred_te, average="macro")
        f1_wt = f1_score(y_test, y_pred_te, average="weighted")
        prec_mac = precision_score(y_test, y_pred_te, average="macro")
        rec_mac = recall_score(y_test, y_pred_te, average="macro")

        # 5-fold stratified CV on intra-network scenarios
        cv_mean, cv_std = None, None
        if not cross:
            cv_splitter = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
            # Use full dataset for 5-fold CV
            cv_scores = cross_val_score(
                get_models(len(CLASSES))[model_name],
                df[CORE_FEATURES].values,
                df["label"].values,
                cv=cv_splitter,
                scoring="accuracy",
                n_jobs=-1,
            )
            cv_mean = float(np.mean(cv_scores))
            cv_std = float(np.std(cv_scores))

        model_dir = scen_dir / model_name
        model_dir.mkdir(parents=True, exist_ok=True)
        cm = confusion_matrix(y_test, y_pred_te)
        save_confusion_matrix(
            cm,
            CLASSES,
            model_dir / "confusion_matrix.png",
            model_dir / "confusion_matrix.csv",
            f"{model_name} — {scenario_name}",
        )

        report_txt = (
            f"Model: {model_name} | Scenario: {scenario_name}\n"
            f"Train Samples: {len(X_train):,} | Val Samples: {len(X_val):,} | Test Samples: {len(X_test):,}\n"
            f"Train Time: {train_time:.2f}s\n"
            f"Test Accuracy: {test_acc:.4f} | Macro F1: {f1_mac:.4f} | Weighted F1: {f1_wt:.4f}\n"
        )
        if cv_mean is not None:
            report_txt += f"5-Fold CV Accuracy: {cv_mean:.4f} +/- {cv_std:.4f}\n"
        report_txt += "\n--- CLASSIFICATION REPORT (TEST SET) ---\n"
        report_txt += classification_report(y_test, y_pred_te, target_names=CLASSES, digits=4)
        (model_dir / "classification_report.txt").write_text(report_txt)

        print(
            f"  {model_name:14s} | Test Acc: {test_acc*100:6.2f}% | Macro-F1: {f1_mac*100:6.2f}%"
            + (f" | 5-Fold CV: {cv_mean*100:6.2f}%" if cv_mean is not None else "")
            + f" | Time: {train_time:.2f}s"
        )

        records.append({
            "scenario": scenario_name,
            "model": model_name,
            "train_samples": len(X_train),
            "val_samples": len(X_val),
            "test_samples": len(X_test),
            "train_acc": round(train_acc, 4),
            "val_acc": round(val_acc, 4),
            "test_acc": round(test_acc, 4),
            "f1_macro": round(f1_mac, 4),
            "f1_weighted": round(f1_wt, 4),
            "precision_macro": round(prec_mac, 4),
            "recall_macro": round(rec_mac, 4),
            "cv_acc_mean": round(cv_mean, 4) if cv_mean is not None else np.nan,
            "cv_acc_std": round(cv_std, 4) if cv_std is not None else np.nan,
            "train_time_s": train_time,
        })

    return records


def recall_at_fpr_threshold(y_true: np.ndarray, y_prob: np.ndarray, max_fpr: float):
    fpr, tpr, thresholds = roc_curve(y_true, y_prob)
    valid = np.where(fpr <= max_fpr)[0]
    if len(valid) == 0:
        return 0.0, 0.0, 1.0
    idx = valid[-1]
    thr = thresholds[idx]
    preds = (y_prob >= thr).astype(int)
    prec = precision_score(y_true, preds, zero_division=0)
    return float(tpr[idx]), float(fpr[idx]), float(prec)


def evaluate_binary_and_low_fpr(df_unified: pd.DataFrame, df_jio: pd.DataFrame, df_airtel: pd.DataFrame):
    print("\n=== Running Binary Detection (Encrypted DNS vs Encrypted Web) & Low-FPR Analysis ===")
    binary_records = []
    roc_plot_data = {}

    scenarios = [
        ("UNIFIED_MULTI_ISP", df_unified, False, None, None),
        ("JIO_ONLY", df_jio, False, None, None),
        ("AIRTEL_ONLY", df_airtel, False, None, None),
        ("CROSS_JIO_TO_AIRTEL", None, True, df_jio, df_airtel),
        ("CROSS_AIRTEL_TO_JIO", None, True, df_airtel, df_jio),
    ]

    for scen_name, df_src, cross, df_tr, df_te in scenarios:
        if not cross:
            X = df_src[CORE_FEATURES].values
            y = df_src["binary_label"].values
            X_train, X_test, y_train, y_test = train_test_split(
                X, y, test_size=0.20, random_state=42, stratify=y
            )
        else:
            X_train, y_train = df_tr[CORE_FEATURES].values, df_tr["binary_label"].values
            X_test, y_test = df_te[CORE_FEATURES].values, df_te["binary_label"].values

        for model_name, clf in get_models(num_classes=2).items():
            clf.fit(X_train, y_train)
            y_pred = clf.predict(X_test)
            y_prob = clf.predict_proba(X_test)[:, 1]

            tn, fp, fn, tp = confusion_matrix(y_test, y_pred).ravel()
            acc = accuracy_score(y_test, y_pred)
            prec = precision_score(y_test, y_pred)
            rec = recall_score(y_test, y_pred)
            f1 = f1_score(y_test, y_pred)
            roc_auc = roc_auc_score(y_test, y_prob)
            web_fpr = fp / (fp + tn)

            r_10, f_10, p_10 = recall_at_fpr_threshold(y_test, y_prob, 0.010)
            r_05, f_05, p_05 = recall_at_fpr_threshold(y_test, y_prob, 0.005)
            r_01, f_01, p_01 = recall_at_fpr_threshold(y_test, y_prob, 0.001)

            if scen_name == "UNIFIED_MULTI_ISP":
                fpr_arr, tpr_arr, _ = roc_curve(y_test, y_prob)
                roc_plot_data[model_name] = (fpr_arr, tpr_arr, roc_auc)

            binary_records.append({
                "scenario": scen_name,
                "model": model_name,
                "accuracy": round(acc, 4),
                "dns_precision": round(prec, 4),
                "dns_recall": round(rec, 4),
                "f1_score": round(f1, 4),
                "roc_auc": round(roc_auc, 4),
                "web_fpr": round(web_fpr, 4),
                "tp": int(tp),
                "fp": int(fp),
                "fn": int(fn),
                "tn": int(tn),
                "recall_at_fpr_1pct": round(r_10, 4),
                "precision_at_fpr_1pct": round(p_10, 4),
                "recall_at_fpr_0_5pct": round(r_05, 4),
                "precision_at_fpr_0_5pct": round(p_05, 4),
                "recall_at_fpr_0_1pct": round(r_01, 4),
                "precision_at_fpr_0_1pct": round(p_01, 4),
            })

            if scen_name == "UNIFIED_MULTI_ISP":
                print(
                    f"  [Unified Binary] {model_name:14s} | Acc: {acc*100:5.2f}% | Prec: {prec*100:5.2f}% | "
                    f"Rec: {rec*100:5.2f}% | AUC: {roc_auc:.4f} | Rec@0.5%FPR: {r_05*100:5.2f}%"
                )

    return pd.DataFrame(binary_records), roc_plot_data


def evaluate_feature_importance_and_ablation(
    df_unified: pd.DataFrame, df_jio: pd.DataFrame, df_airtel: pd.DataFrame
):
    print("\n=== Running Feature Importance & Feature Ablation Study ===")
    # 1. Feature Importances on Unified Dataset
    X_u = df_unified[CORE_FEATURES].values
    y_u = df_unified["label"].values
    X_tr, X_te, y_tr, y_te = train_test_split(X_u, y_u, test_size=0.30, random_state=42, stratify=y_u)

    imp_rows = []
    for m_name in ["Random_Forest", "XGBoost", "Decision_Tree"]:
        clf = get_models(len(CLASSES))[m_name]
        clf.fit(X_tr, y_tr)
        for feat, imp in zip(CORE_FEATURES, clf.feature_importances_):
            imp_rows.append({
                "model": m_name,
                "feature": feat,
                "importance": round(float(imp), 4),
                "importance_pct": round(float(imp) * 100, 2),
            })
    imp_df = pd.DataFrame(imp_rows)
    print("Feature Importances (Random Forest):")
    print(imp_df[imp_df["model"] == "Random_Forest"].to_string(index=False))

    # 2. Feature Ablation across Same-Network and Cross-Network
    ablation_configs = [
        ("All 4 Features (Size + Timing)", CORE_FEATURES),
        ("Size-Only (L_i, L_{i-1})", ["Current packet size", "Previous packet size"]),
        ("Timing-Only (dT_i, dT_{i-1})", ["Current time gap", "Previous time gap"]),
        ("All 4 Features + Direction", CORE_FEATURES + ["direction"]),
    ]

    ablation_rows = []
    for cfg_name, cols in ablation_configs:
        for model_name in ["Random_Forest", "XGBoost", "Decision_Tree", "MLP"]:
            # Same-network (Unified 70/30)
            clf_u = get_models(len(CLASSES))[model_name]
            X_tr_u, X_te_u, y_tr_u, y_te_u = train_test_split(
                df_unified[cols].values, df_unified["label"].values, test_size=0.30, random_state=42, stratify=df_unified["label"].values
            )
            clf_u.fit(X_tr_u, y_tr_u)
            acc_unified = accuracy_score(y_te_u, clf_u.predict(X_te_u))

            # Same-network Jio (70/30)
            X_tr_j, X_te_j, y_tr_j, y_te_j = train_test_split(
                df_jio[cols].values, df_jio["label"].values, test_size=0.30, random_state=42, stratify=df_jio["label"].values
            )
            clf_j = get_models(len(CLASSES))[model_name]
            clf_j.fit(X_tr_j, y_tr_j)
            acc_jio = accuracy_score(y_te_j, clf_j.predict(X_te_j))

            # Cross-network Jio -> Airtel (full Jio train -> full Airtel test)
            clf_ja = get_models(len(CLASSES))[model_name]
            clf_ja.fit(df_jio[cols].values, df_jio["label"].values)
            acc_j2a = accuracy_score(df_airtel["label"].values, clf_ja.predict(df_airtel[cols].values))

            # Cross-network Airtel -> Jio (full Airtel train -> full Jio test)
            clf_aj = get_models(len(CLASSES))[model_name]
            clf_aj.fit(df_airtel[cols].values, df_airtel["label"].values)
            acc_a2j = accuracy_score(df_jio["label"].values, clf_aj.predict(df_jio[cols].values))

            ablation_rows.append({
                "feature_config": cfg_name,
                "model": model_name,
                "unified_acc": round(acc_unified, 4),
                "jio_same_acc": round(acc_jio, 4),
                "cross_jio_to_airtel_acc": round(acc_j2a, 4),
                "cross_airtel_to_jio_acc": round(acc_a2j, 4),
                "drop_jio_to_airtel": round(acc_jio - acc_j2a, 4),
            })
            if model_name == "Random_Forest":
                print(
                    f"  [Ablation RF] {cfg_name:30s} | Unified: {acc_unified*100:5.2f}% | "
                    f"Jio Same: {acc_jio*100:5.2f}% | Jio->Airtel: {acc_j2a*100:5.2f}% | Airtel->Jio: {acc_a2j*100:5.2f}%"
                )

    return imp_df, pd.DataFrame(ablation_rows)


def main():
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    PER_SCENARIO_DIR.mkdir(parents=True, exist_ok=True)
    PLOTS_DIR.mkdir(parents=True, exist_ok=True)

    df_unified = pd.read_csv(DATASET_DIR / "unified_jio_airtel_dataset.csv")
    df_jio = pd.read_csv(DATASET_DIR / "jio_combined_dataset.csv")
    df_airtel = pd.read_csv(DATASET_DIR / "airtel_combined_dataset.csv")

    for d in (df_unified, df_jio, df_airtel):
        d["label"] = d["traffic_class"].map(CLASS_TO_ID)

    # 1. Run 5-class multi-protocol scenarios
    all_records = []
    all_records += evaluate_multiclass_scenario("UNIFIED_MULTI_ISP", df=df_unified)
    all_records += evaluate_multiclass_scenario("JIO_ONLY", df=df_jio)
    all_records += evaluate_multiclass_scenario("AIRTEL_ONLY", df=df_airtel)
    all_records += evaluate_multiclass_scenario("CROSS_JIO_TO_AIRTEL", cross=True, df_train_ext=df_jio, df_test_ext=df_airtel)
    all_records += evaluate_multiclass_scenario("CROSS_AIRTEL_TO_JIO", cross=True, df_train_ext=df_airtel, df_test_ext=df_jio)

    master_df = pd.DataFrame(all_records)
    master_df.to_csv(RESULTS_DIR / "master_results_summary.csv", index=False)

    # 2. Binary DNS vs Web & Low-FPR Analysis
    binary_df, roc_plot_data = evaluate_binary_and_low_fpr(df_unified, df_jio, df_airtel)
    binary_df.to_csv(RESULTS_DIR / "binary_dns_vs_web_results.csv", index=False)

    # Plot ROC Curve for Unified Binary
    fig, ax = plt.subplots(figsize=(7.5, 6))
    for m_name, (fpr_arr, tpr_arr, r_auc) in roc_plot_data.items():
        ax.plot(fpr_arr, tpr_arr, lw=2, label=f"{m_name} (AUC = {r_auc:.4f})")
    ax.axvline(0.005, color="#DC2626", linestyle="--", lw=1.2, label="0.5% Web FPR Threshold")
    ax.set_xlim([0.0, 0.10])
    ax.set_ylim([0.50, 1.01])
    ax.set_xlabel("False Positive Rate (Web Traffic Misclassified as DNS)", fontsize=10)
    ax.set_ylabel("True Positive Rate (Encrypted DNS Recall)", fontsize=10)
    ax.set_title("Low-FPR Surveillance Operating Region (Unified Dataset)", fontsize=12, fontweight="bold")
    ax.legend(loc="lower right", fontsize=9)
    ax.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig(PLOTS_DIR / "roc_and_low_fpr_analysis.png", dpi=150)
    plt.close()

    # 3. Feature Importance & Feature Ablation
    imp_df, ablation_df = evaluate_feature_importance_and_ablation(df_unified, df_jio, df_airtel)
    imp_df.to_csv(RESULTS_DIR / "feature_importance.csv", index=False)
    ablation_df.to_csv(RESULTS_DIR / "feature_ablation_results.csv", index=False)

    print("\n✅ All fresh ML experiments completed and saved to:", RESULTS_DIR)


if __name__ == "__main__":
    main()
