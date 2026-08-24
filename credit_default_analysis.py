"""
Introduction to Artificial Intelligence — Practical Skills Assessment
Predictive Modelling Using Machine Learning (Credit Card Default)

Reproducible pipeline: data repair, EDA, preparation, training, evaluation,
hyperparameter tuning and SHAP interpretation.

Run: python credit_default_analysis.py
"""

from __future__ import annotations

import json
import warnings
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
import shap
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)
from sklearn.model_selection import RandomizedSearchCV, StratifiedShuffleSplit, train_test_split
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.svm import LinearSVC
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.calibration import CalibratedClassifierCV
from xgboost import XGBClassifier

warnings.filterwarnings("ignore")
np.random.seed(42)

ROOT = Path(__file__).resolve().parent


def find_credit_card_csv() -> Path:
    """Appendix B: csv may sit next to the scripts or in repo/."""
    candidates = [
        ROOT / "Credit_Card.csv",
        ROOT / "repo" / "Credit_Card.csv",
        Path.cwd() / "Credit_Card.csv",
        Path.cwd() / "repo" / "Credit_Card.csv",
    ]
    for path in candidates:
        if path.is_file():
            return path
    raise FileNotFoundError(
        "Credit_Card.csv not found. Place it next to this script or in repo/."
    )


DATA = find_credit_card_csv()
FIG = ROOT / "figures"
OUT = ROOT / "outputs"
FIG.mkdir(exist_ok=True)
OUT.mkdir(exist_ok=True)

sns.set_theme(style="whitegrid", context="paper", font_scale=1.05)
plt.rcParams.update(
    {
        "figure.dpi": 140,
        "savefig.dpi": 160,
        "axes.titlesize": 11,
        "axes.labelsize": 10,
        "figure.facecolor": "white",
    }
)

TARGET = "default.payment.next.month"


def parse_plain_float(value):
    if pd.isna(value):
        return np.nan
    text = str(value).strip()
    if text == "" or text.lower() == "nan":
        return np.nan
    if text.count(".") <= 1:
        try:
            return float(text)
        except ValueError:
            return np.nan
    return np.nan


def parse_risk_leak(value):
    """Repair thousand-separated floats so values sit in the documented range (~-0.4 to 1.4)."""
    if pd.isna(value):
        return np.nan
    text = str(value).strip()
    if text == "" or text.lower() == "nan":
        return np.nan
    if text.count(".") <= 1:
        try:
            return float(text)
        except ValueError:
            return np.nan
    sign = -1.0 if text.startswith("-") else 1.0
    digits = text.replace("-", "").replace(".", "")
    if not digits.isdigit():
        return np.nan
    for n_int in (1, 2, 0):
        if n_int == 0:
            candidate = sign * float("0." + digits)
        else:
            if len(digits) <= n_int:
                continue
            candidate = sign * float(digits[:n_int] + "." + digits[n_int:])
        if -2.0 <= candidate <= 2.0:
            return candidate
    return np.nan


def as_cat_str(series):
    """Store SEX / EDUCATION / MARRIAGE / RISK_RATING as strings, not ordinals."""
    out = []
    for v in series:
        if pd.isna(v):
            out.append(np.nan)
        else:
            try:
                out.append(str(int(float(v))))
            except (TypeError, ValueError):
                out.append(str(v))
    return pd.Series(out, index=series.index, dtype=object)


def load_and_repair() -> pd.DataFrame:
    raw = pd.read_csv(DATA, sep=";", dtype=str)
    df = pd.DataFrame()
    df["ID"] = raw["ID"]

    simple_cols = [
        "LIMIT_BAL",
        "SEX",
        "EDUCATION",
        "MARRIAGE",
        "AGE",
        "PAY_0",
        "PAY_2",
        "PAY_3",
        "PAY_4",
        "PAY_5",
        "PAY_6",
        "BILL_AMT1",
        "BILL_AMT2",
        "BILL_AMT3",
        "BILL_AMT4",
        "BILL_AMT5",
        "BILL_AMT6",
        "PAY_AMT1",
        "PAY_AMT2",
        "PAY_AMT3",
        "PAY_AMT4",
        "PAY_AMT5",
        "PAY_AMT6",
        TARGET,
        "BILL_AMT_SUM",
        "RISK_RATING",
    ]
    for col in simple_cols:
        df[col] = raw[col].map(parse_plain_float)

    df["risk_leak"] = raw["risk_leak"].map(parse_risk_leak)
    df["CITY"] = raw["CITY"].replace({"": np.nan, "nan": np.nan})
    df["LIMIT_BAL_LOG"] = np.where(df["LIMIT_BAL"].notna(), np.log(df["LIMIT_BAL"]), np.nan)
    bill_cols = [f"BILL_AMT{i}" for i in range(1, 7)]
    df["BILL_AMT_SUM"] = df[bill_cols].sum(axis=1, min_count=6)
    df[TARGET] = df[TARGET].astype(int)
    df["RISK_RATING"] = df["RISK_RATING"].astype(int)
    return df


def savefig(name: str):
    path = FIG / name
    plt.tight_layout()
    plt.savefig(path, bbox_inches="tight")
    plt.close()
    return str(path)


def metrics_dict(y_true, y_pred, y_score):
    return {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "precision": float(precision_score(y_true, y_pred, zero_division=0)),
        "recall": float(recall_score(y_true, y_pred, zero_division=0)),
        "f1": float(f1_score(y_true, y_pred, zero_division=0)),
        "roc_auc": float(roc_auc_score(y_true, y_score)),
    }


def main():
    df = load_and_repair()
    results = {}

    # ---- missingness on original file (before derived repairs) ----
    raw = pd.read_csv(DATA, sep=";", dtype=str)
    missing_counts = {}
    for col in raw.columns:
        n = int((raw[col].isna() | (raw[col].astype(str).str.strip() == "")).sum())
        if n:
            missing_counts[col] = n
    results["n_rows"] = int(len(df))
    results["n_cols"] = int(df.shape[1])
    results["missing_counts"] = missing_counts
    results["missing_any_rows"] = int(
        (
            raw[["LIMIT_BAL", "SEX", "EDUCATION", "MARRIAGE", "AGE", "PAY_AMT1", "PAY_AMT2"]]
            .isna()
            .any(axis=1)
            | raw[["LIMIT_BAL", "SEX", "EDUCATION", "MARRIAGE", "AGE", "PAY_AMT1", "PAY_AMT2"]]
            .eq("")
            .any(axis=1)
        ).sum()
    )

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

    # default rates by categories
    cat_rates = {}
    for col in ["SEX", "EDUCATION", "MARRIAGE", "RISK_RATING"]:
        g = df.groupby(col)[TARGET].agg(["mean", "count"])
        cat_rates[col] = {
            str(idx): {"default_rate": float(row["mean"]), "n": int(row["count"])}
            for idx, row in g.iterrows()
        }
    results["categorical_default_rates"] = cat_rates
    results["city_nunique"] = int(df["CITY"].nunique())
    results["pay0_default_rate"] = {
        str(k): float(v) for k, v in df.groupby("PAY_0")[TARGET].mean().items()
    }

    corr_cols = key_num + [f"PAY_{i}" for i in [0, 2, 3, 4, 5, 6]] + ["RISK_RATING", TARGET]
    corr = df[corr_cols].corr()
    target_corr = corr[TARGET].drop(TARGET).sort_values(key=abs, ascending=False)
    results["target_correlations"] = {k: float(v) for k, v in target_corr.items()}

    # ===================== EDA FIGURES =====================
    fig, ax = plt.subplots(figsize=(6.2, 3.8))
    counts = y.value_counts().sort_index()
    bars = ax.bar(
        ["No default (0)", "Default (1)"],
        counts.values,
        color=["#4C78A8", "#E45756"],
        width=0.55,
    )
    for b, n in zip(bars, counts.values):
        ax.text(b.get_x() + b.get_width() / 2, n + 400, f"{n:,}\n({n/len(df):.1%})", ha="center", va="bottom", fontsize=9)
    ax.set_ylabel("Number of clients")
    ax.set_title("Class distribution of default.payment.next.month")
    ax.set_ylim(0, counts.max() * 1.18)
    savefig("fig01_class_imbalance.png")

    fig, axes = plt.subplots(2, 3, figsize=(10.5, 6.2))
    hist_cols = key_num
    for ax, col in zip(axes.ravel(), hist_cols):
        sns.histplot(df[col].dropna(), bins=40, ax=ax, color="#4C78A8", edgecolor="white")
        ax.set_title(col)
        ax.set_xlabel("")
    axes.ravel()[-1].axis("off")
    fig.suptitle("Distributions of key numerical features", y=1.01)
    savefig("fig02_histograms.png")

    fig, axes = plt.subplots(1, 5, figsize=(11.5, 3.8))
    for ax, col in zip(axes, hist_cols):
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

    # ===================== MODELLING =====================
    feature_df = df.drop(columns=["ID", TARGET]).copy()
    # Collapse rare/unknown education and marriage codes before encoding
    feature_df["EDUCATION"] = feature_df["EDUCATION"].replace({0: 4, 5: 4, 6: 4})
    feature_df["MARRIAGE"] = feature_df["MARRIAGE"].replace({0: 3})

    def as_cat_str(series):
        out = []
        for v in series:
            if pd.isna(v):
                out.append(np.nan)
            else:
                try:
                    out.append(str(int(float(v))))
                except (TypeError, ValueError):
                    out.append(str(v))
        return pd.Series(out, index=series.index, dtype=object)

    feature_df["SEX"] = as_cat_str(feature_df["SEX"])
    feature_df["EDUCATION"] = as_cat_str(feature_df["EDUCATION"])
    feature_df["MARRIAGE"] = as_cat_str(feature_df["MARRIAGE"])
    feature_df["RISK_RATING"] = as_cat_str(feature_df["RISK_RATING"])
    feature_df["CITY"] = feature_df["CITY"].astype(object)

    cat_features = ["SEX", "EDUCATION", "MARRIAGE", "CITY", "RISK_RATING"]
    num_features = [c for c in feature_df.columns if c not in cat_features]

    numeric_pipe = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
        ]
    )
    categorical_pipe = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("onehot", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
        ]
    )
    preprocessor = ColumnTransformer(
        transformers=[
            ("num", numeric_pipe, num_features),
            ("cat", categorical_pipe, cat_features),
        ]
    )

    X_train, X_test, y_train, y_test = train_test_split(
        feature_df, y, test_size=0.20, random_state=42, stratify=y
    )
    results["split"] = {
        "ratio": "80/20 stratified",
        "n_train": int(len(X_train)),
        "n_test": int(len(X_test)),
        "train_default_rate": float(y_train.mean()),
        "test_default_rate": float(y_test.mean()),
    }

    # Default sklearn / library hyperparameters (recorded before tuning)
    xgb_neg, xgb_pos = int((y_train == 0).sum()), int((y_train == 1).sum())
    default_params = {
        "Logistic Regression": {
            "C": 1.0,
            "penalty": "l2",
            "solver": "lbfgs",
            "max_iter": 1000,
            "class_weight": None,
        },
        "Linear SVM": {
            "estimator": "LinearSVC",
            "C": 1.0,
            "loss": "squared_hinge",
            "max_iter": 4000,
            "class_weight": None,
            "probability": "CalibratedClassifierCV(cv=3, method='sigmoid')",
        },
        "Decision Tree": {
            "criterion": "gini",
            "max_depth": None,
            "min_samples_split": 2,
            "min_samples_leaf": 1,
            "class_weight": None,
        },
        "Random Forest": {
            "n_estimators": 100,
            "max_depth": None,
            "min_samples_split": 2,
            "max_features": "sqrt",
            "class_weight": None,
        },
        "K-Nearest Neighbors": {
            "n_neighbors": 5,
            "weights": "uniform",
            "metric": "minkowski",
            "p": 2,
        },
        "XGBoost": {
            "n_estimators": 100,
            "max_depth": 6,
            "learning_rate": 0.3,
            "subsample": 1.0,
            "colsample_bytree": 1.0,
            "objective": "binary:logistic",
            "eval_metric": "logloss",
            "tree_method": "hist",
        },
    }
    results["default_hyperparameters"] = default_params
    results["note_xgb_scale_pos_weight_not_used_in_defaults"] = True

    models = {
        "Logistic Regression": LogisticRegression(max_iter=1000, random_state=42),
        "Linear SVM": CalibratedClassifierCV(
            LinearSVC(C=1.0, max_iter=4000, random_state=42, dual="auto"),
            cv=3,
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

    fitted = {}
    eval_rows = {}
    roc_data = {}
    cms = {}

    for name, model in models.items():
        print(f"Training {name} ...", flush=True)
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

    results["baseline_metrics"] = eval_rows
    results["confusion_matrices"] = cms
    ranked = sorted(eval_rows.items(), key=lambda kv: kv[1]["roc_auc"], reverse=True)
    results["ranking_by_auc"] = [n for n, _ in ranked]
    best_name = ranked[0][0]
    results["best_untuned"] = best_name

    # Confusion matrices figure
    fig, axes = plt.subplots(2, 3, figsize=(10.8, 6.6))
    for ax, name in zip(axes.ravel(), models.keys()):
        cm = np.array(cms[name])
        sns.heatmap(cm, annot=True, fmt="d", cmap="Blues", ax=ax, cbar=False)
        ax.set_title(f"{name}\nAUC={eval_rows[name]['roc_auc']:.3f}")
        ax.set_xlabel("Predicted")
        ax.set_ylabel("Actual")
        ax.set_xticklabels(["0", "1"])
        ax.set_yticklabels(["0", "1"])
    fig.suptitle("Test-set confusion matrices (decision threshold = 0.5)", y=1.02)
    savefig("fig08_confusion_matrices.png")

    fig, ax = plt.subplots(figsize=(7.4, 5.6))
    for name, dat in roc_data.items():
        ax.plot(dat["fpr"], dat["tpr"], label=f"{name} (AUC={dat['auc']:.3f})", lw=1.8)
    ax.plot([0, 1], [0, 1], "--", color="grey", lw=1)
    ax.set_xlabel("False positive rate")
    ax.set_ylabel("True positive rate")
    ax.set_title("ROC curves on the held-out test set")
    ax.legend(loc="lower right", fontsize=8)
    savefig("fig09_roc_curves.png")

    # ===================== TUNING best two tree models =====================
    print("Hyperparameter tuning (RandomizedSearchCV) ...", flush=True)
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
        },
        n_iter=12,
        scoring="roc_auc",
        cv=StratifiedShuffleSplit(n_splits=3, test_size=0.2, random_state=42),
        random_state=42,
        n_jobs=-1,
        verbose=1,
    )
    xgb_search.fit(X_train, y_train)
    tuned_pipe = xgb_search.best_estimator_
    tuned_proba = tuned_pipe.predict_proba(X_test)[:, 1]
    tuned_pred = (tuned_proba >= 0.5).astype(int)
    results["tuning"] = {
        "model": "XGBoost",
        "search": "RandomizedSearchCV",
        "n_iter": 12,
        "cv": "3 x StratifiedShuffleSplit (20%)",
        "scoring": "roc_auc",
        "best_params": {k: (int(v) if isinstance(v, (np.integer,)) else float(v) if isinstance(v, (np.floating,)) else v) for k, v in xgb_search.best_params_.items()},
        "best_cv_auc": float(xgb_search.best_score_),
        "test_metrics_before": eval_rows["XGBoost"],
        "test_metrics_after": metrics_dict(y_test, tuned_pred, tuned_proba),
    }
    print("Tuned XGBoost:", results["tuning"]["test_metrics_after"], flush=True)

    fig, ax = plt.subplots(figsize=(7.2, 4.0))
    labels_m = ["accuracy", "precision", "recall", "f1", "roc_auc"]
    before = [eval_rows["XGBoost"][m] for m in labels_m]
    after = [results["tuning"]["test_metrics_after"][m] for m in labels_m]
    x = np.arange(len(labels_m))
    ax.bar(x - 0.18, before, 0.36, label="Default XGBoost", color="#4C78A8")
    ax.bar(x + 0.18, after, 0.36, label="Tuned XGBoost", color="#E45756")
    ax.set_xticks(x)
    ax.set_xticklabels(["Accuracy", "Precision", "Recall", "F1", "ROC-AUC"])
    ax.set_ylim(0, 1.05)
    ax.set_ylabel("Score")
    ax.set_title("XGBoost test performance before and after tuning")
    ax.legend()
    savefig("fig10_tuning_comparison.png")

    # Honest model without leakage features
    leak_cols = ["risk_leak"]
    X_train_nl = X_train.drop(columns=leak_cols)
    X_test_nl = X_test.drop(columns=leak_cols)
    num_nl = [c for c in num_features if c not in leak_cols]
    prep_nl = ColumnTransformer(
        transformers=[
            ("num", numeric_pipe, num_nl),
            ("cat", categorical_pipe, cat_features),
        ]
    )
    honest = Pipeline(
        [
            ("prep", prep_nl),
            (
                "model",
                XGBClassifier(
                    n_estimators=results["tuning"]["best_params"].get("model__n_estimators", 250),
                    max_depth=int(results["tuning"]["best_params"].get("model__max_depth", 4)),
                    learning_rate=float(results["tuning"]["best_params"].get("model__learning_rate", 0.05)),
                    min_child_weight=int(results["tuning"]["best_params"].get("model__min_child_weight", 3)),
                    subsample=float(results["tuning"]["best_params"].get("model__subsample", 0.85)),
                    colsample_bytree=float(results["tuning"]["best_params"].get("model__colsample_bytree", 0.85)),
                    reg_lambda=float(results["tuning"]["best_params"].get("model__reg_lambda", 1.0)),
                    objective="binary:logistic",
                    eval_metric="logloss",
                    tree_method="hist",
                    random_state=42,
                    n_jobs=-1,
                ),
            ),
        ]
    )
    print("Training honest XGBoost without risk_leak ...", flush=True)
    honest.fit(X_train_nl, y_train)
    h_proba = honest.predict_proba(X_test_nl)[:, 1]
    h_pred = (h_proba >= 0.5).astype(int)
    results["honest_no_risk_leak"] = metrics_dict(y_test, h_pred, h_proba)

    # ===================== SHAP =====================
    print("Computing SHAP values ...", flush=True)
    X_test_trans = tuned_pipe.named_steps["prep"].transform(X_test)
    feat_names = tuned_pipe.named_steps["prep"].get_feature_names_out()
    explainer = shap.TreeExplainer(tuned_pipe.named_steps["model"])
    # background / sample for speed
    rng = np.random.RandomState(42)
    idx = rng.choice(X_test_trans.shape[0], size=min(800, X_test_trans.shape[0]), replace=False)
    shap_values = explainer.shap_values(X_test_trans[idx])
    if isinstance(shap_values, list):
        shap_values = shap_values[1]
    mean_abs = np.abs(shap_values).mean(axis=0)
    order = np.argsort(mean_abs)[::-1]
    top_k = 18
    results["shap_top_features"] = [
        {"feature": str(feat_names[i]).replace("num__", "").replace("cat__", ""), "mean_abs_shap": float(mean_abs[i])}
        for i in order[:top_k]
    ]

    plt.figure(figsize=(8.2, 6.2))
    shap.summary_plot(
        shap_values,
        X_test_trans[idx],
        feature_names=[n.replace("num__", "").replace("cat__", "") for n in feat_names],
        show=False,
        max_display=18,
    )
    plt.title("SHAP summary (tuned XGBoost, 800 test cases)")
    savefig("fig11_shap_summary.png")

    fig, ax = plt.subplots(figsize=(7.8, 5.4))
    top_idx = order[:12]
    ax.barh(
        [str(feat_names[i]).replace("num__", "").replace("cat__", "") for i in top_idx][::-1],
        mean_abs[top_idx][::-1],
        color="#4C78A8",
    )
    ax.set_xlabel("Mean |SHAP value|")
    ax.set_title("Global feature importance (tuned XGBoost)")
    savefig("fig12_shap_bar.png")

    # Demographic default rates for bias discussion
    results["sex_default"] = {
        "male": float(df.loc[df["SEX"] == 1, TARGET].mean()),
        "female": float(df.loc[df["SEX"] == 2, TARGET].mean()),
    }
    results["risk_leak_range"] = [float(df["risk_leak"].min()), float(df["risk_leak"].max())]
    results["figures"] = sorted([p.name for p in FIG.glob("*.png")])

    with open(OUT / "results.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

    pd.DataFrame(eval_rows).T.round(4).to_csv(OUT / "baseline_metrics.csv")
    print("Wrote", OUT / "results.json", flush=True)
    print("BEST:", best_name, eval_rows[best_name], flush=True)
    print("TUNED:", results["tuning"]["test_metrics_after"], flush=True)
    print("NO LEAK:", results["honest_no_risk_leak"], flush=True)


if __name__ == "__main__":
    main()
