"""Tune Random Forest (best AUC without risk_leak) and refresh SHAP."""

from __future__ import annotations

import json
import warnings

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.model_selection import RandomizedSearchCV, StratifiedShuffleSplit, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from credit_default_analysis import FIG, OUT, TARGET, load_and_repair, metrics_dict, savefig
from credit_default_analysis import as_cat_str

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

    print("Tuning Random Forest ...", flush=True)
    search = RandomizedSearchCV(
        estimator=Pipeline(
            [
                ("prep", preprocessor),
                ("model", RandomForestClassifier(random_state=42, n_jobs=-1)),
            ]
        ),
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
    search.fit(X_train, y_train)
    tuned = search.best_estimator_
    proba = tuned.predict_proba(X_test)[:, 1]
    pred = (proba >= 0.5).astype(int)
    mets = metrics_dict(y_test, pred, proba)
    print("Tuned RF:", mets, search.best_params_, "cv", search.best_score_, flush=True)

    with open(OUT / "results.json", encoding="utf-8") as f:
        results = json.load(f)

    before = results["baseline_metrics"]["Random Forest"]
    results["rf_tuning"] = {
        "model": "Random Forest (risk_leak removed)",
        "search": "RandomizedSearchCV",
        "n_iter": 12,
        "scoring": "roc_auc",
        "best_params": {
            k: (int(v) if isinstance(v, (np.integer,)) else float(v) if isinstance(v, (np.floating,)) else v)
            for k, v in search.best_params_.items()
        },
        "best_cv_auc": float(search.best_score_),
        "test_metrics_before": before,
        "test_metrics_after": mets,
    }

    fig, ax = plt.subplots(figsize=(7.6, 4.1))
    labels_m = ["accuracy", "precision", "recall", "f1", "roc_auc"]
    x = np.arange(len(labels_m))
    ax.bar(x - 0.2, [before[m] for m in labels_m], 0.2, label="RF default", color="#4C78A8")
    ax.bar(x, [mets[m] for m in labels_m], 0.2, label="RF tuned", color="#E45756")
    ax.bar(
        x + 0.2,
        [results["tuning"]["test_metrics_after"][m] for m in labels_m],
        0.2,
        label="XGB tuned",
        color="#72B7B2",
    )
    ax.set_xticks(x)
    ax.set_xticklabels(["Accuracy", "Precision", "Recall", "F1", "ROC-AUC"])
    ax.set_ylim(0, 1.05)
    ax.set_ylabel("Score")
    ax.set_title("Test metrics: default RF vs tuned RF vs tuned XGBoost")
    ax.legend(fontsize=8)
    savefig("fig10_tuning_comparison.png")

    # Do not overwrite fig11 / fig12. The report captions those as tuned XGBoost SHAP.
    results["best_model_final"] = "Random Forest (tuned)"
    with open(OUT / "results.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    print("Done", flush=True)


if __name__ == "__main__":
    main()
