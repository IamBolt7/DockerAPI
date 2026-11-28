# Automated Testing and CI/CD Pipeline

Navigation: [Main README](../README.md) · [API Routes](./API_ROUTES.md) · [Docker and Scaling](./DOCKER_AND_SCALING.md) · [Live Portal](https://iambolt7.github.io/DockerAPI/#doc=docs/CI_CD_GUIDE.md)

Every push or pull request targeting `main` runs the automated route test suite both directly against Uvicorn and inside a freshly built Docker container before publishing container images.

---

## 1. Automated Route Suite (`automationTesting.py`)

[`automationTesting.py`](../automationTesting.py) uses `pytest` and `requests` with unique per-run emails so tests remain repeatable against fresh or persistent databases.

### Coverage Matrix

| Test Function | Routes Verified | Checks Performed |
| --- | --- | --- |
| `test_root_endpoint` | `GET /` | Service metadata and endpoint directory |
| `test_health_endpoint` | `GET /health` | Healthy status and SQLite connection check |
| `test_register_and_duplicate_conflict` | `POST /register` | `201` creation, password omitted from JSON, `409` duplicate email |
| `test_create_student_alias_route` | `POST /students` | Alias registration route works identically |
| `test_login_valid_and_invalid` | `POST /login` | `401` on bad password, valid Bearer JWT issued on success |
| `test_me_and_protected_routes` | `GET /me`, `GET /protected` | `401` without token, `200` with Bearer JWT |
| `test_list_and_get_students` | `GET /students`, `GET /students/{id}` | Listing, `?branch=` filtering, and `404` on unknown ID |
| `test_update_student_authorization_and_success` | `PUT /students/{id}` | `401` unauthenticated, `403` cross-user edit, `200` self-update |
| `test_delete_student_authorization_and_cleanup` | `DELETE /students/{id}` | `401` unauthenticated, `403` cross-user delete, `200` self-delete, `404` follow-up |

---

## 2. GitHub Actions Workflow (`.github/workflows/docker-ci-cd.yml`)

Pipeline execution order on every `push` to `main`:

```text
Git Push to main
      │
      ▼
1. Checkout code and install Python 3.12 dependencies
      │
      ▼
2. Boot uvicorn locally -> wait for /health -> run automationTesting.py
      │
      ▼
3. Build Docker image -> run container on :8001 -> re-run automationTesting.py
      │
      ▼
4. Push tested image to GitHub Container Registry (ghcr.io)
      │
      ▼
5. If DOCKERUSERNAME and DOCKERTOKEN secrets exist -> push to Docker Hub
```

---

## 3. Enabling Docker Hub Push

GitHub Container Registry (`ghcr.io/iambolt7/dockerapi`) authenticates automatically using `GITHUB_TOKEN`. To also publish to Docker Hub on every `main` push:

1. Open `https://hub.docker.com/` and create an access token under Account Settings -> Security -> Access Tokens.
2. Open `https://github.com/IamBolt7/DockerAPI/settings/secrets/actions`.
3. Add two repository secrets:
   - `DOCKERUSERNAME`: your Docker Hub username
   - `DOCKERTOKEN`: your Docker Hub access token
4. Push a commit to `main` and watch the `Actions` tab publish both `ghcr.io` and Docker Hub tags (`v0.1` and `latest`).

---

## Navigation

- [Back to Main README](../README.md)
- [API Routes Reference](./API_ROUTES.md)
- [Docker and Scaling Guide](./DOCKER_AND_SCALING.md)

Made by **Arnav Daftuar**
