def test_login_rejects_unknown_user(client):
    response = client.post(
        "/auth/login",
        json={"username": "nobody", "password": "wrongpass99"},
    )
    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid username or password"


def test_forget_password_does_not_enumerate(client):
    response = client.post(
        "/auth/forget-password",
        json={"email": "missing@example.com"},
    )
    assert response.status_code == 200
    assert "reset_token" not in response.json()


def test_profile_never_exposes_password(client, auth_headers):
    username = auth_headers["username"]
    headers = {"Authorization": auth_headers["Authorization"]}
    response = client.get(f"/users/{username}", headers=headers)
    assert response.status_code == 200
    body = response.json()
    assert "password" not in body
    assert body["username"] == username


def test_verify_email_after_otp(client, auth_headers):
    headers = {"Authorization": auth_headers["Authorization"]}
    send = client.post("/auth/verify-email/send", headers=headers)
    assert send.status_code == 200
    otp = send.json().get("otp")
    assert otp
    confirm = client.post(
        "/auth/verify-email/confirm",
        headers=headers,
        json={"verification_code": otp},
    )
    assert confirm.status_code == 200
