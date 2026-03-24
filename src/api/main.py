from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from src.api.schemas import RecommendRequest, RecommendResponse
from src.api.services import service
from src.utils.logger import setup_logger

LOGGER = setup_logger(__name__)
app = FastAPI(title="Voyage Analytics API", version="1.0.0")

BASE_DIR = Path(__file__).resolve().parents[2]
FRONTEND_DIR = BASE_DIR / "frontend"
FRONTEND_INDEX = FRONTEND_DIR / "index.html"

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

if FRONTEND_DIR.exists():
    app.mount("/frontend", StaticFiles(directory=str(FRONTEND_DIR)), name="frontend")


@app.on_event("startup")
def startup_event() -> None:
    try:
        service.initialize()
    except Exception as exc:  # pragma: no cover - depends on local setup
        LOGGER.exception("Startup initialization failed: %s", exc)


@app.get("/")
def health_check() -> dict:
    return {"status": "ok", "service": "voyage-analytics"}


@app.get("/app")
def web_app() -> FileResponse:
    if not FRONTEND_INDEX.exists():
        raise HTTPException(status_code=404, detail="Frontend not found")
    return FileResponse(FRONTEND_INDEX)


@app.post("/recommend", response_model=RecommendResponse)
def recommend(payload: RecommendRequest) -> RecommendResponse:
    try:
        result = service.recommend(
            user_id=payload.user_id,
            budget=payload.budget,
            location=payload.location,
            days=payload.days,
        )
        return RecommendResponse(**result)
    except Exception as exc:
        LOGGER.exception("Recommendation failed: %s", exc)
        raise HTTPException(status_code=500, detail="Recommendation engine failed") from exc


@app.post("/predict", response_model=RecommendResponse)
def predict(payload: RecommendRequest) -> RecommendResponse:
    return recommend(payload)
