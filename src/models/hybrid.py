from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from src.models.collaborative import CollaborativeRecommender
from src.models.content_based import ContentRecommender


@dataclass
class HybridRecommender:
    content_weight: float = 0.5
    collaborative_weight: float = 0.5
    top_n: int = 5

    def __post_init__(self) -> None:
        self.content_model = ContentRecommender(top_n=self.top_n * 3)
        self.collab_model = CollaborativeRecommender(top_n=self.top_n * 3)
        self.item_meta: pd.DataFrame | None = None

    def fit(self, feature_store: pd.DataFrame, collab_components: int = 20) -> "HybridRecommender":
        self.content_model.fit(feature_store)
        self.collab_model.n_components = collab_components
        self.collab_model.fit(feature_store)

        meta = (
            feature_store.groupby(feature_store["travelCode"].astype(str))
            .agg(
                destination=("to", "first"),
                origin=("from", "first"),
                flight_type=("flightType", "first"),
                agency=("agency", "first"),
                flight_price=("flight_price", "mean"),
                distance=("distance", "mean"),
                hotel_name=("hotel_name", "first"),
                hotel_place=("hotel_place", "first"),
                hotel_days=("hotel_days", "mean"),
                hotel_total=("hotel_total", "mean"),
                hotel_rating_impact=("hotel_rating_impact", "mean"),
                weather_influence=("weather_influence", "mean"),
            )
            .reset_index(names="item_id")
        )
        self.item_meta = meta
        return self

    def recommend(self, user_id: int, top_n: int | None = None) -> pd.DataFrame:
        if self.item_meta is None:
            raise ValueError("Hybrid model has not been fitted.")

        n = top_n or self.top_n
        c_result = self.content_model.recommend(user_id=user_id, top_n=n * 3)
        cf_result = self.collab_model.recommend(user_id=user_id, top_n=n * 3)

        merged = self.item_meta.merge(c_result[["item_id", "content_score"]], on="item_id", how="left")
        merged = merged.merge(cf_result[["item_id", "collaborative_score"]], on="item_id", how="left")
        merged[["content_score", "collaborative_score"]] = merged[["content_score", "collaborative_score"]].fillna(0.0)
        merged["hybrid_score"] = (
            self.content_weight * merged["content_score"]
            + self.collaborative_weight * merged["collaborative_score"]
        )
        return merged.sort_values("hybrid_score", ascending=False).head(n).reset_index(drop=True)
