"""Regresión de la auditoría de seguridad de diciembre de 2026."""

import time
from datetime import datetime, timedelta
from uuid import uuid4

import pytest

from ...core.config import Settings, settings
from ...core.security import get_password_hash
from ...domain.entities.ctf import CTF, CTFCategory, CTFLevel
from ...infrastructure.persistence.models import AuthSessionModel, UserModel

API = "/api/v1"
MAIL = "sesion@example.com"
PASS = "Test1234!"


@pytest.fixture
def admin(db):
    user = UserModel(
        id=str(uuid4()), email=MAIL, username="sesion",
        hashed_password=get_password_hash(PASS), is_active=True, is_admin=True,
    )
    db.add(user)
    db.commit()
    return user


def _login(client):
    res = client.post(
        f"{API}/auth/login",
        json={"email": MAIL, "password": PASS, "token_in_body": True},
    )
    assert res.status_code == 200, res.text
    client.cookies.clear()
    body = res.json()
    return body["access_token"], body["refresh_token"]


def _me(client, access):
    return client.get(
        f"{API}/auth/me", headers={"Authorization": f"Bearer {access}"}
    ).status_code


def _refresh(client, token):
    res = client.post(
        f"{API}/auth/refresh", json={"refresh_token": token, "token_in_body": True}
    )
    client.cookies.clear()
    return res


class TestRateLimit:
    def test_changing_user_agent_does_not_reset_login_limit(self, client):
        codes = [
            client.post(
                f"{API}/auth/login",
                json={"email": MAIL, "password": "incorrecta"},
                headers={"User-Agent": f"nav-{i}"},
            ).status_code
            for i in range(12)
        ]
        assert codes == [401] * 10 + [429] * 2

    def test_forged_forwarded_headers_are_ignored(self, client):
        codes = [
            client.post(
                f"{API}/auth/login",
                json={"email": MAIL, "password": "incorrecta"},
                headers={"X-Forwarded-For": f"9.9.9.{i}", "CF-Connecting-IP": f"9.9.9.{i}"},
            ).status_code
            for i in range(11)
        ]
        assert codes[-1] == 429

    def test_trusted_header_separates_visitors(self, client, monkeypatch):
        monkeypatch.setattr(settings, "CLIENT_IP_HEADER", "CF-Connecting-IP")

        def attempt(ip):
            return client.post(
                f"{API}/auth/login",
                json={"email": MAIL, "password": "incorrecta"},
                headers={"CF-Connecting-IP": ip},
            ).status_code

        assert [attempt("203.0.113.1") for _ in range(11)][-1] == 429
        assert attempt("203.0.113.2") == 401
        # Mismo cliente IPv6 rotando dentro de su /64
        assert [attempt(f"2001:db8::{i:x}") for i in range(1, 12)][-1] == 429

    def test_general_limit(self, client):
        codes = [client.get(f"{API}/portfolio/roles").status_code for _ in range(301)]
        assert codes[299] == 200
        assert codes[300] == 429
        assert client.get(f"{API}/health").status_code != 429


class TestBody:
    def test_large_body_is_rejected(self, client):
        res = client.post(f"{API}/contact", content=b"0" * (2 * 1024 * 1024))
        assert res.status_code == 413

    def test_large_chunked_body_is_rejected(self, client):
        def chunks():
            for _ in range(40):
                yield b"0" * 65536

        res = client.post(
            f"{API}/contact", content=chunks(),
            headers={"Content-Type": "application/json"},
        )
        assert res.status_code == 413

    def test_large_upload_needs_session(self, client, admin_headers):
        big = {"file": ("a.txt", b"a" * (2 * 1024 * 1024))}
        url = f"{API}/attachments/upload"
        assert client.post(url, files=big).status_code == 413
        assert client.post(url, files=big, headers=admin_headers).status_code == 201

    def test_validation_error_does_not_echo_input(self, client):
        res = client.post(f"{API}/contact", json={"name": "x", "message": "SECRETO"})
        assert res.status_code == 422
        assert "SECRETO" not in res.text
        assert all(set(e) == {"type", "loc", "msg"} for e in res.json()["detail"])

    def test_errors_keep_cors_headers(self, client):
        origin = settings.CORS_ORIGINS[0]
        res = client.post(
            f"{API}/contact", content=b"0" * (2 * 1024 * 1024), headers={"Origin": origin}
        )
        assert res.status_code == 413
        assert res.headers["access-control-allow-origin"] == origin

    def test_non_ascii_csrf_is_403(self, client):
        res = client.post(
            f"{API}/contact", json={},
            headers=[("Cookie", "csrf_token=abc"), ("X-CSRF-Token", b"\xe9\xe9")],
        )
        assert res.status_code == 403


class TestSessions:
    def test_logout_revokes_both_tokens(self, client, admin):
        access, refresh = _login(client)
        assert _me(client, access) == 200
        client.post(f"{API}/auth/logout", headers={"Authorization": f"Bearer {access}"})
        assert _me(client, access) == 401
        assert _refresh(client, refresh).status_code == 401

    def test_logout_only_closes_that_session(self, client, admin):
        first, _ = _login(client)
        second, _ = _login(client)
        client.post(f"{API}/auth/logout", headers={"Authorization": f"Bearer {first}"})
        assert _me(client, second) == 200

    def test_reused_refresh_closes_the_session(self, client, admin, db):
        _, stolen = _login(client)
        renewed = _refresh(client, stolen).json()
        db.query(AuthSessionModel).update(
            {"rotated_at": datetime.utcnow() - timedelta(minutes=5)}
        )
        db.commit()
        assert _refresh(client, stolen).status_code == 401
        assert _me(client, renewed["access_token"]) == 401
        assert _refresh(client, renewed["refresh_token"]).status_code == 401

    def test_two_tabs_refreshing_at_once_keep_working(self, client, admin):
        _, refresh = _login(client)
        one, two = _refresh(client, refresh), _refresh(client, refresh)
        assert (one.status_code, two.status_code) == (200, 200)
        assert _refresh(client, two.json()["refresh_token"]).status_code == 200

    def test_token_without_session_is_rejected(self, client, admin):
        import jwt

        token = jwt.encode(
            {"sub": admin.id, "type": "access",
             "exp": datetime.utcnow() + timedelta(minutes=5)},
            settings.SECRET_KEY, algorithm="HS256",
        )
        assert _me(client, token) == 401


class TestFlagsAndLinks:
    def test_slow_pattern_is_cut(self):
        ctf = CTF(title="t", level=CTFLevel.EASY, category=CTFCategory.MISC, platform="x")
        ctf.set_flag(r"flag\{(a+)+\}$", is_regex=True)
        start = time.perf_counter()
        assert ctf.verify_flag("flag{" + "a" * 200 + "!}") is False
        assert time.perf_counter() - start < 1

    def test_pattern_flag_works_end_to_end(self, client, admin_headers):
        created = client.post(
            f"{API}/ctfs", headers=admin_headers,
            json={"title": "Patron", "level": "easy", "category": "misc",
                  "platform": "x", "description": "d", "points": 5,
                  "flag": r"flag\{[a-z]{3}\}", "is_flag_regex": True},
        )
        url = f"{API}/ctfs/{created.json()['id']}/submit"
        assert client.post(url, json={"flag": "flag{abc}"}).json()["is_correct"] is True
        bad = client.post(url, json={"flag": "flag{abc}basura}"}).json()
        assert bad["is_correct"] is False

    @pytest.mark.parametrize(
        "link", ["javascript:alert(1)", " JaVaScRiPt:alert(1)", "data:text/html,x", "//x"]
    )
    def test_project_rejects_dangerous_links(self, client, admin_headers, link):
        res = client.post(
            f"{API}/projects", headers=admin_headers,
            json={"title": "Proyecto", "description": "descripcion larga",
                  "github_url": link},
        )
        assert res.status_code == 422

    def test_profile_rejects_dangerous_links(self, client, admin_headers):
        profile = client.get(f"{API}/portfolio/profile").json()
        url = f"{API}/portfolio/profile"
        assert client.put(url, headers=admin_headers, json=profile).status_code == 200
        profile["social_links"]["github"] = "java\tscript:alert(1)"
        assert client.put(url, headers=admin_headers, json=profile).status_code == 422


def test_weak_secret_key_does_not_start():
    with pytest.raises(ValueError, match="SECRET_KEY"):
        Settings(SECRET_KEY="corta", DEBUG=False)
    assert Settings(SECRET_KEY="k" * 32, DEBUG=False)
