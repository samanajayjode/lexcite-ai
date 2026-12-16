"""Shared authentication helper for LexCite AI TestClient suites (uses real login & CSRF)."""

from __future__ import annotations

import re

from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from app.database import get_session
from app.services.auth_service import AuthService


def authenticate_test_client(
    client: TestClient,
    factory: sessionmaker,
    username: str = "test_admin",
    password: str = "TestPass#2026",
    role: str = "admin",
) -> str:
    """Provision user if needed, sign in via /login with CSRF, set header, and return CSRF token."""
    auth_svc = AuthService()
    with get_session(factory) as db:
        existing = auth_svc.get_user_by_username(db, username)
        if existing is None:
            auth_svc.create_user(
                db=db,
                username=username,
                password=password,
                full_name="Test Suite User",
                role=role,
            )

    login_get = client.get("/login")
    assert login_get.status_code == 200
    csrf_match = re.search(r'name="csrf_token"\s+value="([^"]+)"', login_get.text)
    assert csrf_match is not None
    login_csrf = csrf_match.group(1)

    login_post = client.post(
        "/login",
        data={
            "username": username,
            "password": password,
            "next": "/",
            "csrf_token": login_csrf,
        },
        follow_redirects=False,
    )
    assert login_post.status_code == 303

    home_resp = client.get("/")
    assert home_resp.status_code == 200
    meta_match = re.search(r'<meta\s+name="csrf-token"\s+content="([^"]+)"', home_resp.text)
    assert meta_match is not None
    active_csrf = meta_match.group(1)
    client.headers.update({"X-CSRF-Token": active_csrf})
    return active_csrf
