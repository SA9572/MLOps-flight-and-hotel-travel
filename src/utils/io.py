from __future__ import annotations

from pathlib import Path

import joblib
import pandas as pd


def ensure_parent(path: str | Path) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)


def save_dataframe(df: pd.DataFrame, path: str | Path) -> None:
    ensure_parent(path)
    df.to_csv(path, index=False)


def save_artifact(obj: object, path: str | Path) -> None:
    ensure_parent(path)
    joblib.dump(obj, path)


def load_artifact(path: str | Path) -> object:
    return joblib.load(path)
