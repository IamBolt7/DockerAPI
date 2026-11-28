# Docker, Compose, Monitoring, and Horizontal Scaling

Navigation: [Main README](../README.md) · [API Routes](./API_ROUTES.md) · [CI/CD Pipeline](./CI_CD_GUIDE.md) · [Live Portal](https://iambolt7.github.io/DockerAPI/#doc=docs/DOCKER_AND_SCALING.md)

This guide covers how the Student Management API is packaged with Docker, managed with Docker Compose, monitored via structured logs, and scaled behind Nginx.

---

## 1. Dockerfile Design

[`Dockerfile`](../Dockerfile) uses `python:3.12-slim` to keep image size small and builds predictable:

1. Sets `PYTHONDONTWRITEBYTECODE=1` and `PYTHONUNBUFFERED=1` so container logs stream immediately to `docker logs`.
2. Copies [`requirements.txt`](../requirements.txt) first and installs dependencies before copying source code, maximizing Docker layer cache reuse.
3. Exposes port `8000` and defines a native `HEALTHCHECK` against `http://127.0.0.1:8000/health`.
4. Launches Uvicorn bound to `0.0.0.0:8000`.

### Build and Run Manually

```bash
docker build -t dockerapi:v0.1 .
docker run --rm -p 8000:8000 -e SECRET_KEY="local-dev-secret" dockerapi:v0.1
```

---

## 2. Docker Compose vs `docker run`

[`docker-compose.yml`](../docker-compose.yml) replaces long `docker run` commands with declarative configuration:

| `docker run` Flag | `docker-compose.yml` Key | Purpose |
| --- | --- | --- |
| `--name dockerapi-student-service` | `container_name` | Consistent container naming |
| `-p 8000:8000` | `ports` | Maps host port `8000` to container `8000` |
| `-e DATABASE_URL=...` | `environment` | Passes runtime config without hardcoding |
| `-v student_data:/app/data` | `volumes` | Persists `students.db` across restarts |
| `--restart unless-stopped` | `restart` | Auto-recovers on daemon restart |

Start and stop the service cleanly:

```bash
docker compose up -d --build
docker compose logs -f api
docker compose down
```

---

## 3. Structured Request Logging

Every request passes through `log_requests` in [`main.py`](../main.py), producing single-line logs ideal for `docker logs -f`:

```text
2026-11-28 12:35:10,412 INFO student-api method=GET path=/health status=200 duration_ms=1.84
2026-11-28 12:35:11,095 INFO student-api method=POST path=/login status=200 duration_ms=48.12
```

Sensitive fields such as plaintext passwords and JWT strings are never written to logs.

---

## 4. Horizontal Scaling with Nginx

Because authentication uses stateless `HS256` JWTs instead of in-memory server sessions, multiple API replicas can handle requests interchangeably.

[`docker-compose.scale.yml`](../docker-compose.scale.yml) pairs `api` replicas with [`nginx.conf`](../nginx.conf):

```bash
docker compose -f docker-compose.scale.yml up -d --build --scale api=2
```

Send traffic through the load balancer on port `8080`:

```bash
for i in {1..10}; do curl -s http://localhost:8080/ | grep -o '"instance":"[^"]*"'; done
```

Each response reports the container hostname (`instance`), showing Nginx splitting incoming requests across the running replicas. Stop the scaled stack with:

```bash
docker compose -f docker-compose.scale.yml down
```

---

## Navigation

- [Back to Main README](../README.md)
- [API Routes Reference](./API_ROUTES.md)
- [CI/CD Pipeline Guide](./CI_CD_GUIDE.md)

Made by **Arnav Daftuar**
