
# AttendX — AI-Powered Workforce Intelligence Platform

A production-ready, multi-tenant SaaS platform for workforce management with AI-powered attendance, performance analytics, and an intelligent HR copilot.

## Architecture Overview

```
                    ┌─────────────────────────────────────────────────────────┐
                    │                  Flutter Mobile App                      │
                    └────────────────────────┬────────────────────────────────┘
                                             │ HTTPS
                    ┌────────────────────────▼────────────────────────────────┐
                    │              Kong API Gateway (Port 8000)                │
                    │     JWT Validation · Rate Limiting · CORS · Logging      │
                    └──┬──────┬──────┬──────┬──────┬──────┬──────┬───────────┘
                       │      │      │      │      │      │      │
              ┌────────▼─┐ ┌──▼───┐ ┌▼───┐ ┌▼───┐ ┌▼───┐ ┌▼───┐ ┌▼───┐ ┌──▼───┐
              │ Employee │ │Attn  │ │Perf│ │Leav│ │Recg│ │Notf│ │ AI │ │Rept  │
              │  :8001   │ │:8002 │ │:803│ │:804│ │:805│ │:806│ │:807│ │:8008 │
              └────┬─────┘ └──┬───┘ └┬───┘ └┬───┘ └┬───┘ └┬───┘ └┬───┘ └──┬───┘
                   │           │      │      │      │      │      │         │
              ┌────▼───────────▼──────▼──────▼──────▼──────▼──────▼─────────▼───┐
              │                    Apache Kafka (Event Streaming)                │
              └──────────────────────────────────────────────────────────────────┘
              ┌───────────┐ ┌───────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐
              │PostgreSQL │ │  Redis 7  │ │ClickHouse│ │  Milvus  │ │  MinIO   │
              │16+PostGIS │ │  Cache    │ │Analytics │ │ Vectors  │ │ Storage  │
              └───────────┘ └───────────┘ └──────────┘ └──────────┘ └──────────┘
```

## Quick Start

### Prerequisites
- Docker Desktop 4.x with ≥8GB RAM allocated (≥16GB recommended for AI features)
- Docker Compose v2
- Make

### Start the platform
```bash
# Clone and navigate
cd AttendX

# Copy environment config
cp .env.example .env

# Start all services (first run downloads images, may take 10–15 min)
make up

# Run database migrations
make migrate

# Seed demo data (tenant, org, 10 sample employees)
make seed

# Check all services are healthy
make health
```

### Service URLs (after `make up`)
| Service | URL |
|---------|-----|
| Employee API | http://localhost:8001/docs |
| Attendance API | http://localhost:8002/docs |
| Performance API | http://localhost:8003/docs |
| Leave API | http://localhost:8004/docs |
| Recognition API | http://localhost:8005/docs |
| Notification API | http://localhost:8006/docs |
| AI/Copilot API | http://localhost:8007/docs |
| Reporting API | http://localhost:8008/docs |
| Kong Gateway | http://localhost:8000 |
| Kong Admin | http://localhost:8001 (Kong internal) |
| Keycloak | http://keycloak.attendx.local:8080 |
| Kafka UI | http://localhost:9080 |
| MinIO Console | http://localhost:9001 |
| MLflow | http://localhost:5000 |
| Grafana | http://localhost:3000 |
| Prometheus | http://localhost:9090 |
| Jaeger | http://localhost:16686 |
| OpenSearch Dashboards | http://localhost:5601 |

### Default Credentials
- Keycloak Admin: `admin` / `admin`
- PostgreSQL: `attendx` / `attendx_secret`
- Redis: no auth (dev mode)
- MinIO: `minioadmin` / `minioadmin`
- Grafana: `admin` / `admin`

## Repository Structure

```
AttendX/
├── services/                  # All 8 FastAPI microservices
│   ├── employee-service/
│   ├── attendance-service/
│   ├── performance-service/
│   ├── leave-service/
│   ├── recognition-service/
│   ├── notification-service/
│   ├── ai-service/
│   └── reporting-service/
├── shared/                    # Shared libraries (DB models, auth, kafka)
│   ├── db/
│   ├── auth/
│   ├── kafka/
│   └── utils/
├── mobile/attendx/            # Flutter mobile application
├── infra/                     # Infrastructure as Code
│   ├── terraform/             # AWS resource provisioning
│   ├── helm/                  # Kubernetes Helm charts
│   ├── kong/                  # Kong declarative config
│   └── keycloak/              # Realm configuration
├── observability/             # Prometheus, Grafana, Loki, Jaeger config
├── scripts/                   # Seed data, init scripts
└── docker-compose.yml         # Full local development stack
```

## Technology Stack

| Layer | Technology |
|-------|-----------|
| Mobile | Flutter + Riverpod + GoRouter |
| Backend | Python 3.11 + FastAPI |
| Auth | Keycloak 24 (OAuth2/JWT) |
| API Gateway | Kong Gateway OSS |
| Primary DB | PostgreSQL 16 + PostGIS |
| Cache | Redis 7 |
| Analytics DB | ClickHouse |
| Vector DB | Milvus |
| Object Storage | MinIO |
| Search | OpenSearch |
| Messaging | Apache Kafka + RabbitMQ |
| LLM | Mistral 7B via Ollama |
| AI Orchestration | LangChain + LangGraph |
| Face Recognition | InsightFace |
| Speech-to-Text | Whisper |
| ML | PyTorch + MLflow + TorchServe |
| Containers | Docker + Kubernetes |
| CI/CD | Jenkins + Harbor + SonarQube |
| Observability | Prometheus + Grafana + Loki + Jaeger |
| IaC | Terraform (AWS) |

## Make Targets

```bash
make up          # Start all services
make down        # Stop all services
make restart     # Restart all services
make logs        # Follow all service logs
make migrate     # Run Alembic DB migrations
make seed        # Seed demo data
make test        # Run all service tests
make health      # Check all service health endpoints
make kong-sync   # Push Kong declarative config
make pull-model  # Pull Mistral 7B model via Ollama
```

## AI Recommendation and Prediction Engine

Component 2 is implemented inside `services/ai-service` and reuses the shared PostgreSQL schema, FastAPI router pattern, Keycloak role dependencies, MLflow, Ollama, and Milvus infrastructure.

### APIs

All endpoints are exposed through the AI service at `http://localhost:8007/docs`.

| Method | Path | Purpose |
|---|---|---|
| POST | `/api/v1/predictions/attrition/{employee_id}` | Generate and store one attrition prediction |
| POST | `/api/v1/predictions/attrition/department/{department_id}` | Generate predictions for active employees in a department |
| GET | `/api/v1/predictions/attrition/{employee_id}` | Return the latest attrition prediction |
| POST | `/api/v1/recommendations/promotion/{employee_id}` | Generate promotion readiness recommendation |
| GET | `/api/v1/recommendations/promotion/department/{department_id}` | Return department promotion-readiness ranking from stored recommendations |
| POST | `/api/v1/recommendations/skill-gap/{employee_id}` | Generate skill gap analysis and learning recommendation |
| GET | `/api/v1/recommendations/ranking/{department_id}` | Generate weighted employee ranking for a department |

### Data Model

The engine stores inference outputs in:

- `ai_prediction`: attrition risk score, confidence score, risk category, and top risk factors.
- `ai_recommendation`: promotion readiness, skill gap analysis, learning recommendations, and ranking JSON.
- `ai_model_registry`: MLflow model metadata and lifecycle stage.
- `ai_embedding`: Milvus references for face, document, and performance-review embeddings.

Run migrations with:

```bash
make migrate
```

### MLflow

Train and register the attrition model with:

```bash
make train-attrition
```

The trainer logs parameters, optimizer/loss, train/validation loss, accuracy, precision, recall, F1, ROC AUC, confusion matrix, feature importance, normalization parameters, and the registered PyTorch model `attendx-attrition-model`.

### TorchServe

TorchServe assets live under `services/ai-service/torchserve`.

- `attrition_handler.py` loads `models:/attendx-attrition-model/Production` from MLflow.
- `config.properties` defines inference, management, metrics, and model-store settings.

The FastAPI service keeps deterministic fallback inference available for local development when TorchServe or MLflow production models are not yet promoted.

### LLM and Vector Search

Promotion and skill-gap recommendation text uses Mistral through Ollama (`OLLAMA_BASE_URL`, `OLLAMA_MODEL`) with deterministic fallback text if Ollama is unavailable. Skill-gap analysis records Milvus-ready metadata and can be connected to BAAI BGE embeddings using the existing Milvus infrastructure.

### Testing

Focused AI unit tests are in `services/ai-service/tests`.

```bash
python -m pytest services/ai-service/tests -q
```

For full platform verification, run:

```bash
make up
make migrate
make train-attrition
make test-ai
make health
```
