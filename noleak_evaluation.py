"""Train and evaluate all classifiers without the risk_leak feature."""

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


def main():
    df = load_and_repair()
    y = df[TARGET]
    feature_df = df.drop(columns=["ID", TARGET, "risk_leak"]).copy()
    feature_df["EDUCATION"] = feature_df["EDUCATION"].replace({0: 4, 5: 4, 6: 4})
    feature_df["MARRIAGE"] = feature_df["MARRIAGE"].replace({0: 3})
    for col in ["SEX", "EDUCATION", "MARRIAGE", "RISK_RATING"]:
        feature_df[col] = as_cat_str(feature_df[col])
    feature_df["CITY"] = feature_df["CITY"].astype(object)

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

    X_train, X_test, y_train, y_test = train_test_split(
        feature_df, y, test_size=0.20, random_state=42, stratify=y
    )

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

    eval_rows = {}
    cms = {}
    roc_data = {}
    fitted = {}
    for name, model in models.items():
        print(f"No-leak training {name} ...", flush=True)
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

    print("Tuning XGBoost without risk_leak ...", flush=True)
    search = RandomizedSearchCV(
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
    search.fit(X_train, y_train)
    tuned = search.best_estimator_
    tuned_proba = tuned.predict_proba(X_test)[:, 1]
    tuned_pred = (tuned_proba >= 0.5).astype(int)
    tuned_metrics = metrics_dict(y_test, tuned_pred, tuned_proba)
    print("Tuned:", tuned_metrics, "params", search.best_params_, flush=True)

    fig, ax = plt.subplots(figsize=(7.2, 4.0))
    labels_m = ["accuracy", "precision", "recall", "f1", "roc_auc"]
    before = [eval_rows["XGBoost"][m] for m in labels_m]
    after = [tuned_metrics[m] for m in labels_m]
    x = np.arange(len(labels_m))
    ax.bar(x - 0.18, before, 0.36, label="Default XGBoost", color="#4C78A8")
    ax.bar(x + 0.18, after, 0.36, label="Tuned XGBoost", color="#E45756")
    ax.set_xticks(x)
    ax.set_xticklabels(["Accuracy", "Precision", "Recall", "F1", "ROC-AUC"])
    ax.set_ylim(0, 1.05)
    ax.set_ylabel("Score")
    ax.set_title("XGBoost without risk_leak: default vs tuned hyperparameters")
    ax.legend()
    savefig("fig10_tuning_comparison.png")

    print("SHAP on tuned no-leak XGBoost ...", flush=True)
    X_test_trans = tuned.named_steps["prep"].transform(X_test)
    feat_names = [
        n.replace("num__", "").replace("cat__", "")
        for n in tuned.named_steps["prep"].get_feature_names_out()
    ]
    explainer = shap.TreeExplainer(tuned.named_steps["model"])
    rng = np.random.RandomState(42)
    idx = rng.choice(X_test_trans.shape[0], size=min(800, X_test_trans.shape[0]), replace=False)
    shap_values = explainer.shap_values(X_test_trans[idx])
    if isinstance(shap_values, list):
        shap_values = shap_values[1]
    mean_abs = np.abs(shap_values).mean(axis=0)
    order = np.argsort(mean_abs)[::-1]

    plt.figure(figsize=(8.2, 6.2))
    shap.summary_plot(
        shap_values,
        X_test_trans[idx],
        feature_names=feat_names,
        show=False,
        max_display=18,
    )
    plt.title("SHAP summary, tuned XGBoost without risk_leak (800 test cases)")
    savefig("fig11_shap_summary.png")

    fig, ax = plt.subplots(figsize=(7.8, 5.4))
    top_idx = order[:12]
    ax.barh(
        [feat_names[i] for i in top_idx][::-1],
        mean_abs[top_idx][::-1],
        color="#4C78A8",
    )
    ax.set_xlabel("Mean |SHAP value|")
    ax.set_title("Global feature importance without risk_leak")
    savefig("fig12_shap_bar.png")

    with open(OUT / "results.json", encoding="utf-8") as f:
        results = json.load(f)

    results["leak_metrics"] = results.get("baseline_metrics")
    results["baseline_metrics"] = eval_rows
    results["confusion_matrices"] = cms
    results["ranking_by_auc"] = [n for n, _ in sorted(eval_rows.items(), key=lambda kv: kv[1]["roc_auc"], reverse=True)]
    results["best_untuned"] = results["ranking_by_auc"][0]
    results["tuning"] = {
        "model": "XGBoost (risk_leak removed)",
        "search": "RandomizedSearchCV",
        "n_iter": 14,
        "cv": "3 x StratifiedShuffleSplit (20%)",
        "scoring": "roc_auc",
        "best_params": {
            k: (int(v) if isinstance(v, (np.integer,)) else float(v) if isinstance(v, (np.floating,)) else v)
            for k, v in search.best_params_.items()
        },
        "best_cv_auc": float(search.best_score_),
        "test_metrics_before": eval_rows["XGBoost"],
        "test_metrics_after": tuned_metrics,
    }
    results["shap_top_features"] = [
        {"feature": feat_names[i], "mean_abs_shap": float(mean_abs[i])} for i in order[:18]
    ]
    results["evaluation_setting"] = "Main results exclude risk_leak; leak_metrics retain the contaminated run."

    with open(OUT / "results.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    pd.DataFrame(eval_rows).T.round(4).to_csv(OUT / "baseline_metrics.csv")
    print("Updated results.json", flush=True)


if __name__ == "__main__":
    main()
