from __future__ import annotations

from pathlib import Path

from src.pipelines.train_pipeline import run_training_pipeline
from src.utils.config import BASE_DIR


def test_training_pipeline_runs_and_saves_artifacts() -> None:
    result = run_training_pipeline()
    assert "metrics" in result
    assert set(result["metrics"].keys()) == {"precision_at_k", "recall_at_k", "rmse"}

    model_path = BASE_DIR / "models" / "hybrid_recommender.joblib"
    feature_path = BASE_DIR / "data" / "processed" / "feature_store.csv"
    assert Path(model_path).exists()
    assert Path(feature_path).exists()
