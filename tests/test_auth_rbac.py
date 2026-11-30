from tests.conftest import login_as


def test_health_endpoint(client):
    res = client.get("/health")
    assert res.status_code == 200
    assert res.get_json()["status"] == "ok"


def test_unauthenticated_redirect(client):
    res = client.get("/")
    assert res.status_code == 302
    assert "/auth/login" in res.headers["Location"]


def test_login_and_logout(client):
    res = login_as(client, "admin@trainerplatform.com", "ChangeMe123!")
    assert res.status_code == 200
    assert b"Operations Dashboard" in res.data

    res = client.post("/auth/logout", follow_redirects=True)
    assert res.status_code == 200
    assert b"Sign in to manage trainers" in res.data


def test_invalid_login_rejected(client):
    res = login_as(client, "admin@trainerplatform.com", "WrongPassword")
    assert b"Invalid email address or password." in res.data


def test_open_redirect_prevented(client):
    res = client.post(
        "/auth/login?next=https://evil.example.com/phish",
        data={"email": "admin@trainerplatform.com", "password": "ChangeMe123!"},
        follow_redirects=False,
    )
    assert res.status_code == 302
    assert "evil.example.com" not in res.headers["Location"]


def test_rbac_trainer_forbidden_on_admin_routes(client):
    login_as(client, "alex.mercer@trainerplatform.com", "Trainer123!")
    assert client.get("/").status_code == 200
    assert client.get("/trainers/").status_code == 403
    assert client.get("/programs/").status_code == 403
    assert client.get("/reports/").status_code == 403
    assert client.get("/auth/users").status_code == 403


def test_rbac_manager_allowed_ops_but_not_user_accounts(client):
    login_as(client, "manager@trainerplatform.com", "Manager123!")
    assert client.get("/trainers/").status_code == 200
    assert client.get("/programs/").status_code == 200
    assert client.get("/reports/").status_code == 200
    assert client.get("/auth/users").status_code == 403
