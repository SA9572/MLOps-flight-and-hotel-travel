from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from src.api.external_clients import AviationStackClient, MakCorpsClient, OpenWeatherClient
from src.models.hybrid import HybridRecommender
from src.pipelines.train_pipeline import run_training_pipeline
from src.utils.config import BASE_DIR, load_config, load_environment
from src.utils.io import load_artifact
from src.utils.logger import setup_logger

LOGGER = setup_logger(__name__)


class RecommendationService:
    def __init__(self) -> None:
        load_environment()
        self.config = load_config()
        self.model: HybridRecommender | None = None
        self.feature_store: pd.DataFrame | None = None

        api_config = self.config["api"]
        timeout = int(api_config["timeout_seconds"])
        self.flight_client = AviationStackClient(api_config["aviationstack_base_url"], timeout=timeout)
        self.hotel_client = MakCorpsClient(api_config["makcorps_base_url"], timeout=timeout)
        self.weather_client = OpenWeatherClient(api_config["openweather_base_url"], timeout=timeout)

    def initialize(self) -> None:
        model_path = BASE_DIR / self.config["paths"]["models_dir"] / "hybrid_recommender.joblib"
        fs_path = BASE_DIR / self.config["paths"]["feature_dataset"]

        if not model_path.exists() or not fs_path.exists():
            LOGGER.info("Artifacts not found. Triggering training pipeline.")
            run_training_pipeline()

        self.model = load_artifact(model_path)
        self.feature_store = pd.read_csv(fs_path)

    def _filter_recommendations(self, recs: pd.DataFrame, budget: float, location: str, days: int) -> pd.DataFrame:
        filtered = recs.copy()
        location_l = location.lower().strip()
        filtered = filtered[
            filtered["destination"].fillna("").str.lower().str.contains(location_l)
            | filtered["hotel_place"].fillna("").str.lower().str.contains(location_l)
        ]
        filtered = filtered[
            (filtered["flight_price"].fillna(0.0) + filtered["hotel_total"].fillna(0.0)) <= budget
        ]
        filtered = filtered[filtered["hotel_days"].fillna(days).round().astype(int).between(max(days - 2, 1), days + 2)]
        return filtered

    def recommend(self, user_id: int, budget: float, location: str, days: int) -> dict[str, Any]:
        if self.model is None:
            self.initialize()
        assert self.model is not None

        weather_info = self.weather_client.get_weather(location)
        recs = self.model.recommend(user_id=user_id, top_n=int(self.config["project"]["top_n"]) * 4)
        recs = self._filter_recommendations(recs, budget=budget, location=location, days=days)

        if recs.empty:
            recs = self.model.recommend(user_id=user_id, top_n=int(self.config["project"]["top_n"]))

        top_n = int(self.config["project"]["top_n"])
        top = recs.head(top_n)

        recommended_flights = [
            {
                "travel_code": int(row["item_id"]),
                "origin": row["origin"],
                "destination": row["destination"],
                "flight_type": row["flight_type"],
                "agency": row["agency"],
                "estimated_price": round(float(row["flight_price"]), 2),
                "score": round(float(row["hybrid_score"]), 4),
            }
            for _, row in top.iterrows()
        ]

        recommended_hotels = [
            {
                "travel_code": int(row["item_id"]),
                "hotel_name": row["hotel_name"],
                "location": row["hotel_place"],
                "estimated_total": round(float(row["hotel_total"]), 2),
                "days": int(round(float(row["hotel_days"]))),
                "rating_impact": round(float(row["hotel_rating_impact"]), 3),
                "score": round(float(row["hybrid_score"]), 4),
            }
            for _, row in top.iterrows()
        ]

        # Enrich core recommendations with real-time external API snapshots.
        live_flights = self.flight_client.get_flights(location)
        live_hotels = self.hotel_client.get_hotel_prices(location)

        if live_flights:
            recommended_flights.extend(live_flights[:2])
        if live_hotels:
            recommended_hotels.extend(live_hotels[:2])

        return {
            "recommended_flights": recommended_flights,
            "recommended_hotels": recommended_hotels,
            "weather_info": weather_info,
        }


service = RecommendationService()
