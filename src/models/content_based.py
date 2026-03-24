from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.preprocessing import StandardScaler


@dataclass
class ContentRecommender:
    top_n: int = 5

    def __post_init__(self) -> None:
        self.vectorizer = TfidfVectorizer(min_df=1)
        self.scaler = StandardScaler()
        self.item_ids: list[str] = []
        self.item_index: dict[str, int] = {}
        self.item_meta: pd.DataFrame | None = None
        self.item_vectors: np.ndarray | None = None
        self.user_history: dict[int, list[str]] = {}

    def fit(self, feature_store: pd.DataFrame) -> "ContentRecommender":
        df = feature_store.copy()
        df["item_id"] = df["travelCode"].astype(str)

        item_agg = (
            df.groupby("item_id")
            .agg(
                destination=("to", "first"),
                flight_type=("flightType", "first"),
                agency=("agency", "first"),
                hotel_name=("hotel_name", "first"),
                hotel_place=("hotel_place", "first"),
                price=("trip_total_cost", "mean"),
                distance=("distance", "mean"),
                days=("hotel_days", "mean"),
                hotel_rating_impact=("hotel_rating_impact", "mean"),
                weather_influence=("weather_influence", "mean"),
            )
            .reset_index()
        )

        item_agg["text_features"] = (
            item_agg["destination"].fillna("")
            + " "
            + item_agg["flight_type"].fillna("")
            + " "
            + item_agg["agency"].fillna("")
            + " "
            + item_agg["hotel_name"].fillna("")
            + " "
            + item_agg["hotel_place"].fillna("")
        )

        text_matrix = self.vectorizer.fit_transform(item_agg["text_features"]).toarray()
        numeric = item_agg[["price", "distance", "days", "hotel_rating_impact", "weather_influence"]].fillna(0.0)
        numeric_matrix = self.scaler.fit_transform(numeric)
        self.item_vectors = np.hstack([text_matrix, numeric_matrix])
        self.item_ids = item_agg["item_id"].tolist()
        self.item_index = {item_id: idx for idx, item_id in enumerate(self.item_ids)}
        self.item_meta = item_agg

        user_items = df.groupby("userCode")["item_id"].apply(list)
        self.user_history = {int(k): v for k, v in user_items.items()}
        return self

    def recommend(self, user_id: int, top_n: int | None = None) -> pd.DataFrame:
        if self.item_vectors is None or self.item_meta is None:
            raise ValueError("Content model has not been fitted.")

        n = top_n or self.top_n
        consumed = set(self.user_history.get(int(user_id), []))
        if consumed:
            consumed_idx = [self.item_index[i] for i in consumed if i in self.item_index]
            user_profile = self.item_vectors[consumed_idx].mean(axis=0, keepdims=True)
        else:
            user_profile = self.item_vectors.mean(axis=0, keepdims=True)

        scores = cosine_similarity(user_profile, self.item_vectors).flatten()
        result = self.item_meta.copy()
        result["content_score"] = scores
        result = result[~result["item_id"].isin(consumed)]
        return result.sort_values("content_score", ascending=False).head(n).reset_index(drop=True)
