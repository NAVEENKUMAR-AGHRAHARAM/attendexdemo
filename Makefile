.PHONY: up down restart logs migrate seed test health kong-sync pull-model clean build

# ── Docker Compose ─────────────────────────────────────────────────────────
up:
	@echo "🚀 Starting AttendX platform..."
	docker compose up -d
	@echo "✅ All services started. Run 'make health' to verify."

down:
	@echo "🛑 Stopping AttendX platform..."
	docker compose down

restart:
	docker compose restart

logs:
	docker compose logs -f --tail=100

logs-%:
	docker compose logs -f --tail=100 $*

build:
	docker compose build --parallel

clean:
	docker compose down -v --remove-orphans
	@echo "⚠️  All volumes deleted."

# ── Database ───────────────────────────────────────────────────────────────
migrate:
	@echo "📦 Running database migrations..."
	docker compose exec employee-service alembic upgrade head
	@echo "✅ Migrations complete."

migrate-history:
	docker compose exec employee-service alembic history

migrate-rollback:
	docker compose exec employee-service alembic downgrade -1

seed:
	@echo "🌱 Seeding demo data..."
	docker compose exec employee-service python /app/scripts/seed_data.py
	@echo "✅ Seed data loaded."

# ── Health Checks ──────────────────────────────────────────────────────────
health:
	@echo "🏥 Checking service health..."
	@for port in 8001 8002 8003 8004 8005 8006 8007 8008; do \
		status=$$(curl -s -o /dev/null -w "%{http_code}" http://localhost:$$port/health); \
		if [ "$$status" = "200" ]; then \
			echo "  ✅ Port $$port — UP"; \
		else \
			echo "  ❌ Port $$port — DOWN (HTTP $$status)"; \
		fi \
	done

# ── Testing ────────────────────────────────────────────────────────────────
test:
	@echo "🧪 Running all service tests..."
	docker compose exec employee-service pytest tests/ -v --cov=. --cov-report=term-missing
	docker compose exec attendance-service pytest tests/ -v --cov=. --cov-report=term-missing
	docker compose exec performance-service pytest tests/ -v --cov=. --cov-report=term-missing
	docker compose exec leave-service pytest tests/ -v --cov=. --cov-report=term-missing
	docker compose exec recognition-service pytest tests/ -v --cov=. --cov-report=term-missing
	docker compose exec notification-service pytest tests/ -v --cov=. --cov-report=term-missing
	docker compose exec ai-service pytest tests/ -v --cov=. --cov-report=term-missing
	docker compose exec reporting-service pytest tests/ -v --cov=. --cov-report=term-missing

test-%:
	docker compose exec $*-service pytest tests/ -v --cov=. --cov-report=term-missing

test-ai:
	docker compose exec ai-service pytest tests/ -v --cov=. --cov-report=term-missing

# ── Kong ───────────────────────────────────────────────────────────────────
kong-sync:
	@echo "🔧 Syncing Kong declarative config..."
	docker compose exec kong deck sync --config /etc/kong/kong.yml
	@echo "✅ Kong config synced."

kong-validate:
	docker compose exec kong deck validate --config /etc/kong/kong.yml

# ── AI / ML ────────────────────────────────────────────────────────────────
pull-model:
	@echo "📥 Pulling Mistral 7B model via Ollama (this may take a while)..."
	docker compose exec ollama ollama pull mistral:7b
	docker compose exec ollama ollama pull nomic-embed-text
	@echo "✅ Models ready."

train-attrition:
	@echo "🤖 Training attrition prediction model..."
	docker compose exec ai-service python /app/ml/attrition_trainer.py
	@echo "✅ Model trained and registered in MLflow."

# ── Kafka ──────────────────────────────────────────────────────────────────
kafka-init:
	@echo "📨 Creating Kafka topics..."
	docker compose exec kafka1 /scripts/init_kafka_topics.sh
	@echo "✅ Kafka topics created."

kafka-topics:
	docker compose exec kafka1 kafka-topics.sh --bootstrap-server kafka1:9092 --list

# ── Keycloak ───────────────────────────────────────────────────────────────
keycloak-import:
	@echo "🔐 Importing Keycloak realm..."
	docker compose exec keycloak /opt/keycloak/bin/kc.sh import --file /opt/keycloak/data/import/attendx-realm.json
	@echo "✅ Realm imported."

# ── Development ────────────────────────────────────────────────────────────
dev:
	docker compose -f docker-compose.yml -f docker-compose.dev.yml up -d

shell-%:
	docker compose exec $*-service /bin/bash

psql:
	docker compose exec postgres psql -U attendx -d attendx

redis-cli:
	docker compose exec redis redis-cli

# ── MinIO ──────────────────────────────────────────────────────────────────
minio-init:
	@echo "🗄️  Initializing MinIO buckets..."
	docker compose exec minio mc alias set local http://minio:9000 minioadmin minioadmin
	docker compose exec minio mc mb local/attendx-photos --ignore-existing
	docker compose exec minio mc mb local/attendx-documents --ignore-existing
	docker compose exec minio mc mb local/attendx-reports --ignore-existing
	docker compose exec minio mc mb local/attendx-mlflow --ignore-existing
	@echo "✅ MinIO buckets created."

# ── Full Setup ─────────────────────────────────────────────────────────────
setup: up
	@echo "⏳ Waiting for services to be ready (60s)..."
	@sleep 60
	@make kafka-init
	@make minio-init
	@make keycloak-import
	@make migrate
	@make seed
	@make pull-model
	@echo ""
	@echo "🎉 AttendX is ready!"
	@make health
