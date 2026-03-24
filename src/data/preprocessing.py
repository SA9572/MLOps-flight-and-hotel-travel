from __future__ import annotations

import pandas as pd

from src.data.ingestion import validate_required_columns


def _clean_users(users: pd.DataFrame) -> pd.DataFrame:
    users = users.copy()
    users = users.drop_duplicates(subset=["code"]).reset_index(drop=True)
    users["age"] = pd.to_numeric(users["age"], errors="coerce")
    users["age"] = users["age"].fillna(users["age"].median())
    users["gender"] = users["gender"].fillna("unknown").replace({"none": "unknown"})
    users["name"] = users["name"].fillna("Unknown")
    return users


def _clean_flights(flights: pd.DataFrame) -> pd.DataFrame:
    flights = flights.copy()
    flights = flights.drop_duplicates().reset_index(drop=True)
    numeric_cols = ["price", "time", "distance", "travelCode", "userCode"]
    for col in numeric_cols:
        flights[col] = pd.to_numeric(flights[col], errors="coerce")
    flights["date"] = pd.to_datetime(flights["date"], errors="coerce")
    flights["flightType"] = flights["flightType"].fillna("economic")
    flights["agency"] = flights["agency"].fillna("unknown")
    flights["from"] = flights["from"].fillna("unknown")
    flights["to"] = flights["to"].fillna("unknown")
    flights["price"] = flights["price"].fillna(flights["price"].median())
    flights["distance"] = flights["distance"].fillna(flights["distance"].median())
    flights["time"] = flights["time"].fillna(flights["time"].median())
    flights = flights.dropna(subset=["travelCode", "userCode", "date"])
    flights[["travelCode", "userCode"]] = flights[["travelCode", "userCode"]].astype(int)
    return flights


def _clean_hotels(hotels: pd.DataFrame) -> pd.DataFrame:
    hotels = hotels.copy()
    hotels = hotels.drop_duplicates().reset_index(drop=True)
    numeric_cols = ["price", "total", "days", "travelCode", "userCode"]
    for col in numeric_cols:
        hotels[col] = pd.to_numeric(hotels[col], errors="coerce")
    hotels["date"] = pd.to_datetime(hotels["date"], errors="coerce")
    hotels["name"] = hotels["name"].fillna("unknown")
    hotels["place"] = hotels["place"].fillna("unknown")
    hotels["days"] = hotels["days"].fillna(hotels["days"].median())
    hotels["price"] = hotels["price"].fillna(hotels["price"].median())
    hotels["total"] = hotels["total"].fillna(hotels["total"].median())
    hotels = hotels.dropna(subset=["travelCode", "userCode", "date"])
    hotels[["travelCode", "userCode", "days"]] = hotels[["travelCode", "userCode", "days"]].astype(int)
    return hotels


def preprocess_raw_datasets(
    users: pd.DataFrame,
    flights: pd.DataFrame,
    hotels: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    validate_required_columns(users, ["code", "company", "name", "gender", "age"], "users")
    validate_required_columns(
        flights,
        ["travelCode", "userCode", "from", "to", "flightType", "price", "time", "distance", "agency", "date"],
        "flights",
    )
    validate_required_columns(
        hotels,
        ["travelCode", "userCode", "name", "place", "days", "price", "total", "date"],
        "hotels",
    )

    users_c = _clean_users(users)
    flights_c = _clean_flights(flights)
    hotels_c = _clean_hotels(hotels)

    merged = flights_c.merge(
        hotels_c,
        on=["travelCode", "userCode"],
        how="left",
        suffixes=("_flight", "_hotel"),
    ).merge(users_c, left_on="userCode", right_on="code", how="left")

    # Canonical names prevent downstream breakage from merge suffix behavior.
    rename_map = {
        "name_x": "hotel_name",
        "name_hotel": "hotel_name",
        "place": "hotel_place",
        "days": "hotel_days",
        "price_hotel": "hotel_price",
        "name_y": "user_name",
    }
    merged = merged.rename(columns={k: v for k, v in rename_map.items() if k in merged.columns})

    merged["date_flight"] = pd.to_datetime(merged["date_flight"], errors="coerce")
    merged["date_hotel"] = pd.to_datetime(merged["date_hotel"], errors="coerce")
    merged = merged.dropna(subset=["userCode", "travelCode", "date_flight"])
    merged["trip_month"] = merged["date_flight"].dt.month
    merged["trip_year"] = merged["date_flight"].dt.year

    return users_c, flights_c, hotels_c, merged
