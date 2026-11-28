from tests.conftest import register_and_login


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_register_login_me(client):
    headers = register_and_login(client)
    r = client.get("/api/v1/users/me", headers=headers)
    assert r.status_code == 200
    assert r.json()["username"] == "tester"


def test_login_with_email(client):
    register_and_login(client)
    r = client.post("/api/v1/auth/login", data={"username": "TESTER@example.com", "password": "password123"})
    assert r.status_code == 200


def test_duplicate_register(client):
    register_and_login(client)
    r = client.post(
        "/api/v1/auth/register",
        json={"email": "tester@example.com", "username": "other", "password": "password123"},
    )
    assert r.status_code == 409


def test_wrong_password(client):
    register_and_login(client)
    r = client.post("/api/v1/auth/login", data={"username": "tester", "password": "wrong-pass"})
    assert r.status_code == 401


def test_me_requires_auth(client):
    assert client.get("/api/v1/users/me").status_code == 401
    bad = {"Authorization": "Bearer not-a-token"}
    assert client.get("/api/v1/users/me", headers=bad).status_code == 401


def test_password_validation(client):
    r = client.post(
        "/api/v1/auth/register",
        json={"email": "a@example.com", "username": "abc", "password": "short"},
    )
    assert r.status_code == 422
