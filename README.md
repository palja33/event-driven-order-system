```markdown

\# Event-Driven Order \& Inventory System



This project implements a distributed system for order management and inventory reservation using an event-driven architecture. The system consists of two independent services communicating asynchronously via an Apache Kafka message broker, enabling loose coupling, high scalability, and system resilience.



\---



\# 🏗️ Architecture



The system follows an Event-Driven Architecture where services are integrated via a central event stream:



1\. \*\*Order API Service\*\*

&#x20;  \* Accepts incoming REST requests.

&#x20;  \* Validates payloads using Pydantic models.

&#x20;  \* Persists orders to the database.

&#x20;  \* Publishes the `OrderCreated` event to a Kafka topic.

&#x20;  \* Consumes inventory updates via Kafka to dynamically update the final order status in the database.



2\. \*\*Kafka\*\*

&#x20;  \* Acts as the central message broker.

&#x20;  \* Enables asynchronous communication between services.

&#x20;  \* Decouples event producers from consumers.



3\. \*\*Inventory Processing Service\*\*

&#x20;  \* Consumes `OrderCreated` events.

&#x20;  \* Verifies item availability against current stock.

&#x20;  \* Processes item reservations.

&#x20;  \* Publishes the processing outcome (`RESERVED` / `FAILED`) back to Kafka.



\---



\# ⚙️ Key Engineering Decisions



\## Asynchronous Processing

The system utilizes an `async/await` approach with FastAPI and SQLAlchemy `AsyncSession` to enable highly efficient I/O operations and maximize service scalability.



\## Transaction Handling

The Inventory service implements a transactional "persistence-first" approach during order processing:

\* Inventory reservation,

\* Status updates,

\* and Event processing



are executed within a single logical unit supported by an explicit `commit/rollback` safety mechanism.



\## Manual Offset Commit

The Kafka consumer is explicitly configured with:

\* `enable.auto.commit = False`



The offset is committed manually only \*after\* the message has been successfully processed, ensuring an at-least-once delivery guarantee and preventing message loss.



\## Separation of Concerns

The codebase is structured into distinct, decoupled architectural layers:

\* API layer (Routing \& Request handling)

\* Service layer (Core business logic)

\* Repository layer (Data access abstraction)

\* Event layer (Kafka Pub/Sub handling)



This strict separation ensures modularity, long-term maintainability, and clean testability.



\## Dependency Injection

FastAPI's dependency injection system is utilized extensively for providing database sessions, repository instances, and business services, allowing for seamless mocking and isolated testing.



\---



\# 🛠️ Tech Stack



\* \*\*Language:\*\* Python 3.13+

\* \*\*Framework:\*\* FastAPI

\* \*\*Event Streaming:\*\* Apache Kafka

\* \*\*Persistence:\*\* SQLAlchemy + SQLite

\* \*\*Validation:\*\* Pydantic

\* \*\*Environment Manager:\*\* UV

\* \*\*Testing:\*\* Pytest (Unit \& Integration)

\* \*\*Containerization:\*\* Docker \& Docker Compose



\---



\# 🌐 Network \& Ports



| Service           | Host Port | Container Port | Purpose                      |

| ----------------- | --------- | -------------- | ---------------------------- |

| Order Service     | `8000`    | `8000`         | REST API for Orders          |

| Inventory Service | `8001`    | `8001`         | REST API for Inventory       |

| Kafka Broker      | `9092`    | `9092`         | Internal Communication       |

| Kafka External    | `29092`   | `29092`        | Access from the Host Machine |



\---



\# 🚀 Running the Project



The project is fully dockerized for instant local execution.



To build and spin up all services:

```bash

docker-compose up --build

```



Once the system infrastructure boots up, you can access the Swagger UI documentation:

\* \*\*Order API Service:\*\* http://localhost:8000/docs

\* \*\*Inventory Service:\*\* http://localhost:8001/docs



\---



\# 📬 Example: Creating an Order



```bash

curl -X POST http://localhost:8000/orders \\

\-H "Content-Type: application/json" \\

\-d '{

&#x20; "order\_id": "ORDER-1",

&#x20; "item\_id": "ITEM-1",

&#x20; "quantity": 2

}'

```



\---



\# 📦 Example: Adding Inventory



```bash

curl -X POST http://localhost:8001/inventory \\

\-H "Content-Type: application/json" \\

\-d '{

&#x20; "item\_id": "ITEM-1",

&#x20; "quantity": 10

}'

```



\---



\# 🧪 Running Tests



Run the complete test suite:

```bash

uv run pytest

```



Run unit tests only:

```bash

uv run pytest tests/unit

```



Run integration tests only:

```bash

uv run pytest tests/integration

```



\---



\# 🔍 Health Checks



Both services expose dedicated readiness and liveness probes:

```bash

GET /healthz

```



The health check actively validates:

\* Database availability,

\* Kafka broker connectivity,

\* Core operational status of the service instance.



\---



\# 📁 Project Structure



```text

src/

├── api/          # Endpoints and HTTP routing

├── core/         # Configurations and application constants

├── db/           # Database setup, models, and repositories

├── events/       # Kafka consumers, producers, and event schemas

├── schemas/      # Pydantic validation models

├── services/     # Core business logic layers

└── main.py       # FastAPI application entry points

```



\---



\# ⚠️ Assumptions \& Simplifications



To focus on event-driven integration patterns and adhere to the project's recommended timeframe:

\* \*\*Database Choice:\*\* SQLite was used instead of an enterprise relational database (e.g., PostgreSQL) to eliminate setup overhead and facilitate seamless, zero-config local testing.

\* \*\*Security:\*\* Authentication and authorization modules were skipped.

\* \*\*Schema Control:\*\* A centralized Schema Registry was omitted.

\* \*\*Resilience:\*\* A dedicated Dead Letter Queue (DLQ) mechanism was not fully built out.



The overarching goal of the project was to demonstrate solid foundational mechanics: distributed service communication, asynchronous processing, strict transactional consistency, and intuitive clean-code structure.



\---



\# 🔮 Future Improvements



Given the intended scope and estimated implementation time (5–8 hours), I focused primarily on the event-driven architecture, service integration reliability, transactional consistency, and testability.



For a production-grade evolution of this system, the next iterations would include:



\## Code Quality \& DevOps

\* \*\*Static Analysis \& Formatting:\*\* Integration of `mypy` for static type checking and `ruff` for linting/formatting within the CI pipeline.

\* \*\*Configuration Management:\*\* Externalization of configuration via `.env` files and secrets management instead of local defaults.

\* \*\*CI/CD Automation:\*\* Automated test execution, linting, and container image builds on every pull request and push.



\## Reliability \& Resilience

\* \*\*Retry Policies \& Dead Letter Queue (DLQ):\*\* Introducing retry mechanisms and DLQ handling for messages that repeatedly fail processing.

\* \*\*Idempotent Event Processing:\*\* Preventing duplicate inventory reservations in at-least-once delivery scenarios by introducing idempotency safeguards.

\* \*\*Concurrency Control:\*\* Improving inventory reservation consistency through row-level locking or optimistic concurrency strategies.



\## Observability

\* \*\*Structured Logging:\*\* Migrating to structured JSON logging for easier ingestion into centralized logging systems such as ELK or Grafana Loki.

\* \*\*Enhanced Health Checks:\*\* More detailed readiness/liveness probes for Kafka and database connectivity.

\* \*\*Schema Evolution:\*\* Introducing Schema Registry support for Kafka events to ensure backward-compatible event evolution.



\---



\# ✅ Implementation Focus



The primary engineering focus of this implementation was to:

\* Maintain reliable inter-service communication,

\* Guarantee solid asynchronous event flows,

\* Provide high testability,

\* Ensure clear code organization,

\* and properly balance simple pragmatism with a production-oriented architectural mindset.

