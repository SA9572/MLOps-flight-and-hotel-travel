# API Gateway and Microservice Design Notes

## Services

- `gateway-service`: authentication, quota, routing, TLS termination
- `recommendation-service`: model inference and ranking APIs
- `data-pipeline-service`: ingestion, feature computation, model retraining
- `integration-service`: external API proxy for flights/hotels/weather

## Routing

- `POST /recommend` -> recommendation-service
- `GET /weather/{city}` -> integration-service
- `POST /retrain` -> data-pipeline-service

## Reliability Patterns

- Circuit breaker for unstable external APIs
- Bulkhead isolation between integration-service and model-service
- Idempotent retraining jobs with distributed lock

## Scaling

- Stateless pods scaled by CPU/QPS
- Shared model registry (S3/MLflow) for consistent artifacts
- Redis cache for frequently requested routes
