# API Routes Reference

Navigation: [Main README](../README.md) · [Docker and Scaling](./DOCKER_AND_SCALING.md) · [CI/CD Pipeline](./CI_CD_GUIDE.md) · [Live Portal](https://iambolt7.github.io/DockerAPI/#doc=docs/API_ROUTES.md)

This document lists every HTTP endpoint exposed by [`main.py`](../main.py), its authorization requirements, expected status codes, and working `curl` examples.

---

## Endpoint Directory

| Method | Endpoint | Auth | Success Status | Error Codes |
| --- | --- | --- | --- | --- |
| `GET` | `/` | Public | `200 OK` | — |
| `GET` | `/health` | Public | `200 OK` | `503 Service Unavailable` |
| `POST` | `/register` | Public | `201 Created` | `409 Conflict`, `422 Unprocessable Entity` |
| `POST` | `/students` | Public | `201 Created` | `409 Conflict`, `422 Unprocessable Entity` |
| `POST` | `/login` | Public | `200 OK` | `401 Unauthorized` |
| `GET` | `/me` | Bearer JWT | `200 OK` | `401 Unauthorized` |
| `GET` | `/protected` | Bearer JWT | `200 OK` | `401 Unauthorized` |
| `GET` | `/students` | Public | `200 OK` | — |
| `GET` | `/students/{student_id}` | Public | `200 OK` | `404 Not Found` |
| `PUT` | `/students/{student_id}` | Bearer JWT | `200 OK` | `401 Unauthorized`, `403 Forbidden`, `404 Not Found` |
| `DELETE` | `/students/{student_id}` | Bearer JWT | `200 OK` | `401 Unauthorized`, `403 Forbidden`, `404 Not Found` |

---

## 1. Service and Health Endpoints

### `GET /`

Returns application metadata, environment mode, container hostname (`instance`), and an endpoint map.

```bash
curl http://localhost:8000/
```

### `GET /health`

Executes `SELECT 1` against SQLite via `check_db_connection()` in [`database.py`](../database.py). Docker and load balancers use this endpoint to confirm the container is ready to receive traffic.

```bash
curl http://localhost:8000/health
```

Sample response:

```json
{
  "status": "healthy",
  "database": "connected",
  "instance": "dockerapi-student-service",
  "timestamp": "2026-11-28T07:00:00.000000+00:00"
}
```

---

## 2. Registration and Authentication

### `POST /register` (and `POST /students`)

Creates a new student account, hashes the password using `bcrypt`, and returns the public student record without `hashed_password`. Duplicate emails return `409 Conflict`.

```bash
curl -X POST http://localhost:8000/register \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Riya Mehta",
    "email": "riya@upes.ac.in",
    "branch": "CSE",
    "year": 3,
    "password": "StrongPassword123"
  }'
```

### `POST /login`

Validates email and password and issues a signed `HS256` JWT expiring in `ACCESS_TOKEN_EXPIRE_MINUTES` (default 30 minutes).

```bash
curl -X POST http://localhost:8000/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "riya@upes.ac.in",
    "password": "StrongPassword123"
  }'
```

### `GET /me` and `GET /protected`

Pass the token received from `/login` in the `Authorization` header:

```bash
curl http://localhost:8000/me \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"

curl http://localhost:8000/protected \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

---

## 3. Student Directory and Ownership Rules

### `GET /students`

Lists registered students ordered by `id`. Supports query filtering:

```bash
curl "http://localhost:8000/students?branch=CSE&limit=20&offset=0"
```

### `GET /students/{student_id}`

Returns a single student by ID, or `404 Not Found` if missing.

```bash
curl http://localhost:8000/students/1
```

### `PUT /students/{student_id}`

Updates `name`, `branch`, or `year`. Only the owner of that student ID or an `admin` account is permitted (`403 Forbidden` otherwise).

```bash
curl -X PUT http://localhost:8000/students/3 \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"name": "Riya M.", "year": 4}'
```

### `DELETE /students/{student_id}`

Deletes the student record. Protected by the same ownership rule (`403 Forbidden` if a student attempts to delete another student's record).

```bash
curl -X DELETE http://localhost:8000/students/3 \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

---

## Navigation

- [Back to Main README](../README.md)
- [Docker and Scaling Guide](./DOCKER_AND_SCALING.md)
- [CI/CD Pipeline Guide](./CI_CD_GUIDE.md)

Made by **Arnav Daftuar**
