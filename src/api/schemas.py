from __future__ import annotations

from pydantic import BaseModel, Field, field_validator


class RecommendRequest(BaseModel):
    user_id: int = Field(..., ge=0)
    budget: float = Field(..., gt=0)
    location: str = Field(..., min_length=2, max_length=80)
    days: int = Field(..., ge=1, le=30)

    @field_validator("location")
    @classmethod
    def normalize_location(cls, value: str) -> str:
        return value.strip()


class WeatherInfo(BaseModel):
    city: str
    description: str
    temperature: float
    humidity: int
    rain: float


class RecommendResponse(BaseModel):
    recommended_flights: list[dict]
    recommended_hotels: list[dict]
    weather_info: WeatherInfo | dict
