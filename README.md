# Marketplace — Interview-Focused Spring Boot Backend

A **real backend implementation**, not a frontend mockup. Uses Java 21, **Spring Boot 4.1.2**, PostgreSQL, Redis, Apache Kafka, JWT, Flyway, Docker Compose, and Maven.

## What is implemented

- Customer signup/login with BCrypt passwords; short-lived HS256 JWTs, resource-server validation and admin-only product writes.
- Products: create, list (paginated), retrieve, edit; validation and proper HTTP error codes.
- Orders: transactional inventory deduction via PostgreSQL `SELECT ... FOR UPDATE` (`PESSIMISTIC_WRITE`). Product locks are acquired in a fixed ascending-ID order to reduce deadlocks.
- All order items store the price **at purchase time**, independent of future price edits.
- Redis caches individual products for five minutes; changed products are evicted **after an update or order transaction commits**.
- Transactional outbox: a pending Kafka event is inserted in the **same database transaction** as the order. A scheduled publisher retries if Kafka is unavailable and locks pending outbox rows with `SKIP LOCKED`.
- Kafka consumer simulates notifications and records processed event IDs in PostgreSQL. The delivery guarantee is **at least once**, not exactly once.
- Flyway-managed schema and indexes; Docker Compose, unit tests, GitHub Actions CI, REST request examples, and a Python concurrency script.

**Not implemented:** real payment gateway, refunds, shipping, actual email delivery, product search, full AWS infrastructure, and a GUI. Do not claim those are implemented in interviews. The repository supplies a local Docker deployment only, **not** an AWS deployment.

## 1. Prerequisites

Install **Docker Desktop** (enable WSL2 backend on Windows). Alternatively, use Java 21 + Maven 3.9+ and run PostgreSQL, Redis, Kafka separately. VS Code with Java Extension Pack and Spring Boot Extension Pack works well.

## 2. Run everything in Docker (recommended)

Open the `marketplace` folder in VS Code, open the integrated terminal, and run:

```bash
cp .env.example .env          # Linux/macOS/Git Bash
# PowerShell: Copy-Item .env.example .env
```

Edit `.env` and **replace** `JWT_SECRET` and `ADMIN_PASSWORD` with new long, private values. Password must contain at least 12 characters. For local development only, the example secrets work unchanged.

```bash
docker compose up --build -d
docker compose logs -f app
```

The first build downloads Maven dependencies and images and may take several minutes. The project archive contains source code and a Maven POM, not pre-downloaded Maven dependencies. When the application starts, REST API: **http://localhost:8080**. Kafka, PostgreSQL, and Redis start as separate Docker services. Kafka might need an extra moment on first boot; the app restarts automatically if it fails during initial startup.

Stop:

```bash
docker compose down
```

To **erase local database records** (destructive): `docker compose down -v`.

## 3. Run Java in VS Code (optional, faster to debug)

First start only the dependencies:

```bash
docker compose up -d postgres redis kafka
```

Set environment variables before running Spring Boot (the `.env` file is not automatically loaded by Maven):

PowerShell:

```powershell
$env:JWT_SECRET = "replace-with-your-own-very-long-secret-123456789"
$env:ADMIN_EMAIL = "admin@example.com"
$env:ADMIN_PASSWORD = "replace-with-your-own-long-admin-password"
mvn spring-boot:run
```

For this local mode, `application.properties` connects to `localhost:5432`, `localhost:6379`, and `localhost:29092`. If you changed the PostgreSQL password in `.env`, also set `$env:DATABASE_PASSWORD` to the same value. To run via VS Code **Run**, ensure the same variables exist in that launch environment.

## 4. API endpoints

| Method | Path | Permission | Notes |
|--------|------|------------|-------|
| POST | `/api/auth/register` | public | always creates a CUSTOMER |
| POST | `/api/auth/login` | public | returns a JWT (two-hour expiry) |
| GET | `/api/products` | public | `?page=0&size=20` |
| GET | `/api/products/{id}` | public | cached in Redis |
| POST | `/api/products` | ADMIN | creates product |
| PUT | `/api/products/{id}` | ADMIN | replaces name, description, price, stock |
| POST | `/api/orders` | JWT required | transactional order |
| GET | `/api/orders/me` | JWT required | customer's latest 50 orders |

See `requests.http` for example HTTP requests (install the **REST Client** VS Code extension), or use Postman. Replace `adminToken`/`buyerToken` values after login. The example admin credentials in `requests.http` only work if you kept them in `.env`.

### Example request sequence

**1. Login as admin** (the admin is created at startup using your `.env` settings):

```http
POST /api/auth/login
Content-Type: application/json

{"email":"admin@example.com","password":"<your ADMIN_PASSWORD>"}
```

**2. Create product** (substitute admin token):

```http
POST /api/products
Authorization: Bearer <ADMIN_TOKEN>
Content-Type: application/json

{"name":"Keyboard","description":"Mechanical","price":1999.00,"stock":1}
```

**3. Register buyer:**

```http
POST /api/auth/register
Content-Type: application/json

{"email":"buyer@example.com","password":"BuyerPass123!"}
```

**4. Place order** using buyer's token, product id returned in step 2:

```http
POST /api/orders
Authorization: Bearer <BUYER_TOKEN>
Content-Type: application/json

{"items":[{"productId":1,"quantity":1}]}
```

Expected: `201 Created`, and updated stock is 0. Subsequent attempts return `409 Conflict` (insufficient stock). Use `GET /api/orders/me` for history.

## 5. Test

Maven unit tests (Java 21 and Maven required):

```bash
mvn test
```

Run actual **30-way concurrency** against a fully running stack:

PowerShell:

```powershell
$env:ADMIN_EMAIL = "admin@example.com"
$env:ADMIN_PASSWORD = "<your ADMIN_PASSWORD>"
python scripts/concurrency_test.py
```

Expected output: `PASS: exactly one successful order, 29 inventory conflicts, final stock=0`. The Python script uses only Python standard library. Note: its 30 calls use the same registered test buyer (this tests inventory locking, not authentication scale).

## 6. Architecture and interview talking points

```
Postman -> Spring Security (JWT) -> Controller -> Service -> JPA -> PostgreSQL
                                                  |                  |
                                              Redis cache        Outbox row
                                                                        |
                                                background publisher -> Kafka
                                                                              |
                                                              idempotent consumer
```

**Why not call Kafka directly inside `@Transactional`?** A database commit and Kafka publish are separate operations. If Kafka fails while the order succeeds, you lose an event. The outbox row is inserted transactionally with the order, and a scheduled publisher retries later.

**How is overselling prevented?** The order service locks every required `products` row with `PESSIMISTIC_WRITE` inside a transaction, checks stock, updates inventory, and persists the order. Competing transactions wait for the lock and see the updated stock. Multi-product locks are taken in ascending product-ID order to reduce deadlock risk.

**What happens if a Kafka event is delivered twice?** `consumed_events` has event UUID as primary key. The consumer checks it before processing. This demo consumer has no external side effects; a production email/payment system would need robust idempotent side-effect handling as well.

**Cache correctness limitations:** The product cache is evicted after successful order or admin-update commits, and has a five-minute TTL. A tiny stale-read window can still exist between commit and cache eviction, or with concurrent cache fills. Treat PostgreSQL as the source of truth; never use Redis cache values to determine purchase eligibility.

**Tradeoff:** This is a modular monolith, not independently deployed microservices. It avoids distributed transaction complexity while still demonstrating Kafka-driven asynchronous workflows. For production, add observability, multi-instance deployment, dead-letter processing, retries with exponential backoff, stronger admin lifecycle management, secret vaulting, rate limiting, and real load testing.

## 7. Schema

`app_users` -> `purchase_orders` -> `order_items` -> `products`; `outbox_events` -> `purchase_orders`; `consumed_events` holds the processed Kafka event UUIDs. Schema is in `src/main/resources/db/migration/V1__init.sql`. Hibernate uses `ddl-auto=validate` (Flyway is responsible for schema changes).

## 8. Resume-safe description

> Built a transactional Java/Spring Boot marketplace backend with PostgreSQL, concurrency-safe inventory and order APIs, JWT authentication, Redis caching, Kafka event processing using a transactional outbox, Flyway migrations, Docker Compose and automated tests.

Do not claim **AWS deployment, proven high-throughput load-test results, or production-level fault tolerance** until you actually deploy/measure them.
