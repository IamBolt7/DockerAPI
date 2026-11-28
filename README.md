# DockerAPI — Containerized FastAPI Student Management Service

Made by **Arnav Daftuar**

Navigation: [API Routes](./docs/API_ROUTES.md) · [Docker and Scaling](./docs/DOCKER_AND_SCALING.md) · [CI/CD Pipeline](./docs/CI_CD_GUIDE.md) · [Live Portal](https://iambolt7.github.io/DockerAPI/) · [Backend Development Repo](https://github.com/IamBolt7/Backend.Develepment.18722)

DockerAPI is the Unit 4 Project-Based Learning (PBL) build for Backend Development (18722). It takes the FastAPI and SQLAlchemy Student Management API from the JWT Authentication Lab and turns it into a containerized, observable, and automatically tested service ready for Docker Compose, Nginx load balancing, and GitHub Actions CI/CD.

[![Made by Arnav Daftuar](https://img.shields.io/badge/Made%20by-Arnav%20Daftuar-1d1d1f?style=flat-square)](https://github.com/IamBolt7/DockerAPI)
[![FastAPI](https://img.shields.io/badge/Framework-FastAPI-2c2c2e?style=flat-square)](./main.py)
[![Docker](https://img.shields.io/badge/Container-Docker%20Compose-3a3a3c?style=flat-square)](./docker-compose.yml)
[![Hosted Portal](https://img.shields.io/badge/Portal-GitHub%20Pages-6e6e73?style=flat-square)](https://iambolt7.github.io/DockerAPI/)

---

## Quick Links and Documentation Routing

Every guide and component in this repository links cleanly to both GitHub source files and the hosted documentation portal.

| Section | Purpose | Repository Path | Portal Route |
| --- | --- | --- | --- |
| **Overview** | Architecture, quick start, and project map | [README.md](./README.md) | [Open Overview](https://iambolt7.github.io/DockerAPI/#doc=README.md) |
| **API Routes** | Full endpoint specs, payloads, auth rules, and curl examples | [docs/API_ROUTES.md](./docs/API_ROUTES.md) | [Open API Routes](https://iambolt7.github.io/DockerAPI/#doc=docs/API_ROUTES.md) |
| **Docker and Scaling** | Dockerfile, Docker Compose, health checks, and Nginx load balancing | [docs/DOCKER_AND_SCALING.md](./docs/DOCKER_AND_SCALING.md) | [Open Docker Guide](https://iambolt7.github.io/DockerAPI/#doc=docs/DOCKER_AND_SCALING.md) |
| **CI/CD Pipeline** | `automationTesting.py`, GitHub Actions workflow, GHCR, and Docker Hub | [docs/CI_CD_GUIDE.md](./docs/CI_CD_GUIDE.md) | [Open CI/CD Guide](https://iambolt7.github.io/DockerAPI/#doc=docs/CI_CD_GUIDE.md) |
| **Route Explorer** | Interactive endpoint inspector and local container tester | [index.html](./index.html) | [Open Route Explorer](https://iambolt7.github.io/DockerAPI/#routes) |
| **Parent Course Repo** | Main Backend Development 18722 coursework archive | [Backend.Develepment.18722](https://github.com/IamBolt7/Backend.Develepment.18722) | [Course Portal](https://iambolt7.github.io/Backend.Develepment.18722/) |

---

## What Changed From the Original Lab

In the earlier [JWT Authentication Lab](https://github.com/IamBolt7/Backend.Develepment.18722/tree/main/Theory/JWT-Authentication-Lab), the focus was purely on password hashing and Bearer tokens. Moving that service toward production required solving a few practical gaps:

1. **Complete Student CRUD lifecycle:** Added `GET /students`, `GET /students/{student_id}`, `PUT /students/{student_id}`, and `DELETE /students/{student_id}` alongside `/register`, `/login`, `/me`, and `/protected`, with strict ownership checks so students cannot modify or delete someone else's account.
2. **Observability out of the box:** Added HTTP middleware in [`main.py`](./main.py) that records request method, path, response status, and execution time in milliseconds without logging passwords or tokens, paired with a `/health` endpoint that verifies SQLite connectivity.
3. **Clean container packaging:** Added [`Dockerfile`](./Dockerfile), [`.dockerignore`](./.dockerignore), and [`docker-compose.yml`](./docker-compose.yml) with named volume persistence so database records survive container restarts.
4. **Horizontal scaling demo:** Included [`docker-compose.scale.yml`](./docker-compose.scale.yml) and [`nginx.conf`](./nginx.conf) so multiple FastAPI instances can sit behind a single Nginx reverse proxy on port `8080`.
5. **Automated verification and CI/CD:** Added [`automationTesting.py`](./automationTesting.py) and [`.github/workflows/docker-ci-cd.yml`](./.github/workflows/docker-ci-cd.yml) to test every route directly and inside a built container on every push.

---

## Project Structure

```text
DockerAPI/
├── .github/
│   └── workflows/
│       └── docker-ci-cd.yml      # Automated pytest + Docker build + registry push
├── assets/
│   ├── css/site.css              # Monochrome GitHub Pages portal styling
│   └── js/site.js                # Portal router, markdown viewer, and route explorer
├── docs/
│   ├── API_ROUTES.md             # Endpoint reference and request/response examples
│   ├── DOCKER_AND_SCALING.md     # Containerization, Compose, and Nginx load balancing
│   └── CI_CD_GUIDE.md            # Test automation and GitHub Actions guide
├── .dockerignore                 # Excludes local virtualenvs, git data, and DB files
├── .env.example                  # Sample environment variables
├── .gitignore                    # Keeps secrets and local SQLite files out of git
├── .nojekyll                     # Enables clean static hosting on GitHub Pages
├── auth.py                       # Bcrypt password hashing and HS256 JWT helpers
├── automationTesting.py          # End-to-end pytest suite covering every route
├── database.py                   # SQLAlchemy engine, session setup, and DB health probe
├── docker-compose.scale.yml      # Multi-replica FastAPI + Nginx load-balanced stack
├── docker-compose.yml            # Single-command service orchestration
├── Dockerfile                    # python:3.12-slim container build with healthcheck
├── index.html                    # Hosted GitHub Pages portal entry point
├── main.py                       # FastAPI app, logging middleware, and route handlers
├── models.py                     # SQLAlchemy Student table definition
├── nginx.conf                    # Reverse proxy upstream configuration
├── README.md                     # Main repository hub and routing directory
└── requirements.txt              # Python runtime and test dependencies
```

---

## Route Summary

Every route below is covered by [`automationTesting.py`](./automationTesting.py). Full payload schemas and curl commands live in [docs/API_ROUTES.md](./docs/API_ROUTES.md).

| Method | Path | Auth Required | Purpose |
| --- | --- | --- | --- |
| `GET` | `/` | No | Service metadata, hostname instance ID, and route index |
| `GET` | `/health` | No | Liveness and SQLite database connectivity probe |
| `POST` | `/register` | No | Register a new student with bcrypt password hashing |
| `POST` | `/students` | No | Registration alias for `/register` |
| `POST` | `/login` | No | Verify credentials and issue a signed `HS256` JWT |
| `GET` | `/me` | Bearer JWT | Return the authenticated student's profile |
| `GET` | `/protected` | Bearer JWT | Confirm valid JWT access and return greeting |
| `GET` | `/students` | No | List students with optional `branch`, `limit`, and `offset` |
| `GET` | `/students/{student_id}` | No | Fetch a single student by numeric ID |
| `PUT` | `/students/{student_id}` | Bearer JWT | Update student details (account owner or admin only) |
| `DELETE` | `/students/{student_id}` | Bearer JWT | Delete student record (account owner or admin only) |

---

## Running Locally

### Option 1: Docker Compose (Recommended)

```bash
git clone https://github.com/IamBolt7/DockerAPI.git
cd DockerAPI
docker compose up -d --build
```

The API will be available at `http://localhost:8000` and interactive OpenAPI docs at `http://localhost:8000/docs`.

### Option 2: Python Virtual Environment

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --host 127.0.0.1 --port 8000 --reload
```

### Option 3: Run Automated Route Tests

With the server running on port `8000`:

```bash
pytest automationTesting.py -v
# or
python3 automationTesting.py
```

To test a container running on another port, pass `BASE_URL`:

```bash
BASE_URL=http://127.0.0.1:8080 pytest automationTesting.py -v
```

### Option 4: Horizontal Scaling with Nginx

```bash
docker compose -f docker-compose.scale.yml up -d --build --scale api=2
curl http://localhost:8080/health
```

---

## Architecture Flow

```text
Client / curl / automationTesting.py
      │
      ▼
Nginx Load Balancer (:8080, optional scale mode)
      │
      ▼
FastAPI Container (:8000)
      ├── Logging Middleware (method, path, status, duration_ms)
      ├── Auth Guard (OAuth2 Bearer + PyJWT + bcrypt)
      └── Route Handlers (/, /health, /register, /login, /students)
            │
            ▼
SQLAlchemy ORM ──▶ SQLite Volume (/app/data/students.db)
```

---

## Navigation

- [API Routes Reference](./docs/API_ROUTES.md)
- [Docker and Horizontal Scaling Guide](./docs/DOCKER_AND_SCALING.md)
- [Automated Testing and CI/CD Guide](./docs/CI_CD_GUIDE.md)
- [Hosted GitHub Pages Portal](https://iambolt7.github.io/DockerAPI/)
- [Backend Development 18722 Main Repository](https://github.com/IamBolt7/Backend.Develepment.18722)

Made by **Arnav Daftuar**
