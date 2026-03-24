from __future__ import annotations

import math
from collections.abc import Callable

import numpy as np
import pandas as pd


def extract_city(place: str) -> str:
    if not isinstance(place, str):
        return "unknown"
    return place.split("(")[0].strip().lower()


def build_feature_store(
    merged: pd.DataFrame,
    weather_getter: Callable[[str], dict] | None = None,
) -> pd.DataFrame:
    """Generate user, trip, and contextual features for recommendation models."""
    df = merged.copy()

    if "hotel_name" not in df.columns and "name_hotel" in df.columns:
        df["hotel_name"] = df["name_hotel"]
    if "hotel_place" not in df.columns and "place" in df.columns:
        df["hotel_place"] = df["place"]
    if "hotel_days" not in df.columns and "days" in df.columns:
        df["hotel_days"] = df["days"]

    df["flight_price"] = pd.to_numeric(df["price_flight"], errors="coerce").fillna(0.0)
    df["hotel_total"] = pd.to_numeric(df["total"], errors="coerce").fillna(0.0)
    df["hotel_days"] = pd.to_numeric(df["hotel_days"], errors="coerce").fillna(1.0).replace({0: 1.0})
    df["hotel_price_per_day"] = df["hotel_total"] / df["hotel_days"]
    df["trip_total_cost"] = df["flight_price"] + df["hotel_total"]

    user_trip_count = df.groupby("userCode")["travelCode"].nunique().rename("travel_frequency")
    user_avg_spend = df.groupby("userCode")["trip_total_cost"].mean().rename("avg_spend")
    user_avg_flight = df.groupby("userCode")["flight_price"].mean().rename("avg_flight_price")
    user_avg_hotel = df.groupby("userCode")["hotel_price_per_day"].mean().rename("avg_hotel_daily")

    df = df.join(user_trip_count, on="userCode")
    df = df.join(user_avg_spend, on="userCode")
    df = df.join(user_avg_flight, on="userCode")
    df = df.join(user_avg_hotel, on="userCode")

    df["price_sensitivity"] = np.where(
        df["avg_spend"] > 0,
        (df["trip_total_cost"] / df["avg_spend"]).clip(lower=0.2, upper=3.0),
        1.0,
    )

    # Derive a proxy hotel rating from historical demand and price efficiency.
    hotel_stats = df.groupby("hotel_name").agg(
        bookings=("travelCode", "count"),
        avg_daily_price=("hotel_price_per_day", "mean"),
    )
    hotel_stats["hotel_rating_impact"] = (
        np.log1p(hotel_stats["bookings"]) / np.log(10)
        + (1 / (1 + hotel_stats["avg_daily_price"])) * 50
    ).clip(1.0, 5.0)
    df = df.join(hotel_stats["hotel_rating_impact"], on="hotel_name")

    # Build user preference vector using observed categorical affinity.
    pref_flight_type = (
        df.groupby(["userCode", "flightType"]).size().reset_index(name="cnt")
        .sort_values(["userCode", "cnt"], ascending=[True, False])
        .drop_duplicates(subset=["userCode"])
        .set_index("userCode")["flightType"]
        .rename("preferred_flight_type")
    )
    pref_destination = (
        df.groupby(["userCode", "to"]).size().reset_index(name="cnt")
        .sort_values(["userCode", "cnt"], ascending=[True, False])
        .drop_duplicates(subset=["userCode"])
        .set_index("userCode")["to"]
        .rename("preferred_destination")
    )
    df = df.join(pref_flight_type, on="userCode")
    df = df.join(pref_destination, on="userCode")

    # Weather influence score: positive with mild conditions, negative for extremes.
    if weather_getter is not None:
        weather_cache: dict[str, float] = {}
        city_series = df["to"].fillna(df["hotel_place"]).map(extract_city)
        for city in city_series.dropna().unique():
            try:
                payload = weather_getter(city)
                temp = float(payload.get("temperature", 24.0))
                rain = float(payload.get("rain", 0.0))
                weather_cache[city] = (1 - abs(temp - 24.0) / 30.0) - min(rain / 30.0, 0.5)
            except Exception:
                weather_cache[city] = 0.4
        df["weather_influence"] = city_series.map(weather_cache).fillna(0.4)
    else:
        df["weather_influence"] = 0.4

    # Interaction score in [1, 5], used by recommenders as implicit feedback.
    raw_score = (
        (1 / (1 + df["price_sensitivity"])) * 2.0
        + (df["hotel_rating_impact"] / 5.0) * 1.5
        + df["weather_influence"] * 1.5
    )
    df["interaction_score"] = np.clip(raw_score, 1.0, 5.0)

    df = df.replace([math.inf, -math.inf], np.nan).fillna(
        {
            "travel_frequency": 1,
            "avg_spend": df["trip_total_cost"].median(),
            "avg_flight_price": df["flight_price"].median(),
            "avg_hotel_daily": df["hotel_price_per_day"].median(),
            "hotel_rating_impact": 3.5,
            "preferred_flight_type": "economic",
            "preferred_destination": "unknown",
        }
    )
    return df
