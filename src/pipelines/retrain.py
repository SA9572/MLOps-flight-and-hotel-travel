from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path

from src.pipelines.train_pipeline import run_training_pipeline
from src.utils.config import BASE_DIR, load_config
from src.utils.logger import setup_logger

LOGGER = setup_logger(__name__)


def should_retrain(model_path: str | Path, max_age_hours: int = 24) -> bool:
    path = Path(model_path)
    if not path.exists():
        return True
    modified = datetime.fromtimestamp(path.stat().st_mtime)
    return datetime.now() - modified > timedelta(hours=max_age_hours)


def trigger_retraining_if_needed(config_path: str | None = None) -> dict:
    config = load_config(config_path or BASE_DIR / "configs" / "config.yaml")
    model_path = BASE_DIR / config["paths"]["models_dir"] / "hybrid_recommender.joblib"

    if should_retrain(model_path=model_path):
        LOGGER.info("Model stale or missing. Triggering retraining.")
        return run_training_pipeline(config_path=config_path)

    LOGGER.info("Model is fresh. Retraining skipped.")
    return {"status": "skipped", "reason": "model_is_fresh"}


if __name__ == "__main__":
    print(trigger_retraining_if_needed())
