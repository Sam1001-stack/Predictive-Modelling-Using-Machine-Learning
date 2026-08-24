"""
One-command reproduction of the IAI credit-default assignment.

The PDF report text is treated as frozen. This script only recomputes
metrics/figures and prints a comparison; it never edits the report.

Usage:
    python run_assignment.py              # full pipeline (matches Appendix B + RF tuning)
    python run_assignment.py --compare-only
    python run_assignment.py --search     # re-run RandomizedSearchCV instead of reported params

Place Credit_Card.csv next to this file or in repo/.
"""

from __future__ import annotations

import argparse
import json
import warnings

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
import shap
from sklearn.calibration import CalibratedClassifierCV
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix, roc_curve
from sklearn.model_selection import RandomizedSearchCV, StratifiedShuffleSplit, train_test_split
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.svm import LinearSVC
from sklearn.tree import DecisionTreeClassifier
from xgboost import XGBClassifier

from credit_default_analysis import (
    DATA,
    FIG,
    OUT,
    TARGET,
    as_cat_str,
    load_and_repair,
    metrics_dict,
    savefig,
)

warnings.filterwarnings("ignore")
sns.set_theme(style="whitegrid", context="paper", font_scale=1.05)

# Frozen Table 3 / Table 1 values copied from the PDF. Do not edit these to
# "fit" a new run — they are the comparison target.
REPORT_TABLE3 = {
    "Logistic Regression": {"accuracy": 0.822, "precision": 0.575, "recall": 0.261, "f1": 0.359, "roc_auc": 0.751},
    "Linear SVM": {"accuracy": 0.819, "precision": 0.560, "recall": 0.249, "f1": 0.345, "roc_auc": 0.749},
    "Decision Tree": {"accuracy": 0.840, "precision": 0.633, "recall": 0.387, "f1": 0.480, "roc_auc": 0.667},
    "Random Forest": {"accuracy": 0.859, "precision": 0.815, "recall": 0.341, "f1": 0.481, "roc_auc": 0.874},
    "K-Nearest Neighbors": {"accuracy": 0.831, "precision": 0.607, "recall": 0.324, "f1": 0.422, "roc_auc": 0.732},
    "XGBoost": {"accuracy": 0.849, "precision": 0.727, "recall": 0.336, "f1": 0.459, "roc_auc": 0.791},
    "XGBoost (tuned)": {"accuracy": 0.835, "precision": 0.589, "recall": 0.461, "f1": 0.517, "roc_auc": 0.791},
    "Random Forest (tuned)": {"accuracy": 0.846, "precision": 0.612, "recall": 0.533, "f1": 0.570, "roc_auc": 0.841},
}

REPORT_TABLE1 = {
    "LIMIT_BAL": {"mean": 184669, "median": 140000, "std": 235932, "min": 10000, "max": 5600000},
    "AGE": {"mean": 35.518, "median": 34, "std": 9.237, "min": 21, "max": 79},
    "BILL_AMT_SUM": {"mean": 270325, "median": 127192, "std": 379137, "min": -336259, "max": 5263883},
    "LIMIT_BAL_LOG": {"mean": 11.698, "median": 11.849, "std": 0.967, "min": 9.210, "max": 15.538},
    "risk_leak": {"mean": 0.192, "median": 0.031, "std": 0.406, "min": -0.385, "max": 1.396},
}

# Hyperparameters recorded in Chapter Three / Appendix A of the frozen report.
REPORTED_XGB_TUNED = {
    "n_estimators": 250,
    "max_depth": 3,
    "learning_rate": 0.05,
    "scale_pos_weight": 2.0,
    "min_child_weight": 3,
    "subsample": 1.0,
    "colsample_bytree": 0.7,
    "reg_lambda": 5.0,
}
REPORTED_RF_TUNED = {
    "n_estimators": 600,
    "min_samples_leaf": 2,
    "min_samples_split": 5,
    "max_features": "sqrt",
    "max_depth": None,
    "class_weight": "balanced",
}


def prepare_features(df: pd.DataFrame, drop_leak: bool) -> pd.DataFrame:
    drop_cols = ["ID", TARGET]
    if drop_leak:
        drop_cols.append("risk_leak")
    feature_df = df.drop(columns=drop_cols).copy()
    feature_df["EDUCATION"] = feature_df["EDUCATION"].replace({0: 4, 5: 4, 6: 4})
    feature_df["MARRIAGE"] = feature_df["MARRIAGE"].replace({0: 3})
    for col in ["SEX", "EDUCATION", "MARRIAGE", "RISK_RATING"]:
        feature_df[col] = as_cat_str(feature_df[col])
    feature_df["CITY"] = feature_df["CITY"].astype(object)
    return feature_df


def make_preprocessor(feature_df: pd.DataFrame) -> tuple[ColumnTransformer, list[str], list[str]]:
    cat_features = ["SEX", "EDUCATION", "MARRIAGE", "CITY", "RISK_RATING"]
    num_features = [c for c in feature_df.columns if c not in cat_features]
    preprocessor = ColumnTransformer(
        transformers=[
            (
                "num",
                Pipeline(
                    [
                        ("imputer", SimpleImputer(strategy="median")),
                        ("scaler", StandardScaler()),
                    ]
                ),
                num_features,
            ),
            (
                "cat",
                Pipeline(
                    [
                        ("imputer", SimpleImputer(strategy="most_frequent")),
                        ("onehot", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
                    ]
                ),
                cat_features,
            ),
        ]
    )
    return preprocessor, num_features, cat_features


def default_models() -> dict:
    return {
        "Logistic Regression": LogisticRegression(max_iter=1000, random_state=42),
        "Linear SVM": CalibratedClassifierCV(
            LinearSVC(C=1.0, max_iter=4000, random_state=42, dual="auto"),
            cv=3,
            method="sigmoid",
        ),
        "Decision Tree": DecisionTreeClassifier(random_state=42),
        "Random Forest": RandomForestClassifier(n_estimators=100, random_state=42, n_jobs=-1),
        "K-Nearest Neighbors": KNeighborsClassifier(n_neighbors=5),
        "XGBoost": XGBClassifier(
            n_estimators=100,
            max_depth=6,
            learning_rate=0.3,
            objective="binary:logistic",
            eval_metric="logloss",
            tree_method="hist",
            random_state=42,
            n_jobs=-1,
        ),
    }


def evaluate_models(models, preprocessor, X_train, X_test, y_train, y_test, tag: str):
    eval_rows, cms, roc_data, fitted = {}, {}, {}, {}
    for name, model in models.items():
        print(f"{tag} training {name} ...", flush=True)
        pipe = Pipeline([("prep", preprocessor), ("model", model)])
        pipe.fit(X_train, y_train)
        fitted[name] = pipe
        proba = pipe.predict_proba(X_test)[:, 1]
        pred = (proba >= 0.5).astype(int)
        eval_rows[name] = metrics_dict(y_test, pred, proba)
        fpr, tpr, _ = roc_curve(y_test, proba)
        roc_data[name] = {"fpr": fpr.tolist(), "tpr": tpr.tolist(), "auc": eval_rows[name]["roc_auc"]}
        cms[name] = confusion_matrix(y_test, pred).tolist()
        print(f"  {name}: {eval_rows[name]}", flush=True)
    return eval_rows, cms, roc_data, fitted


def run_eda(df: pd.DataFrame, raw: pd.DataFrame) -> dict:
    results = {}
    missing_counts = {}
    for col in raw.columns:
        n = int((raw[col].isna() | (raw[col].astype(str).str.strip() == "")).sum())
        if n:
            missing_counts[col] = n
    results["n_rows"] = int(len(df))
    results["n_cols"] = int(df.shape[1])
    results["missing_counts"] = missing_counts
    miss_cols = ["LIMIT_BAL", "SEX", "EDUCATION", "MARRIAGE", "AGE", "PAY_AMT1", "PAY_AMT2"]
    results["missing_any_rows"] = int((raw[miss_cols].isna().any(axis=1) | raw[miss_cols].eq("").any(axis=1)).sum())

    y = df[TARGET]
    results["target_counts"] = {str(k): int(v) for k, v in y.value_counts().items()}
    results["default_rate"] = float(y.mean())
    results["imbalance_ratio"] = float((y == 0).sum() / max((y == 1).sum(), 1))

    key_num = ["LIMIT_BAL", "AGE", "BILL_AMT_SUM", "LIMIT_BAL_LOG", "risk_leak"]
    desc = df[key_num].describe().T
    desc["median"] = df[key_num].median()
    results["descriptive"] = {
        c: {
            "mean": float(desc.loc[c, "mean"]),
            "median": float(desc.loc[c, "median"]),
            "std": float(desc.loc[c, "std"]),
            "min": float(desc.loc[c, "min"]),
            "max": float(desc.loc[c, "max"]),
        }
        for c in key_num
    }

    cat_rates = {}
    for col in ["SEX", "EDUCATION", "MARRIAGE", "RISK_RATING"]:
        g = df.groupby(col)[TARGET].agg(["mean", "count"])
        cat_rates[col] = {
            str(idx): {"default_rate": float(row["mean"]), "n": int(row["count"])}
            for idx, row in g.iterrows()
        }
    results["categorical_default_rates"] = cat_rates
    results["city_nunique"] = int(df["CITY"].nunique())
    results["pay0_default_rate"] = {str(k): float(v) for k, v in df.groupby("PAY_0")[TARGET].mean().items()}

    corr_cols = key_num + [f"PAY_{i}" for i in [0, 2, 3, 4, 5, 6]] + ["RISK_RATING", TARGET]
    corr = df[corr_cols].corr()
    target_corr = corr[TARGET].drop(TARGET).sort_values(key=abs, ascending=False)
    results["target_correlations"] = {k: float(v) for k, v in target_corr.items()}

    fig, ax = plt.subplots(figsize=(6.2, 3.8))
    counts = y.value_counts().sort_index()
    bars = ax.bar(["No default (0)", "Default (1)"], counts.values, color=["#4C78A8", "#E45756"], width=0.55)
    for b, n in zip(bars, counts.values):
        ax.text(b.get_x() + b.get_width() / 2, n + 400, f"{n:,}\n({n / len(df):.1%})", ha="center", va="bottom", fontsize=9)
    ax.set_ylabel("Number of clients")
    ax.set_title("Class distribution of default.payment.next.month")
    ax.set_ylim(0, counts.max() * 1.18)
    savefig("fig01_class_imbalance.png")

    fig, axes = plt.subplots(2, 3, figsize=(10.5, 6.2))
    for ax, col in zip(axes.ravel(), key_num):
        sns.histplot(df[col].dropna(), bins=40, ax=ax, color="#4C78A8", edgecolor="white")
        ax.set_title(col)
        ax.set_xlabel("")
    axes.ravel()[-1].axis("off")
    fig.suptitle("Distributions of key numerical features", y=1.01)
    savefig("fig02_histograms.png")

    fig, axes = plt.subplots(1, 5, figsize=(11.5, 3.8))
    for ax, col in zip(axes, key_num):
        sns.boxplot(data=df, x=TARGET, y=col, ax=ax, palette=["#4C78A8", "#E45756"])
        ax.set_xlabel("Default")
        ax.set_title(col)
    fig.suptitle("Key numerical features by default status", y=1.03)
    savefig("fig03_boxplots.png")

    fig, axes = plt.subplots(2, 2, figsize=(9.5, 6.5))
    labels = {
        "SEX": {1: "Male", 2: "Female"},
        "EDUCATION": {1: "Graduate", 2: "University", 3: "High school", 4: "Other", 5: "Unknown", 6: "Unknown", 0: "Unknown"},
        "MARRIAGE": {1: "Married", 2: "Single", 3: "Other", 0: "Unknown"},
        "RISK_RATING": {1: "Low (1)", 2: "Medium (2)", 3: "High (3)"},
    }
    for ax, col in zip(axes.ravel(), ["SEX", "EDUCATION", "MARRIAGE", "RISK_RATING"]):
        tmp = df[[col, TARGET]].dropna()
        mapped = tmp[col].map(labels[col]).fillna("Missing")
        order = list(dict.fromkeys(labels[col].values()))
        rates = tmp.assign(lab=mapped).groupby("lab")[TARGET].mean()
        rates = rates.reindex([o for o in order if o in rates.index])
        sns.barplot(x=rates.index, y=rates.values, ax=ax, color="#4C78A8")
        ax.set_ylabel("Default rate")
        ax.set_xlabel("")
        ax.set_title(col)
        ax.tick_params(axis="x", rotation=20)
        ax.set_ylim(0, max(0.55, rates.max() * 1.15 if len(rates) else 0.55))
    fig.suptitle("Default rate by demographic and risk categories", y=1.02)
    savefig("fig04_categorical_default_rates.png")

    fig, ax = plt.subplots(figsize=(7.8, 3.8))
    pay_rate = df.groupby("PAY_0")[TARGET].mean()
    ax.bar(pay_rate.index.astype(int), pay_rate.values, color="#E45756", width=0.7)
    ax.set_xlabel("PAY_0 (repayment status, September)")
    ax.set_ylabel("Default rate")
    ax.set_title("Default rate rises sharply with recent payment delay")
    savefig("fig05_pay0_default_rate.png")

    fig, ax = plt.subplots(figsize=(8.8, 6.6))
    sns.heatmap(corr, cmap="vlag", center=0, annot=True, fmt=".2f", ax=ax, annot_kws={"size": 7})
    ax.set_title("Pearson correlations among key features and the target")
    savefig("fig06_correlation_heatmap.png")

    fig, ax = plt.subplots(figsize=(8.5, 3.8))
    city_rate = df.groupby("CITY")[TARGET].mean().sort_values(ascending=False)
    ax.bar(range(len(city_rate)), city_rate.values, color="#4C78A8")
    ax.set_xlabel("City (sorted by default rate)")
    ax.set_ylabel("Default rate")
    ax.set_title("Default rate across 50 anonymised city labels")
    ax.set_xticks([])
    savefig("fig07_city_default_rates.png")

    results["sex_default"] = {
        "male": float(df.loc[df["SEX"] == 1, TARGET].mean()),
        "female": float(df.loc[df["SEX"] == 2, TARGET].mean()),
    }
    results["risk_leak_range"] = [float(df["risk_leak"].min()), float(df["risk_leak"].max())]
    return results


def round3(value: float) -> float:
    return round(float(value) + 1e-12, 3)


def compare_to_report(results: dict) -> list[dict]:
    rows = []
    desc = results.get("descriptive", {})
    for feat, expected in REPORT_TABLE1.items():
        got = desc.get(feat, {})
        for stat, exp in expected.items():
            actual = got.get(stat)
            if actual is None:
                rows.append({"check": f"Table1 {feat}.{stat}", "report": exp, "code": None, "match": False})
                continue
            if stat in ("mean", "std") and feat in ("LIMIT_BAL", "BILL_AMT_SUM"):
                ok = abs(actual - exp) < 1.0
            elif feat == "LIMIT_BAL" and stat in ("median", "min", "max"):
                ok = abs(actual - exp) < 1.0
            else:
                ok = abs(round(actual, 3) - round(float(exp), 3)) <= 0.001 or abs(actual - exp) / max(abs(exp), 1e-9) < 0.002
            rows.append({"check": f"Table1 {feat}.{stat}", "report": exp, "code": actual, "match": bool(ok)})

    baseline = results.get("baseline_metrics", {})
    tuned_xgb = results.get("tuning", {}).get("test_metrics_after", {})
    tuned_rf = results.get("rf_tuning", {}).get("test_metrics_after", {})
    mapping = {
        "Logistic Regression": baseline.get("Logistic Regression"),
        "Linear SVM": baseline.get("Linear SVM"),
        "Decision Tree": baseline.get("Decision Tree"),
        "Random Forest": baseline.get("Random Forest"),
        "K-Nearest Neighbors": baseline.get("K-Nearest Neighbors"),
        "XGBoost": baseline.get("XGBoost"),
        "XGBoost (tuned)": tuned_xgb,
        "Random Forest (tuned)": tuned_rf,
    }
    for model, expected in REPORT_TABLE3.items():
        got = mapping.get(model) or {}
        for metric, exp in expected.items():
            actual = got.get(metric)
            if actual is None:
                rows.append({"check": f"Table3 {model} {metric}", "report": exp, "code": None, "match": False})
                continue
            ok = round3(actual) == round3(exp)
            rows.append({"check": f"Table3 {model} {metric}", "report": exp, "code": actual, "match": bool(ok)})

    counts = results.get("target_counts", {})
    rows.append({"check": "n_rows", "report": 34788, "code": results.get("n_rows"), "match": results.get("n_rows") == 34788})
    rows.append({"check": "n_default", "report": 6656, "code": counts.get("1"), "match": counts.get("1") == 6656})
    rows.append({"check": "n_non_default", "report": 28132, "code": counts.get("0"), "match": counts.get("0") == 28132})
    rows.append({"check": "split_train", "report": 27830, "code": results.get("split", {}).get("n_train"), "match": results.get("split", {}).get("n_train") == 27830})
    rows.append({"check": "split_test", "report": 6958, "code": results.get("split", {}).get("n_test"), "match": results.get("split", {}).get("n_test") == 6958})
    return rows


def print_comparison(rows: list[dict]) -> None:
    print("\n=== Comparison with frozen PDF report (text not modified) ===")
    mismatches = [r for r in rows if not r["match"]]
    matches = [r for r in rows if r["match"]]
    print(f"Matched {len(matches)} / {len(rows)} numeric claims (3 d.p. for Table 3).")
    if mismatches:
        print("Differences:")
        for r in mismatches:
            print(f"  DIFF {r['check']}: report={r['report']}  code={r['code']}")
    else:
        print("All compared numeric claims match the frozen report.")


def plot_confusion_and_roc(models, cms, eval_rows, roc_data):
    fig, axes = plt.subplots(2, 3, figsize=(10.8, 6.6))
    for ax, name in zip(axes.ravel(), models.keys()):
        cm = np.array(cms[name])
        sns.heatmap(cm, annot=True, fmt="d", cmap="Blues", ax=ax, cbar=False)
        ax.set_title(f"{name}\nAUC={eval_rows[name]['roc_auc']:.3f}")
        ax.set_xlabel("Predicted")
        ax.set_ylabel("Actual")
        ax.set_xticklabels(["0", "1"])
        ax.set_yticklabels(["0", "1"])
    fig.suptitle("Test-set confusion matrices without risk_leak (threshold = 0.5)", y=1.02)
    savefig("fig08_confusion_matrices.png")

    fig, ax = plt.subplots(figsize=(7.4, 5.6))
    for name, dat in roc_data.items():
        ax.plot(dat["fpr"], dat["tpr"], label=f"{name} (AUC={dat['auc']:.3f})", lw=1.8)
    ax.plot([0, 1], [0, 1], "--", color="grey", lw=1)
    ax.set_xlabel("False positive rate")
    ax.set_ylabel("True positive rate")
    ax.set_title("ROC curves without risk_leak (held-out test set)")
    ax.legend(loc="lower right", fontsize=8)
    savefig("fig09_roc_curves.png")


def shap_tuned_xgboost(pipe, X_test):
    print("SHAP on tuned XGBoost without risk_leak ...", flush=True)
    X_test_trans = pipe.named_steps["prep"].transform(X_test)
    feat_names = [n.replace("num__", "").replace("cat__", "") for n in pipe.named_steps["prep"].get_feature_names_out()]
    explainer = shap.TreeExplainer(pipe.named_steps["model"])
    rng = np.random.RandomState(42)
    idx = rng.choice(X_test_trans.shape[0], size=min(800, X_test_trans.shape[0]), replace=False)
    shap_values = explainer.shap_values(X_test_trans[idx])
    if isinstance(shap_values, list):
        shap_values = shap_values[1]
    mean_abs = np.abs(shap_values).mean(axis=0)
    order = np.argsort(mean_abs)[::-1]

    plt.figure(figsize=(8.2, 6.2))
    shap.summary_plot(shap_values, X_test_trans[idx], feature_names=feat_names, show=False, max_display=18)
    plt.title("SHAP summary, tuned XGBoost without risk_leak (800 test cases)")
    savefig("fig11_shap_summary.png")

    fig, ax = plt.subplots(figsize=(7.8, 5.4))
    top_idx = order[:12]
    ax.barh([feat_names[i] for i in top_idx][::-1], mean_abs[top_idx][::-1], color="#4C78A8")
    ax.set_xlabel("Mean |SHAP value|")
    ax.set_title("Global feature importance without risk_leak")
    savefig("fig12_shap_bar.png")
    return [{"feature": feat_names[i], "mean_abs_shap": float(mean_abs[i])} for i in order[:18]]


def run_pipeline(do_search: bool) -> dict:
    df = load_and_repair()
    raw = pd.read_csv(DATA, sep=";", dtype=str)
    results = run_eda(df, raw)
    y = df[TARGET]

    # Leakage demonstration (not used for Table 3).
    feat_leak = prepare_features(df, drop_leak=False)
    prep_leak, _, _ = make_preprocessor(feat_leak)
    Xl_train, Xl_test, yl_train, yl_test = train_test_split(feat_leak, y, test_size=0.20, random_state=42, stratify=y)
    leak_rows, _, _, _ = evaluate_models(default_models(), prep_leak, Xl_train, Xl_test, yl_train, yl_test, "Leak")
    results["leak_metrics"] = leak_rows

    # Honest evaluation without risk_leak (Table 3).
    feature_df = prepare_features(df, drop_leak=True)
    preprocessor, _, _ = make_preprocessor(feature_df)
    X_train, X_test, y_train, y_test = train_test_split(feature_df, y, test_size=0.20, random_state=42, stratify=y)
    results["split"] = {
        "ratio": "80/20 stratified",
        "n_train": int(len(X_train)),
        "n_test": int(len(X_test)),
        "train_default_rate": float(y_train.mean()),
        "test_default_rate": float(y_test.mean()),
    }

    models = default_models()
    eval_rows, cms, roc_data, _ = evaluate_models(models, preprocessor, X_train, X_test, y_train, y_test, "No-leak")
    results["baseline_metrics"] = eval_rows
    results["confusion_matrices"] = cms
    results["ranking_by_auc"] = [n for n, _ in sorted(eval_rows.items(), key=lambda kv: kv[1]["roc_auc"], reverse=True)]
    results["best_untuned"] = results["ranking_by_auc"][0]
    plot_confusion_and_roc(models, cms, eval_rows, roc_data)

    if do_search:
        print("RandomizedSearchCV for XGBoost ...", flush=True)
        xgb_search = RandomizedSearchCV(
            estimator=Pipeline(
                [
                    ("prep", preprocessor),
                    (
                        "model",
                        XGBClassifier(
                            objective="binary:logistic",
                            eval_metric="logloss",
                            tree_method="hist",
                            random_state=42,
                            n_jobs=-1,
                        ),
                    ),
                ]
            ),
            param_distributions={
                "model__n_estimators": [150, 250, 400],
                "model__max_depth": [3, 4, 6],
                "model__learning_rate": [0.03, 0.05, 0.1],
                "model__min_child_weight": [1, 3, 5],
                "model__subsample": [0.7, 0.85, 1.0],
                "model__colsample_bytree": [0.7, 0.85, 1.0],
                "model__reg_lambda": [1.0, 2.0, 5.0],
                "model__scale_pos_weight": [1.0, 2.0, 4.23],
            },
            n_iter=14,
            scoring="roc_auc",
            cv=StratifiedShuffleSplit(n_splits=3, test_size=0.2, random_state=42),
            random_state=42,
            n_jobs=-1,
            verbose=1,
        )
        xgb_search.fit(X_train, y_train)
        xgb_pipe = xgb_search.best_estimator_
        xgb_params = {k.replace("model__", ""): v for k, v in xgb_search.best_params_.items()}
        xgb_cv = float(xgb_search.best_score_)
        print("RandomizedSearchCV for Random Forest ...", flush=True)
        rf_search = RandomizedSearchCV(
            estimator=Pipeline([("prep", preprocessor), ("model", RandomForestClassifier(random_state=42, n_jobs=-1))]),
            param_distributions={
                "model__n_estimators": [200, 400, 600],
                "model__max_depth": [8, 12, 16, None],
                "model__min_samples_leaf": [1, 2, 4],
                "model__min_samples_split": [2, 5, 10],
                "model__max_features": ["sqrt", 0.4],
                "model__class_weight": [None, "balanced"],
            },
            n_iter=12,
            scoring="roc_auc",
            cv=StratifiedShuffleSplit(n_splits=3, test_size=0.2, random_state=42),
            random_state=42,
            n_jobs=-1,
            verbose=1,
        )
        rf_search.fit(X_train, y_train)
        rf_pipe = rf_search.best_estimator_
        rf_params = {k.replace("model__", ""): v for k, v in rf_search.best_params_.items()}
        rf_cv = float(rf_search.best_score_)
    else:
        print("Fitting reported tuned XGBoost / Random Forest (Chapter Three) ...", flush=True)
        xgb_params = dict(REPORTED_XGB_TUNED)
        rf_params = dict(REPORTED_RF_TUNED)
        xgb_pipe = Pipeline(
            [
                ("prep", preprocessor),
                (
                    "model",
                    XGBClassifier(
                        **xgb_params,
                        objective="binary:logistic",
                        eval_metric="logloss",
                        tree_method="hist",
                        random_state=42,
                        n_jobs=-1,
                    ),
                ),
            ]
        )
        rf_pipe = Pipeline(
            [
                ("prep", preprocessor),
                ("model", RandomForestClassifier(**rf_params, random_state=42, n_jobs=-1)),
            ]
        )
        xgb_pipe.fit(X_train, y_train)
        rf_pipe.fit(X_train, y_train)
        xgb_cv = None
        rf_cv = None

    xgb_proba = xgb_pipe.predict_proba(X_test)[:, 1]
    xgb_pred = (xgb_proba >= 0.5).astype(int)
    xgb_metrics = metrics_dict(y_test, xgb_pred, xgb_proba)
    rf_proba = rf_pipe.predict_proba(X_test)[:, 1]
    rf_pred = (rf_proba >= 0.5).astype(int)
    rf_metrics = metrics_dict(y_test, rf_pred, rf_proba)

    results["tuning"] = {
        "model": "XGBoost (risk_leak removed)",
        "search": "RandomizedSearchCV" if do_search else "reported Chapter Three params",
        "best_params": xgb_params,
        "best_cv_auc": xgb_cv,
        "test_metrics_before": eval_rows["XGBoost"],
        "test_metrics_after": xgb_metrics,
    }
    results["rf_tuning"] = {
        "model": "Random Forest (risk_leak removed)",
        "search": "RandomizedSearchCV" if do_search else "reported Chapter Three params",
        "best_params": rf_params,
        "best_cv_auc": rf_cv,
        "test_metrics_before": eval_rows["Random Forest"],
        "test_metrics_after": rf_metrics,
    }
    results["best_model_final"] = "Random Forest (tuned)"

    fig, ax = plt.subplots(figsize=(7.6, 4.1))
    labels_m = ["accuracy", "precision", "recall", "f1", "roc_auc"]
    x = np.arange(len(labels_m))
    ax.bar(x - 0.2, [eval_rows["Random Forest"][m] for m in labels_m], 0.2, label="RF default", color="#4C78A8")
    ax.bar(x, [rf_metrics[m] for m in labels_m], 0.2, label="RF tuned", color="#E45756")
    ax.bar(x + 0.2, [xgb_metrics[m] for m in labels_m], 0.2, label="XGB tuned", color="#72B7B2")
    ax.set_xticks(x)
    ax.set_xticklabels(["Accuracy", "Precision", "Recall", "F1", "ROC-AUC"])
    ax.set_ylim(0, 1.05)
    ax.set_ylabel("Score")
    ax.set_title("Test metrics: default RF vs tuned RF vs tuned XGBoost")
    ax.legend(fontsize=8)
    savefig("fig10_tuning_comparison.png")

    results["shap_top_features"] = shap_tuned_xgboost(xgb_pipe, X_test)
    results["evaluation_setting"] = "Main results exclude risk_leak; leak_metrics retain the contaminated run."
    results["figures"] = sorted([p.name for p in FIG.glob("*.png")])

    OUT.mkdir(exist_ok=True)
    with open(OUT / "results.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    pd.DataFrame(eval_rows).T.round(4).to_csv(OUT / "baseline_metrics.csv")
    print("Wrote", OUT / "results.json", flush=True)
    return results


def main():
    parser = argparse.ArgumentParser(description="Reproduce the frozen IAI assignment report with code.")
    parser.add_argument("--compare-only", action="store_true", help="Compare existing outputs/results.json to the PDF.")
    parser.add_argument("--search", action="store_true", help="Re-run RandomizedSearchCV instead of reported params.")
    args = parser.parse_args()

    if args.compare_only:
        path = OUT / "results.json"
        if not path.is_file():
            raise SystemExit(f"Missing {path}. Run without --compare-only first.")
        with open(path, encoding="utf-8") as f:
            results = json.load(f)
        print_comparison(compare_to_report(results))
        return

    results = run_pipeline(do_search=args.search)
    print_comparison(compare_to_report(results))


if __name__ == "__main__":
    main()
