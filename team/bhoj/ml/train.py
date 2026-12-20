"""Train, evaluate and save Bhoj dish-demand regression models.

The split is grouped by wedding event so dishes from one wedding cannot leak
between train and test. Metrics describe synthetic-simulator performance only.
"""
from pathlib import Path
import json
import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import RandomForestRegressor, HistGradientBoostingRegressor
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import GroupKFold, GroupShuffleSplit, cross_val_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "wedding_demand.csv"
MODEL_DIR = ROOT / "models"
REPORT_DIR = ROOT / "reports"
TARGET = "predicted_servings"
GROUP = "event_id"
NUMERIC = ["guest_count", "expected_attendance_rate", "dish_popularity", "is_vegetarian",
           "event_start_hour", "temperature_c", "fog_level", "baraat_delay_min"]
CATEGORICAL = ["dish_name", "dish_category", "meal_type"]
FEATURES = NUMERIC + CATEGORICAL


def make_preprocessor():
    numeric_pipe = Pipeline([("imputer", SimpleImputer(strategy="median")), ("scale", StandardScaler())])
    categorical_pipe = Pipeline([("imputer", SimpleImputer(strategy="most_frequent")),
                                 ("onehot", OneHotEncoder(handle_unknown="ignore"))])
    return ColumnTransformer([("num", numeric_pipe, NUMERIC), ("cat", categorical_pipe, CATEGORICAL)])


def metric_row(name, actual, predicted):
    predicted = np.maximum(0, predicted)
    return {"model": name,
            "mae": float(mean_absolute_error(actual, predicted)),
            "rmse": float(np.sqrt(mean_squared_error(actual, predicted))),
            "r2": float(r2_score(actual, predicted))}


def main():
    if not DATA.exists():
        raise FileNotFoundError(f"Dataset not found: {DATA}. Run python ml/generate_dataset.py first.")
    df = pd.read_csv(DATA)
    required = set(FEATURES + [TARGET, GROUP])
    missing = sorted(required - set(df.columns))
    if missing:
        raise ValueError(f"Dataset is missing required columns: {missing}")
    if df.empty:
        raise ValueError("Dataset is empty.")

    X, y, groups = df[FEATURES], df[TARGET].astype(float), df[GROUP]
    split = GroupShuffleSplit(n_splits=1, test_size=0.20, random_state=42)
    train_idx, test_idx = next(split.split(X, y, groups))
    X_train, X_test = X.iloc[train_idx], X.iloc[test_idx]
    y_train, y_test = y.iloc[train_idx], y.iloc[test_idx]
    train_groups = groups.iloc[train_idx]

    candidates = {
        "DummyMean": DummyRegressor(strategy="mean"),
        "RandomForest": RandomForestRegressor(n_estimators=300, min_samples_leaf=2,
                                               max_features=0.9, random_state=42, n_jobs=-1),
        "HistGradientBoosting": HistGradientBoostingRegressor(max_iter=250, learning_rate=0.08,
                                                               l2_regularization=1.0, random_state=42),
    }
    try:
        from xgboost import XGBRegressor
        candidates["XGBoost"] = XGBRegressor(n_estimators=300, max_depth=5, learning_rate=0.05,
                                             subsample=0.9, colsample_bytree=0.9,
                                             objective="reg:squarederror", random_state=42,
                                             n_jobs=-1)
    except ImportError:
        print("xgboost not installed; skipping XGBoost.")

    results, fitted, predictions = [], {}, {}
    for name, estimator in candidates.items():
        pipe = Pipeline([("preprocess", make_preprocessor()), ("model", estimator)])
        pipe.fit(X_train, y_train)
        pred = np.maximum(0, pipe.predict(X_test))
        results.append(metric_row(name, y_test, pred))
        fitted[name] = pipe
        predictions[name] = pred

    score_df = pd.DataFrame(results).sort_values("mae").reset_index(drop=True)
    best_name = str(score_df.iloc[0]["model"])
    best_model = fitted[best_name]
    best_pred = predictions[best_name]

    # Five-fold grouped CV on the training partition, reported as a stability check.
    cv_rows = []
    n_splits = min(5, int(train_groups.nunique()))
    if n_splits >= 2:
        cv = GroupKFold(n_splits=n_splits)
        for name, estimator in candidates.items():
            pipe = Pipeline([("preprocess", make_preprocessor()), ("model", estimator)])
            scores = -cross_val_score(pipe, X_train, y_train, groups=train_groups,
                                      cv=cv, scoring="neg_mean_absolute_error", n_jobs=1)
            cv_rows.append({"model": name, "group_cv_mae_mean": float(scores.mean()),
                            "group_cv_mae_std": float(scores.std())})

    MODEL_DIR.mkdir(exist_ok=True)
    REPORT_DIR.mkdir(exist_ok=True)
    joblib.dump(best_model, MODEL_DIR / "bhoj_demand_model.joblib")
    score_df.to_csv(REPORT_DIR / "model_metrics.csv", index=False)
    if cv_rows:
        pd.DataFrame(cv_rows).sort_values("group_cv_mae_mean").to_csv(
            REPORT_DIR / "group_cv_metrics.csv", index=False)

    pred_report = X_test.copy()
    pred_report["event_id"] = groups.iloc[test_idx].values
    pred_report["actual_servings"] = y_test.values
    pred_report["predicted_servings"] = best_pred
    pred_report["absolute_error"] = np.abs(pred_report["actual_servings"] - pred_report["predicted_servings"])
    pred_report.to_csv(REPORT_DIR / "test_predictions.csv", index=False)
    dish_report = (pred_report.groupby("dish_name")
                   .apply(lambda g: pd.Series({"rows": len(g),
                       "mae": mean_absolute_error(g["actual_servings"], g["predicted_servings"]),
                       "rmse": np.sqrt(mean_squared_error(g["actual_servings"], g["predicted_servings"]))}),
                       include_groups=False).reset_index())
    dish_report.to_csv(REPORT_DIR / "metrics_by_dish.csv", index=False)

    # Permutation importance on the untouched holdout partition.
    # This is diagnostic only: correlated synthetic inputs can share importance.
    importance = permutation_importance(best_model, X_test, y_test, n_repeats=3,
                                        random_state=42, scoring="neg_mean_absolute_error", n_jobs=-1)
    importance_df = pd.DataFrame({"feature": FEATURES,
                                  "mae_increase_when_permuted": importance.importances_mean,
                                  "std": importance.importances_std})
    importance_df.sort_values("mae_increase_when_permuted", ascending=False).to_csv(
        REPORT_DIR / "feature_importance.csv", index=False)

    metadata = {"best_model": best_name, "features": FEATURES, "target": TARGET,
                "train_rows": len(train_idx), "test_rows": len(test_idx),
                "train_events": int(groups.iloc[train_idx].nunique()),
                "test_events": int(groups.iloc[test_idx].nunique()),
                "split_method": "GroupShuffleSplit by event_id; no wedding event shared across partitions",
                "data_note": "Synthetic data generated from documented assumptions; not real catering records.",
                "warning": "Metrics measure simulator learning, not validated real-world forecasting accuracy."}
    (MODEL_DIR / "model_metadata.json").write_text(json.dumps(metadata, indent=2))

    print("\nHoldout metrics (unseen wedding events):")
    print(score_df.to_string(index=False, float_format=lambda x: f"{x:.3f}"))
    if cv_rows:
        print("\nGrouped cross-validation MAE (training events only):")
        print(pd.DataFrame(cv_rows).sort_values("group_cv_mae_mean").to_string(index=False,
              float_format=lambda x: f"{x:.3f}"))
    print(f"\nSelected model: {best_name}")
    print(f"Saved model: {MODEL_DIR / 'bhoj_demand_model.joblib'}")
    print(f"Saved per-dish diagnostics: {REPORT_DIR / 'metrics_by_dish.csv'}")


if __name__ == "__main__":
    main()
