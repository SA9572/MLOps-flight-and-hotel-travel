from __future__ import annotations

from pathlib import Path
from typing import Any
import pickle

import pandas as pd

try:
    import mlflow
except Exception:  # pragma: no cover - optional during local setup
    mlflow = None

from src.data.ingestion import load_raw_datasets
from src.data.preprocessing import preprocess_raw_datasets
from src.features.feature_engineering import build_feature_store
from src.models.evaluate import precision_recall_at_k, rmse_from_interactions
from src.models.hybrid import HybridRecommender
from src.utils.config import BASE_DIR, load_config, load_environment
from src.utils.io import save_artifact, save_dataframe
from src.utils.logger import setup_logger

LOGGER = setup_logger(__name__)


def _leave_last_interaction_out(feature_store: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    sorted_df = feature_store.sort_values(["userCode", "date_flight"])
    test_idx = sorted_df.groupby("userCode").tail(1).index
    test = sorted_df.loc[test_idx].copy()
    train = sorted_df.drop(index=test_idx).copy()
    if train.empty:
        train = sorted_df.copy()
        test = sorted_df.sample(min(len(sorted_df), 100), random_state=42)
    return train, test


def _evaluate_model(model: HybridRecommender, train_df: pd.DataFrame, test_df: pd.DataFrame, top_n: int) -> dict[str, float]:
    ground_truth = (
        test_df.groupby("userCode")["travelCode"]
        .apply(lambda x: set(x.astype(str).tolist()))
        .to_dict()
    )

    predictions: dict[int, list[str]] = {}
    pred_scores: dict[tuple[int, str], float] = {}
    user_ids = list(ground_truth.keys())
    if len(user_ids) > 500:
        user_ids = user_ids[:500]
        ground_truth = {uid: ground_truth[uid] for uid in user_ids}

    for user_id in user_ids:
        recs = model.recommend(user_id=int(user_id), top_n=top_n)
        predictions[int(user_id)] = recs["item_id"].astype(str).tolist()
        for _, row in recs.iterrows():
            pred_scores[(int(user_id), str(row["item_id"]))] = float(row["hybrid_score"])

    precision, recall = precision_recall_at_k(predictions=predictions, ground_truth=ground_truth, k=top_n)

    actual_series = []
    predicted_series = []
    for _, row in test_df.iterrows():
        key = (int(row["userCode"]), str(row["travelCode"]))
        actual_series.append(float(row["interaction_score"]))
        predicted_series.append(pred_scores.get(key, 0.0))

    rmse = rmse_from_interactions(pd.Series(actual_series), pd.Series(predicted_series))
    return {"precision_at_k": precision, "recall_at_k": recall, "rmse": rmse}


def run_training_pipeline(config_path: str | None = None) -> dict[str, Any]:
    load_environment()
    config = load_config(config_path or BASE_DIR / "configs" / "config.yaml")

    users, flights, hotels = load_raw_datasets(config)
    users_c, flights_c, hotels_c, merged = preprocess_raw_datasets(users, flights, hotels)
    feature_store = build_feature_store(merged)

    train_df, test_df = _leave_last_interaction_out(feature_store)

    model = HybridRecommender(top_n=int(config["project"]["top_n"]))
    model.fit(train_df, collab_components=int(config["training"]["collaborative_components"]))

    metrics = _evaluate_model(model, train_df=train_df, test_df=test_df, top_n=int(config["project"]["top_n"]))

    processed_path = BASE_DIR / config["paths"]["processed_dataset"]
    feature_path = BASE_DIR / config["paths"]["feature_dataset"]
    model_dir = BASE_DIR / config["paths"]["models_dir"]

    save_dataframe(merged, processed_path)
    save_dataframe(feature_store, feature_path)
    save_artifact(model, model_dir / "hybrid_recommender.joblib")
    with (model_dir / "trained_model.pkl").open("wb") as file:
        pickle.dump(model, file)
    save_artifact(train_df, model_dir / "train_feature_store.joblib")

    if mlflow is not None:
        mlflow.set_tracking_uri(f"file:{BASE_DIR / 'mlruns'}")
        mlflow.set_experiment(config["training"]["mlflow_experiment"])
        with mlflow.start_run(run_name="hybrid_recommender_train"):
            mlflow.log_params(
                {
                    "top_n": config["project"]["top_n"],
                    "collaborative_components": config["training"]["collaborative_components"],
                }
            )
            mlflow.log_metrics(metrics)
            mlflow.log_artifact(str(processed_path))
            mlflow.log_artifact(str(feature_path))
            mlflow.log_artifact(str(model_dir / "hybrid_recommender.joblib"))

    LOGGER.info("Training complete with metrics: %s", metrics)
    return {"metrics": metrics, "processed_path": str(processed_path), "feature_path": str(feature_path)}


if __name__ == "__main__":
    result = run_training_pipeline()
    print(result)
