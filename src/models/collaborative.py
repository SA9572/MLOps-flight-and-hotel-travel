from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.decomposition import TruncatedSVD


@dataclass
class CollaborativeRecommender:
    n_components: int = 20
    random_state: int = 42
    top_n: int = 5

    def __post_init__(self) -> None:
        self.user_item_matrix: pd.DataFrame | None = None
        self.pred_matrix: pd.DataFrame | None = None

    def fit(self, feature_store: pd.DataFrame) -> "CollaborativeRecommender":
        df = feature_store.copy()
        df["item_id"] = df["travelCode"].astype(str)

        matrix = df.pivot_table(
            index="userCode",
            columns="item_id",
            values="interaction_score",
            aggfunc="mean",
            fill_value=0.0,
        )

        self.user_item_matrix = matrix
        if matrix.shape[0] < 2 or matrix.shape[1] < 2:
            self.pred_matrix = matrix
            return self

        components = min(self.n_components, matrix.shape[0] - 1, matrix.shape[1] - 1)
        components = max(1, components)

        svd = TruncatedSVD(n_components=components, random_state=self.random_state)
        user_latent = svd.fit_transform(matrix.values)
        item_latent = svd.components_.T
        predictions = np.dot(user_latent, item_latent.T)

        self.pred_matrix = pd.DataFrame(predictions, index=matrix.index, columns=matrix.columns)
        return self

    def recommend(self, user_id: int, top_n: int | None = None) -> pd.DataFrame:
        if self.pred_matrix is None:
            raise ValueError("Collaborative model has not been fitted.")

        n = top_n or self.top_n
        if user_id not in self.pred_matrix.index:
            scores = self.pred_matrix.mean(axis=0)
        else:
            scores = self.pred_matrix.loc[user_id]

        seen = set()
        if self.user_item_matrix is not None and user_id in self.user_item_matrix.index:
            seen = set(self.user_item_matrix.loc[user_id][self.user_item_matrix.loc[user_id] > 0].index)

        result = pd.DataFrame({"item_id": scores.index.astype(str), "collaborative_score": scores.values})
        result = result[~result["item_id"].isin(seen)]
        return result.sort_values("collaborative_score", ascending=False).head(n).reset_index(drop=True)
