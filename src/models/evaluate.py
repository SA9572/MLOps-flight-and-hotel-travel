from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.metrics import mean_squared_error


def precision_recall_at_k(
    predictions: dict[int, list[str]],
    ground_truth: dict[int, set[str]],
    k: int,
) -> tuple[float, float]:
    precisions: list[float] = []
    recalls: list[float] = []

    for user_id, truth_items in ground_truth.items():
        pred_items = predictions.get(user_id, [])[:k]
        if not truth_items:
            continue
        hits = len(set(pred_items) & truth_items)
        precisions.append(hits / max(k, 1))
        recalls.append(hits / len(truth_items))

    if not precisions:
        return 0.0, 0.0
    return float(np.mean(precisions)), float(np.mean(recalls))


def rmse_from_interactions(actual: pd.Series, predicted: pd.Series) -> float:
    if actual.empty or predicted.empty:
        return 0.0
    actual_aligned, predicted_aligned = actual.align(predicted, join="inner")
    if actual_aligned.empty:
        return 0.0
    frame = pd.DataFrame({"actual": actual_aligned, "predicted": predicted_aligned})
    frame = frame.replace([np.inf, -np.inf], np.nan).dropna()
    if frame.empty:
        return 0.0
    return float(np.sqrt(mean_squared_error(frame["actual"], frame["predicted"])))
