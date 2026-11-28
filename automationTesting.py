"""Automated API route verification suite for DockerAPI."""

import os
import sys
import time
import uuid

import pytest
import requests

BASE_URL = os.getenv("BASE_URL", "http://127.0.0.1:8000").rstrip("/")
TIMEOUT = 10


def wait_for_server(timeout_seconds: int = 20) -> None:
    """Wait until the /health endpoint responds with HTTP 200."""
    deadline = time.time() + timeout_seconds
    last_error = None
    while time.time() < deadline:
        try:
            response = requests.get(f"{BASE_URL}/health", timeout=2)
            if response.status_code == 200:
                return
        except requests.RequestException as exc:
            last_error = exc
        time.sleep(0.5)
    raise RuntimeError(f"API server at {BASE_URL} did not become ready: {last_error}")


@pytest.fixture(scope="module")
def api_state():
    """Verify server readiness and provide isolated state across route tests."""
    wait_for_server()
    run_id = uuid.uuid4().hex[:8]
    state = {
        "run_id": run_id,
        "student_a": {
            "name": "Test Student Alpha",
            "email": f"alpha.{run_id}@upes.ac.in",
            "branch": "CSE",
            "year": 3,
            "password": "AlphaPassword123!",
        },
        "student_b": {
            "name": "Test Student Beta",
            "email": f"beta.{run_id}@upes.ac.in",
            "branch": "Cloud Computing",
            "year": 2,
            "password": "BetaPassword123!",
        },
    }
    yield state

    # Clean up student_b if still present
    student_b_id = state.get("student_b_id")
    token_b = state.get("token_b")
    if student_b_id and token_b:
        requests.delete(
            f"{BASE_URL}/students/{student_b_id}",
            headers={"Authorization": f"Bearer {token_b}"},
            timeout=TIMEOUT,
        )


def test_root_endpoint(api_state):
    """GET / should return service metadata and endpoint routing map."""
    response = requests.get(f"{BASE_URL}/", timeout=TIMEOUT)
    assert response.status_code == 200
    body = response.json()
    assert body["application"] == "Student Management API"
    assert body["framework"] == "FastAPI"
    assert body["status"] == "running"
    assert "endpoints" in body


def test_health_endpoint(api_state):
    """GET /health should confirm application and database readiness."""
    response = requests.get(f"{BASE_URL}/health", timeout=TIMEOUT)
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "healthy"
    assert body["database"] == "connected"


def test_register_and_duplicate_conflict(api_state):
    """POST /register should create a student and reject duplicate email."""
    create_resp = requests.post(
        f"{BASE_URL}/register",
        json=api_state["student_a"],
        timeout=TIMEOUT,
    )
    assert create_resp.status_code == 201, create_resp.text
    created = create_resp.json()
    assert created["email"] == api_state["student_a"]["email"]
    assert "hashed_password" not in created
    api_state["student_a_id"] = created["id"]

    duplicate_resp = requests.post(
        f"{BASE_URL}/register",
        json=api_state["student_a"],
        timeout=TIMEOUT,
    )
    assert duplicate_resp.status_code == 409


def test_create_student_alias_route(api_state):
    """POST /students should function as a valid registration alias."""
    response = requests.post(
        f"{BASE_URL}/students",
        json=api_state["student_b"],
        timeout=TIMEOUT,
    )
    assert response.status_code == 201, response.text
    created = response.json()
    assert created["email"] == api_state["student_b"]["email"]
    api_state["student_b_id"] = created["id"]


def test_login_valid_and_invalid(api_state):
    """POST /login should return a JWT on valid credentials and 401 otherwise."""
    bad_resp = requests.post(
        f"{BASE_URL}/login",
        json={
            "email": api_state["student_a"]["email"],
            "password": "WrongPassword999",
        },
        timeout=TIMEOUT,
    )
    assert bad_resp.status_code == 401

    login_a = requests.post(
        f"{BASE_URL}/login",
        json={
            "email": api_state["student_a"]["email"],
            "password": api_state["student_a"]["password"],
        },
        timeout=TIMEOUT,
    )
    assert login_a.status_code == 200, login_a.text
    token_payload_a = login_a.json()
    assert token_payload_a["token_type"] == "bearer"
    assert token_payload_a["access_token"]
    api_state["token_a"] = token_payload_a["access_token"]

    login_b = requests.post(
        f"{BASE_URL}/login",
        json={
            "email": api_state["student_b"]["email"],
            "password": api_state["student_b"]["password"],
        },
        timeout=TIMEOUT,
    )
    assert login_b.status_code == 200, login_b.text
    api_state["token_b"] = login_b.json()["access_token"]


def test_me_and_protected_routes(api_state):
    """GET /me and GET /protected should require and validate Bearer JWTs."""
    assert requests.get(f"{BASE_URL}/me", timeout=TIMEOUT).status_code == 401
    assert requests.get(f"{BASE_URL}/protected", timeout=TIMEOUT).status_code == 401

    headers = {"Authorization": f"Bearer {api_state['token_a']}"}

    me_resp = requests.get(f"{BASE_URL}/me", headers=headers, timeout=TIMEOUT)
    assert me_resp.status_code == 200, me_resp.text
    assert me_resp.json()["email"] == api_state["student_a"]["email"]

    protected_resp = requests.get(
        f"{BASE_URL}/protected",
        headers=headers,
        timeout=TIMEOUT,
    )
    assert protected_resp.status_code == 200, protected_resp.text
    assert protected_resp.json()["user_id"] == api_state["student_a_id"]


def test_list_and_get_students(api_state):
    """GET /students and GET /students/{id} should return and filter records."""
    list_resp = requests.get(f"{BASE_URL}/students", timeout=TIMEOUT)
    assert list_resp.status_code == 200
    students = list_resp.json()
    ids = {item["id"] for item in students}
    assert api_state["student_a_id"] in ids
    assert api_state["student_b_id"] in ids

    filtered_resp = requests.get(
        f"{BASE_URL}/students",
        params={"branch": "Cloud Computing"},
        timeout=TIMEOUT,
    )
    assert filtered_resp.status_code == 200
    filtered_ids = {item["id"] for item in filtered_resp.json()}
    assert api_state["student_b_id"] in filtered_ids

    single_resp = requests.get(
        f"{BASE_URL}/students/{api_state['student_a_id']}",
        timeout=TIMEOUT,
    )
    assert single_resp.status_code == 200
    assert single_resp.json()["email"] == api_state["student_a"]["email"]

    missing_resp = requests.get(f"{BASE_URL}/students/9999999", timeout=TIMEOUT)
    assert missing_resp.status_code == 404


def test_update_student_authorization_and_success(api_state):
    """PUT /students/{id} should enforce ownership and update permitted fields."""
    student_a_id = api_state["student_a_id"]
    student_b_id = api_state["student_b_id"]
    headers_a = {"Authorization": f"Bearer {api_state['token_a']}"}

    unauth_resp = requests.put(
        f"{BASE_URL}/students/{student_a_id}",
        json={"name": "Unauthorized Edit"},
        timeout=TIMEOUT,
    )
    assert unauth_resp.status_code == 401

    forbidden_resp = requests.put(
        f"{BASE_URL}/students/{student_b_id}",
        headers=headers_a,
        json={"name": "Cross User Edit"},
        timeout=TIMEOUT,
    )
    assert forbidden_resp.status_code == 403

    update_resp = requests.put(
        f"{BASE_URL}/students/{student_a_id}",
        headers=headers_a,
        json={"name": "Updated Student Alpha", "year": 4},
        timeout=TIMEOUT,
    )
    assert update_resp.status_code == 200, update_resp.text
    updated = update_resp.json()
    assert updated["name"] == "Updated Student Alpha"
    assert updated["year"] == 4


def test_delete_student_authorization_and_cleanup(api_state):
    """DELETE /students/{id} should enforce ownership and remove the record."""
    student_a_id = api_state["student_a_id"]
    student_b_id = api_state["student_b_id"]
    headers_a = {"Authorization": f"Bearer {api_state['token_a']}"}

    unauth_resp = requests.delete(
        f"{BASE_URL}/students/{student_a_id}",
        timeout=TIMEOUT,
    )
    assert unauth_resp.status_code == 401

    forbidden_resp = requests.delete(
        f"{BASE_URL}/students/{student_b_id}",
        headers=headers_a,
        timeout=TIMEOUT,
    )
    assert forbidden_resp.status_code == 403

    delete_resp = requests.delete(
        f"{BASE_URL}/students/{student_a_id}",
        headers=headers_a,
        timeout=TIMEOUT,
    )
    assert delete_resp.status_code == 200, delete_resp.text
    assert delete_resp.json()["deleted_id"] == student_a_id

    verify_gone = requests.get(
        f"{BASE_URL}/students/{student_a_id}",
        timeout=TIMEOUT,
    )
    assert verify_gone.status_code == 404


if __name__ == "__main__":
    sys.exit(pytest.main(["-v", __file__]))
