from __future__ import annotations

from src.data.ingestion import load_raw_datasets
from src.data.preprocessing import preprocess_raw_datasets
from src.features.feature_engineering import build_feature_store
from src.utils.config import load_config


def test_preprocess_and_feature_store() -> None:
    config = load_config()
    users, flights, hotels = load_raw_datasets(config)
    users_c, flights_c, hotels_c, merged = preprocess_raw_datasets(users, flights, hotels)

    assert not users_c.empty
    assert not flights_c.empty
    assert not hotels_c.empty
    assert not merged.empty

    features = build_feature_store(merged)
    required_cols = {
        "travel_frequency",
        "price_sensitivity",
        "hotel_rating_impact",
        "weather_influence",
        "interaction_score",
    }
    assert required_cols.issubset(set(features.columns))
