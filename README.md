# Voyage Analytics: MLOps-based Travel Recommendation System

Production-oriented travel recommendation platform combining ML, live APIs, FastAPI serving, and MLOps automation.

## Features

- End-to-end ML pipeline: ingest -> preprocess -> feature engineer -> train -> evaluate -> persist
- Recommendation engines:
  - Content-based filtering
  - Collaborative filtering (matrix factorization via SVD)
  - Hybrid recommendation ranking
- Evaluation metrics: Precision@K, Recall@K, RMSE
- Real-time API integration:
  - Aviationstack (flight enrichment)
  - MakCorps (hotel price enrichment)
  - OpenWeather (weather-aware ranking context)
- FastAPI backend:
  - `GET /` health check
  - `POST /recommend` recommendation endpoint
- MLOps:
  - MLflow experiment tracking
  - DVC pipeline stages
  - Retraining trigger logic
- DevOps:
  - Dockerized API
  - docker-compose support
  - GitHub Actions CI workflow
- Testing:
  - Data, training pipeline, and API tests with pytest

## Project Structure

```text
src/
  api/
  data/
  features/
  models/
  pipelines/
  utils/
configs/
data/
  raw/
  processed/
mlops/
docker/
models/
logs/
scripts/
tests/
```

## Quick Start

1. Install dependencies

```bash
pip install -r requirements.txt
```

1. Configure secrets

```bash
cp .env.example .env
# fill AVIATIONSTACK_API_KEY, MAKCORPS_API_KEY, OPENWEATHER_API_KEY
```

1. Train model artifacts

```bash
python -m scripts.run_pipeline
```

1. Run API

```bash
python -m scripts.run_api
```

1. Open the frontend showcase

```bash
cd frontend
python -m http.server 5500
```

Then open `http://127.0.0.1:5500` in your browser.

1. Test API

```bash
curl -X POST http://localhost:8000/recommend \
  -H "Content-Type: application/json" \
  -d '{"user_id":1,"budget":2500,"location":"Sao Paulo","days":3}'
```

## Docker

```bash
docker compose up --build
```

## Frontend Demo

- Location: `frontend/index.html`
- Features:
  - Interactive recommendation request form
  - Live rendering of flights, hotels, and weather results
  - Offline demo mode for classroom presentations

## MLOps Commands

MLflow UI:

```bash
mlflow ui --backend-store-uri ./mlruns
```

DVC pipeline run:

```bash
cd mlops
dvc repro
```

## Testing

```bash
pytest -q
```

## Advanced System Design

### Microservices Blueprint

- API Gateway Service:
  - Auth, request routing, rate limiting
  - Routes to Model Service and Data Service
- Model Service:
  - Hosts recommendation inference API
  - Loads trained hybrid model artifacts
- Data Pipeline Service:
  - Scheduled ingestion, preprocessing, retraining, validation
- Integration Service:
  - Wraps Aviationstack, MakCorps, OpenWeather with retries/circuit-breakers

### Scalability Strategy

- Horizontal scaling:
  - Multiple stateless API replicas behind load balancer
- Load balancing:
  - L7 ingress (Nginx/ALB) with health checks
- Caching (Redis):
  - Cache weather and external API responses
  - Cache top recommendations for hot users/locations
- Async queues:
  - Offload retraining and heavy enrichment tasks to workers

## Deployment Targets

- AWS: ECS/Fargate or EKS + RDS + ElastiCache + S3 model storage
- Render: Deploy API container directly with env vars
- Railway: Deploy from Dockerfile + managed variables

## Deploy On Render

1. Push this repository to GitHub.
1. In Render, click New + and select Blueprint.
1. Choose this repository so Render reads `render.yaml`.
1. Set required environment variables in Render:

- `AVIATIONSTACK_API_KEY`
- `MAKCORPS_API_KEY`
- `OPENWEATHER_API_KEY`

1. Deploy.

After deployment:

- API health: `https://<your-render-service>.onrender.com/`
- Frontend app: `https://<your-render-service>.onrender.com/app`
- API endpoint: `https://<your-render-service>.onrender.com/recommend`
