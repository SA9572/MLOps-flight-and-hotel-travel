from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.utils.config import BASE_DIR


def load_raw_datasets(config: dict) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    paths = config["paths"]
    users = pd.read_csv(BASE_DIR / paths["raw_users"])
    flights = pd.read_csv(BASE_DIR / paths["raw_flights"])
    hotels = pd.read_csv(BASE_DIR / paths["raw_hotels"])
    return users, flights, hotels


def validate_required_columns(df: pd.DataFrame, expected: list[str], name: str) -> None:
    missing = sorted(set(expected) - set(df.columns))
    if missing:
        raise ValueError(f"Missing columns in {name}: {missing}")


def dataset_exists(path: str | Path) -> bool:
    return Path(path).exists()
