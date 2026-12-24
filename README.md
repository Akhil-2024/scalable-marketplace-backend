# Scalable Distributed Marketplace & Order Processing Platform

A **Python 3.12 / FastAPI** port of the original Spring Boot backend. Demonstrates e-commerce product APIs, JWT authentication, transactional inventory, Redis caching and fault-tolerant Kafka event processing. The original Java implementation is preserved in Git history.

## Architecture

```text
Client -> FastAPI REST + JWT -> service -> PostgreSQL
                                 |           | (orders + inventory + outbox)
                             Redis cache     v
                                       outbox publisher -> Kafka
                                                             |
                                                             v
                                               deduplicating notification worker
```

- PostgreSQL transactions lock product rows in ascending ID order before validating stock and decrementing inventory. Duplicate product lines are aggregated. Price is captured at the time of purchase; failed orders roll back the full transaction.
- JWT authentication uses BCrypt password hashes and two-hour HS256 tokens. Register always creates a CUSTOMER; product writes require ADMIN.
- Redis provides a five-minute cache for individual products, evicted after successful updates/orders. Redis failure falls back to the database. Cached stock is never used to authorize a purchase; stale-cache windows remain possible.
- Order and outbox event commit together. Publisher retries Kafka delivery until acknowledged; consumer records event IDs in PostgreSQL to deduplicate notifications. This is at-least-once delivery, not exactly-once external effects. Notifications are simulated, not actual emails.

## Run locally

Install Docker Desktop (Linux containers). Python does not require Java or Maven to build.

```bash
cp .env.example .env
# Set a strong JWT_SECRET and ADMIN_PASSWORD in .env (do not commit it).
docker compose up -d --build
docker compose logs -f api publisher consumer
```

PowerShell: `Copy-Item .env.example .env`. JWT_SECRET must be at least 32 bytes; password must be 12–72 UTF-8 bytes. Use a URL-safe development database password. This port uses a new PostgreSQL Compose volume; old Java data is not automatically migrated.

Swagger / API: http://localhost:8080/docs

| Method | Path | Permission |
|---|---|---|
| POST | /api/auth/register | Public |
| POST | /api/auth/login | Public |
| GET | /api/products | Public |
| GET | /api/products/{id} | Public |
| POST | /api/products | Admin |
| PUT | /api/products/{id} | Admin |
| POST | /api/orders | JWT |
| GET | /api/orders/me | JWT |
| GET | /health | Public |

### Example flow

1. Log in using the ADMIN_EMAIL and ADMIN_PASSWORD configured in .env.
2. Copy accessToken. In Swagger, click Authorize and paste the token; alternatively use Authorization: Bearer TOKEN.
3. Create a product with `{"name":"Keyboard","description":"Mechanical","price":1999,"stock":1}`.
4. Register a buyer using `{"email":"buyer@example.com","password":"BuyerPass123!"}`; authorize with the buyer token.
5. Place an order using `{"items":[{"productId":1,"quantity":1}]}` (replace 1 with returned product ID).
6. Check stock and order history. The first purchase should succeed with 201 and reduce stock to zero; a subsequent purchase should return 409.

## Tests

```bash
python -m pip install -r requirements.txt -r requirements-dev.txt
python -m unittest discover -s tests
# Running API + matching admin environment required:
export ADMIN_PASSWORD='your-local-admin-password'
python scripts/concurrency_test.py
```

The concurrency test targets a product with stock=1 and submits 30 parallel orders. Expected: one success, 29 conflicts, stock=0. This tests overselling, not high-throughput production performance. Optional database integration tests require a fresh isolated DATABASE_URL, RUN_DB_TESTS=1, ADMIN_EMAIL, ADMIN_PASSWORD, JWT_SECRET and httpx. CI runs unit tests and Docker concurrency test.

## AWS deployment approach (not deployed)

Build the Docker image and push it to ECR. Use separate ECS Fargate tasks for the API, publisher and consumer; use an ALB for the API, RDS for PostgreSQL, ElastiCache for Redis and MSK for Kafka. Configure private subnets, security groups, TLS/SASL, IAM and Secrets Manager, and CloudWatch logs. The demo Kafka client uses plaintext; production MSK connectivity requires explicit security configuration. No AWS resources or live endpoint have been created.

## Layout

- app/api.py — endpoints and request validation
- app/security.py — JWT and password hashing
- app/orders.py — transactional inventory and order handling
- app/db.py, schema.sql — PostgreSQL schema and connections
- app/events.py — outbox publisher and deduplicating consumer
- compose.yaml, Dockerfile — local multi-service stack
- tests/ and scripts/ — unit and integration tests
- .github/workflows/ci.yml — CI pipeline

## Verification and limitations

Python unit tests and FastAPI schema/import checks passed during the port. Full service integration and concurrency execution require Docker/network services and still need to be verified. No real payments, shipping, actual email, AWS deployment or measured high-throughput results are claimed. A modular backend with separate event processes, not a fleet of unrelated microservices. For production, add TLS, rate limiting, idempotent order submissions, schema migration tooling, observability, dead-letter policies and tested secure cloud infrastructure.

**Resume-safe description (after running and understanding it):** Python/FastAPI marketplace backend with JWT, PostgreSQL transactional inventory, concurrency-safe order APIs, Redis caching, Kafka transactional outbox and deduplication, Docker and CI tests.
