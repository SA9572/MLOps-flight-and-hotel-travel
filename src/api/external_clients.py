from __future__ import annotations

import os
from typing import Any

import requests

from src.utils.config import load_environment
from src.utils.exceptions import ExternalServiceError
from src.utils.logger import setup_logger

LOGGER = setup_logger(__name__)


class BaseApiClient:
    def __init__(self, base_url: str, timeout: int = 8) -> None:
        self.base_url = base_url
        self.timeout = timeout

    def _request(self, params: dict[str, Any]) -> dict[str, Any]:
        try:
            response = requests.get(self.base_url, params=params, timeout=self.timeout)
            response.raise_for_status()
            return response.json()
        except Exception as exc:  # pragma: no cover - network dependent
            raise ExternalServiceError(str(exc)) from exc


class AviationStackClient(BaseApiClient):
    def __init__(self, base_url: str, timeout: int = 8) -> None:
        load_environment()
        super().__init__(base_url, timeout)
        self.api_key = os.getenv("AVIATIONSTACK_API_KEY", "")

    def get_flights(self, location: str) -> list[dict[str, Any]]:
        if not self.api_key:
            return []
        params = {"access_key": self.api_key, "limit": 5, "arr_iata": "GRU"}
        try:
            payload = self._request(params)
            flights = payload.get("data", [])
            return [
                {
                    "airline": (item.get("airline") or {}).get("name", "unknown"),
                    "flight_number": (item.get("flight") or {}).get("number", "unknown"),
                    "status": item.get("flight_status", "unknown"),
                    "target_location": location,
                }
                for item in flights[:5]
            ]
        except ExternalServiceError:
            LOGGER.warning("Aviationstack request failed. Returning fallback flight enrichment.")
            return []


class MakCorpsClient(BaseApiClient):
    def __init__(self, base_url: str, timeout: int = 8) -> None:
        load_environment()
        super().__init__(base_url, timeout)
        self.api_key = os.getenv("MAKCORPS_API_KEY", "")

    def get_hotel_prices(self, location: str) -> list[dict[str, Any]]:
        if not self.api_key:
            return []
        params = {
            "api_key": self.api_key,
            "name": location,
        }
        try:
            payload = self._request(params)
            hotels = payload.get("data", []) if isinstance(payload, dict) else []
            return [
                {
                    "hotel_name": item.get("hotel_name", "unknown"),
                    "provider": item.get("vendor", "makcorps"),
                    "price": item.get("price", None),
                }
                for item in hotels[:5]
            ]
        except ExternalServiceError:
            LOGGER.warning("MakCorps request failed. Returning fallback hotel enrichment.")
            return []


class OpenWeatherClient(BaseApiClient):
    def __init__(self, base_url: str, timeout: int = 8) -> None:
        load_environment()
        super().__init__(base_url, timeout)
        self.api_key = os.getenv("OPENWEATHER_API_KEY", "")

    def get_weather(self, location: str) -> dict[str, Any]:
        if not self.api_key:
            return {
                "city": location,
                "description": "unknown",
                "temperature": 24.0,
                "humidity": 70,
                "rain": 0.0,
            }
        params = {"q": location, "appid": self.api_key, "units": "metric"}
        try:
            payload = self._request(params)
            weather = payload.get("weather", [{}])[0]
            main = payload.get("main", {})
            rain = payload.get("rain", {}).get("1h", 0.0)
            return {
                "city": payload.get("name", location),
                "description": weather.get("description", "unknown"),
                "temperature": float(main.get("temp", 24.0)),
                "humidity": int(main.get("humidity", 70)),
                "rain": float(rain or 0.0),
            }
        except ExternalServiceError:
            LOGGER.warning("OpenWeather request failed. Returning neutral weather.")
            return {
                "city": location,
                "description": "unknown",
                "temperature": 24.0,
                "humidity": 70,
                "rain": 0.0,
            }
