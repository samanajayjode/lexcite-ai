"""Authentication, password hashing (scrypt), signed session cookies, and CSRF protection."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import re
import secrets
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import quote

from fastapi import HTTPException, Request, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import settings
from app.models import User


_USERNAME_RE = re.compile(r"^[a-z0-9][a-z0-9_.-]{2,63}$")
_VALID_ROLES = {"admin", "associate"}
_SCRYPT_N = 16384
_SCRYPT_R = 8
_SCRYPT_P = 1
_SCRYPT_DKLEN = 32
_FALLBACK_RUNTIME_KEY: bytes | None = None


class AuthRedirectException(Exception):
    """Raised when an unauthenticated browser request hits a protected HTML route."""

    def __init__(self, location: str) -> None:
        self.location = location
        super().__init__(location)


class AuthValidationError(ValueError):
    """Raised for invalid usernames, weak passwords, or disallowed auth inputs."""


def _b64u_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64u_decode(encoded: str) -> bytes:
    padding = "=" * (-len(encoded) % 4)
    return base64.urlsafe_b64decode(encoded + padding)


def _get_signing_key() -> bytes:
    """Return signing key from SECRET_KEY or a non-hardcoded local runtime key file."""
    global _FALLBACK_RUNTIME_KEY
    configured = (settings.secret_key or os.getenv("SECRET_KEY", "")).strip()
    if configured:
        return hashlib.sha256(configured.encode("utf-8")).digest()

    if _FALLBACK_RUNTIME_KEY is not None:
        return _FALLBACK_RUNTIME_KEY

    secret_file = Path(settings.processed_data_dir) / ".session_secret"
    try:
        secret_file.parent.mkdir(parents=True, exist_ok=True)
        if secret_file.exists():
            raw = secret_file.read_text(encoding="utf-8").strip()
            if len(raw) >= 32:
                _FALLBACK_RUNTIME_KEY = hashlib.sha256(raw.encode("utf-8")).digest()
                return _FALLBACK_RUNTIME_KEY
        generated = secrets.token_urlsafe(48)
        secret_file.write_text(generated, encoding="utf-8")
        try:
            os.chmod(secret_file, 0o600)
        except OSError:
            pass
        _FALLBACK_RUNTIME_KEY = hashlib.sha256(generated.encode("utf-8")).digest()
        return _FALLBACK_RUNTIME_KEY
    except OSError:
        _FALLBACK_RUNTIME_KEY = secrets.token_bytes(32)
        return _FALLBACK_RUNTIME_KEY


def normalize_username(raw_username: str) -> str:
    """Normalize and validate an account username."""
    cleaned = raw_username.strip().lower()
    if not _USERNAME_RE.fullmatch(cleaned):
        raise AuthValidationError(
            "Username must be 3-64 characters using lowercase letters, digits, '.', '_' or '-'."
        )
    return cleaned


def validate_password_policy(raw_password: str) -> str:
    """Enforce baseline password requirements without silently truncating."""
    if not isinstance(raw_password, str) or not raw_password.strip():
        raise AuthValidationError("Password cannot be empty.")
    if len(raw_password) < 8:
        raise AuthValidationError("Password must be at least 8 characters long.")
    if len(raw_password) > 128:
        raise AuthValidationError("Password cannot exceed 128 characters.")
    return raw_password


def hash_password(password: str) -> str:
    """Hash a password with a fresh 16-byte salt using stdlib hashlib.scrypt."""
    salt = os.urandom(16)
    derived = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=_SCRYPT_N,
        r=_SCRYPT_R,
        p=_SCRYPT_P,
        dklen=_SCRYPT_DKLEN,
    )
    return f"scrypt${_SCRYPT_N}${_SCRYPT_R}${_SCRYPT_P}${_b64u_encode(salt)}${_b64u_encode(derived)}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify a password against a stored salted scrypt hash in constant time."""
    if not password or not stored_hash or len(password) > 256:
        return False
    parts = stored_hash.split("$")
    if len(parts) != 6 or parts[0] != "scrypt":
        return False
    try:
        n = int(parts[1])
        r = int(parts[2])
        p = int(parts[3])
        salt = _b64u_decode(parts[4])
        expected = _b64u_decode(parts[5])
    except Exception:
        return False

    if n < 1024 or r < 1 or p < 1 or not salt or not expected:
        return False
    derived = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=n,
        r=r,
        p=p,
        dklen=len(expected),
    )
    return hmac.compare_digest(derived, expected)


def create_signed_session_token(user: User, ttl_seconds: int | None = None) -> tuple[str, str]:
    """Create (signed_session_cookie_value, session_nonce) for an authenticated user."""
    lifetime = ttl_seconds or settings.session_max_age_seconds
    now = int(time.time())
    sid = secrets.token_hex(16)
    payload = {
        "uid": int(user.id),
        "un": user.username,
        "role": user.role,
        "sid": sid,
        "iat": now,
        "exp": now + int(lifetime),
    }
    encoded = _b64u_encode(json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8"))
    sig = hmac.new(_get_signing_key(), encoded.encode("ascii"), hashlib.sha256).digest()
    return f"{encoded}.{_b64u_encode(sig)}", sid


def verify_signed_session_token(token: str | None) -> dict[str, Any] | None:
    """Verify HMAC signature and expiry on a session cookie; return payload or None."""
    if not token or "." not in token:
        return None
    parts = token.split(".", 1)
    if len(parts) != 2:
        return None
    encoded, sig_b64 = parts
    try:
        expected_sig = hmac.new(_get_signing_key(), encoded.encode("ascii"), hashlib.sha256).digest()
        provided_sig = _b64u_decode(sig_b64)
        if not hmac.compare_digest(expected_sig, provided_sig):
            return None
        payload = json.loads(_b64u_decode(encoded).decode("utf-8"))
    except Exception:
        return None

    if not isinstance(payload, dict):
        return None
    exp = payload.get("exp")
    uid = payload.get("uid")
    sid = payload.get("sid")
    if not isinstance(exp, int) or not isinstance(uid, int) or not isinstance(sid, str) or not sid:
        return None
    if int(time.time()) >= exp:
        return None
    return payload


def generate_csrf_token(binding_id: str) -> str:
    """Compute deterministic HMAC CSRF token bound to the caller's session or login nonce."""
    msg = f"csrf:{binding_id}".encode("utf-8")
    digest = hmac.new(_get_signing_key(), msg, hashlib.sha256).digest()
    return _b64u_encode(digest)


def verify_csrf_token(submitted_token: str | None, binding_id: str | None) -> bool:
    """Constant-time validation of a submitted CSRF token against the active session/nonce."""
    if not submitted_token or not binding_id:
        return False
    expected = generate_csrf_token(binding_id)
    return hmac.compare_digest(submitted_token.strip(), expected)


def sanitize_next_path(next_path: str | None) -> str:
    """Allow strictly local relative paths for post-login redirect (prevents open redirects)."""
    if not next_path:
        return "/"
    cleaned = next_path.strip()
    if not cleaned.startswith("/") or cleaned.startswith("//") or "\\" in cleaned:
        return "/"
    path_only = cleaned.split("?", 1)[0].split("#", 1)[0]
    if ":" in path_only:
        return "/"
    if path_only in {"/login", "/logout"}:
        return "/"
    return cleaned


def should_use_secure_cookie(request: Request) -> bool:
    """Return True when cookies should carry the Secure attribute."""
    mode = settings.session_cookie_secure
    if mode == "true":
        return True
    if mode == "false":
        return False
    forwarded = request.headers.get("x-forwarded-proto", "").split(",")[0].strip().lower()
    if forwarded == "https":
        return True
    return request.url.scheme.lower() == "https"


class AuthService:
    """Database operations and policy helpers for user authentication."""

    def count_users(self, db: Session) -> int:
        """Return total number of configured user accounts."""
        return int(db.scalar(select(func.count(User.id))) or 0)

    def get_user_by_username(self, db: Session, username: str) -> User | None:
        """Look up a user case-insensitively."""
        try:
            norm = normalize_username(username)
        except AuthValidationError:
            return None
        return db.scalar(select(User).where(User.username == norm))

    def create_user(
        self,
        db: Session,
        username: str,
        password: str,
        full_name: str = "",
        role: str = "associate",
        is_active: bool = True,
    ) -> User:
        """Create a new user with validated credentials and scrypt-hashed password."""
        norm_username = normalize_username(username)
        valid_password = validate_password_policy(password)
        norm_role = role.strip().lower()
        if norm_role not in _VALID_ROLES:
            raise AuthValidationError(f"Role must be one of: {', '.join(sorted(_VALID_ROLES))}.")

        existing = db.scalar(select(User).where(User.username == norm_username))
        if existing is not None:
            raise AuthValidationError(f"User '{norm_username}' already exists.")

        user = User(
            username=norm_username,
            full_name=" ".join(full_name.split()).strip()[:128],
            role=norm_role,
            password_hash=hash_password(valid_password),
            is_active=is_active,
        )
        db.add(user)
        db.flush()
        return user

    def set_password(self, db: Session, user: User, new_password: str) -> User:
        """Rotate an existing user's password hash cleanly."""
        valid_password = validate_password_policy(new_password)
        user.password_hash = hash_password(valid_password)
        db.flush()
        return user

    def authenticate_user(self, db: Session, username: str, password: str) -> User | None:
        """Validate username and password; return active User or None without leaking why."""
        if not username or not password or len(username) > 64 or len(password) > 128:
            return None
        user = self.get_user_by_username(db, username)
        if user is None or not user.is_active:
            # Perform dummy scrypt check to equalize timing when account does not exist
            verify_password(password, hash_password("timing-padding-secret-value"))
            return None
        if not verify_password(password, user.password_hash):
            return None
        user.last_login_at = datetime.now(timezone.utc)
        db.flush()
        return user

    def bootstrap_admin_from_env(self, db: Session) -> User | None:
        """Create an initial administrator strictly from non-empty environment variables if no users exist."""
        env_user = os.getenv("LEXCITE_ADMIN_USERNAME", settings.admin_username).strip()
        env_pass = os.getenv("LEXCITE_ADMIN_PASSWORD", settings.admin_password)
        env_name = os.getenv("LEXCITE_ADMIN_FULL_NAME", settings.admin_full_name).strip()

        if not env_user or not env_pass:
            return None
        if self.count_users(db) > 0:
            return None
        return self.create_user(
            db=db,
            username=env_user,
            password=env_pass,
            full_name=env_name or "Workspace Administrator",
            role="admin",
        )

    def resolve_session_user(self, request: Request, db: Session) -> tuple[User, str] | None:
        """Resolve authenticated (User, session_nonce) from request cookie, or None."""
        raw_cookie = request.cookies.get(settings.session_cookie_name)
        payload = verify_signed_session_token(raw_cookie)
        if payload is None:
            return None
        user = db.get(User, int(payload["uid"]))
        if user is None or not user.is_active or user.username != payload.get("un"):
            return None
        return user, str(payload["sid"])

    def resolve_csrf_binding(self, request: Request) -> str | None:
        """Extract CSRF binding ID from active session token or pre-login csrf nonce cookie."""
        raw_cookie = request.cookies.get(settings.session_cookie_name)
        payload = verify_signed_session_token(raw_cookie)
        if payload is not None:
            return str(payload["sid"])
        pre_login_nonce = request.cookies.get(settings.csrf_cookie_name)
        if pre_login_nonce and re.fullmatch(r"[A-Za-z0-9_-]{16,128}", pre_login_nonce):
            return f"pre:{pre_login_nonce}"
        return None


def require_session_or_401(request: Request, db: Session) -> tuple[User, str]:
    """Enforce authentication on JSON/API endpoints."""
    resolved = AuthService().resolve_session_user(request, db)
    if resolved is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required. Sign in at /login.",
        )
    return resolved


def require_page_session(request: Request, db: Session) -> tuple[User, str]:
    """Enforce authentication on browser HTML routes via clean 303 redirect to /login."""
    resolved = AuthService().resolve_session_user(request, db)
    if resolved is None:
        target = request.url.path
        if request.url.query:
            target = f"{target}?{request.url.query}"
        safe_next = sanitize_next_path(target)
        raise AuthRedirectException(f"/login?next={quote(safe_next, safe='/?=&')}")
    return resolved
