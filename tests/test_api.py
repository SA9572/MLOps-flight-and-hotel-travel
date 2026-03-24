from __future__ import annotations

from fastapi.testclient import TestClient

from src.api.main import app
from src.api.services import service


def test_health_endpoint() -> None:
    client = TestClient(app)
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_recommend_endpoint_with_mocked_service(monkeypatch) -> None:
    def mock_recommend(user_id: int, budget: float, location: str, days: int):
        return {
            "recommended_flights": [{"travel_code": 1, "destination": location, "estimated_price": 1000.0}],
            "recommended_hotels": [{"travel_code": 1, "hotel_name": "Hotel X", "estimated_total": 500.0}],
            "weather_info": {
                "city": location,
                "description": "clear sky",
                "temperature": 27.0,
                "humidity": 60,
                "rain": 0.0,
            },
        }

    monkeypatch.setattr(service, "recommend", mock_recommend)
    client = TestClient(app)

    payload = {"user_id": 1, "budget": 2500.0, "location": "Sao Paulo", "days": 3}
    response = client.post("/recommend", json=payload)
    assert response.status_code == 200
    body = response.json()
    assert "recommended_flights" in body
    assert "recommended_hotels" in body
    assert "weather_info" in body
