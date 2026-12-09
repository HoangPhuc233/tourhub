from tests.conftest import login, make_user


def test_register_then_login_and_me(client):
    response = client.post(
        "/auth/register",
        json={"email": "An@Example.com", "password": "matkhau123", "full_name": "An"},
    )
    assert response.status_code == 201
    body = response.json()
    assert body["email"] == "an@example.com"
    assert body["role"] == "customer"
    assert "password_hash" not in body

    headers = login(client, "an@example.com")
    me = client.get("/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["full_name"] == "An"


def test_register_duplicate_email_conflict(client, db):
    make_user(db, "an@example.com")
    response = client.post(
        "/auth/register",
        json={"email": "an@example.com", "password": "matkhau123", "full_name": "An"},
    )
    assert response.status_code == 409


def test_register_rejects_short_password(client):
    response = client.post(
        "/auth/register", json={"email": "b@example.com", "password": "123", "full_name": "B"}
    )
    assert response.status_code == 422


def test_password_is_hashed(client, db):
    make_user(db, "c@example.com", password="matkhau123")
    from app.models import User

    user = db.query(User).filter_by(email="c@example.com").one()
    assert user.password_hash != "matkhau123"
    assert user.password_hash.startswith("$2")


def test_login_wrong_password(client, db):
    make_user(db, "d@example.com")
    response = client.post("/auth/login", data={"username": "d@example.com", "password": "sai"})
    assert response.status_code == 401


def test_login_sql_injection_attempt_fails(client, db):
    """Lỗi của user/login.php cũ: nối chuỗi username vào SQL."""
    make_user(db, "e@example.com")
    response = client.post(
        "/auth/login", data={"username": "' OR '1'='1", "password": "' OR '1'='1"}
    )
    assert response.status_code == 401


def test_me_requires_token(client):
    assert client.get("/auth/me").status_code == 401
    bad = client.get("/auth/me", headers={"Authorization": "Bearer khong-hop-le"})
    assert bad.status_code == 401


def test_inactive_user_cannot_login(client, db):
    user = make_user(db, "f@example.com")
    user.is_active = False
    db.commit()
    response = client.post(
        "/auth/login", data={"username": "f@example.com", "password": "matkhau123"}
    )
    assert response.status_code == 403


def test_admin_endpoint_blocks_customer(client, db):
    make_user(db, "g@example.com")
    response = client.get("/admin/users", headers=login(client, "g@example.com"))
    assert response.status_code == 403


def test_admin_endpoint_allows_admin(client, db):
    make_user(db, "admin@example.com", role="admin")
    response = client.get("/admin/users", headers=login(client, "admin@example.com"))
    assert response.status_code == 200
    assert [u["email"] for u in response.json()] == ["admin@example.com"]
