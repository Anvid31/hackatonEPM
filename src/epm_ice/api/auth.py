"""Autenticación segura (PBKDF2-HMAC-SHA256 + JWT HS256) y dependencias RBAC para FastAPI."""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import time
from typing import Any

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from epm_ice.domain.schemas import AuthenticatedUser

DEFAULT_ANALYST_USER = "analista@epm.com.co"
DEFAULT_ANALYST_PASSWORD = "epm2026"
DEFAULT_CLIENT_PASSWORD = "hogar2026"

_PBKDF2_ITERATIONS = 120_000
_bearer_scheme = HTTPBearer(auto_error=False)


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(data: str) -> bytes:
    padding = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(data + padding)


def hash_password(password: str, salt: str | None = None) -> str:
    """Genera hash PBKDF2-HMAC-SHA256 con salt aleatorio."""
    salt_hex = salt or secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt_hex.encode("utf-8"), _PBKDF2_ITERATIONS)
    return f"pbkdf2_sha256${_PBKDF2_ITERATIONS}${salt_hex}${dk.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verifica una contraseña en tiempo constante contra su hash PBKDF2."""
    try:
        scheme, iter_s, salt_hex, expected_hex = stored_hash.split("$", 3)
        if scheme != "pbkdf2_sha256":
            return False
        dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt_hex.encode("utf-8"), int(iter_s))
        return hmac.compare_digest(dk.hex(), expected_hex)
    except (ValueError, TypeError):
        return False


def create_access_token(user: AuthenticatedUser, secret: str, ttl_hours: int = 12) -> str:
    """Emite un JWT HS256 firmado con la identidad y rol del usuario."""
    header = {"alg": "HS256", "typ": "JWT"}
    now = int(time.time())
    payload: dict[str, Any] = {
        "sub": user.username,
        "name": user.display_name,
        "role": user.role,
        "hid": user.household_id,
        "iat": now,
        "exp": now + ttl_hours * 3600,
    }
    h_b64 = _b64url_encode(json.dumps(header, separators=(",", ":")).encode("utf-8"))
    p_b64 = _b64url_encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    signing_input = f"{h_b64}.{p_b64}".encode("ascii")
    sig = hmac.new(secret.encode("utf-8"), signing_input, hashlib.sha256).digest()
    return f"{h_b64}.{p_b64}.{_b64url_encode(sig)}"


def decode_access_token(token: str, secret: str) -> AuthenticatedUser:
    """Valida firma y expiración del JWT HS256 y devuelve AuthenticatedUser."""
    try:
        h_b64, p_b64, s_b64 = token.split(".", 2)
        signing_input = f"{h_b64}.{p_b64}".encode("ascii")
        expected_sig = hmac.new(secret.encode("utf-8"), signing_input, hashlib.sha256).digest()
        provided_sig = _b64url_decode(s_b64)
        if not hmac.compare_digest(expected_sig, provided_sig):
            raise ValueError("Firma inválida")
        payload = json.loads(_b64url_decode(p_b64).decode("utf-8"))
        if int(payload.get("exp", 0)) < int(time.time()):
            raise ValueError("Token expirado")
        return AuthenticatedUser(
            username=str(payload["sub"]),
            display_name=str(payload["name"]),
            role=str(payload["role"]),
            household_id=payload.get("hid"),
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token de sesión inválido o expirado",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc


def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
) -> AuthenticatedUser:
    """Dependencia FastAPI que exige sesión válida (Bearer JWT)."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Autenticación requerida",
            headers={"WWW-Authenticate": "Bearer"},
        )
    secret = request.app.state.settings.jwt_secret
    return decode_access_token(credentials.credentials, secret)


def require_analyst(user: AuthenticatedUser = Depends(get_current_user)) -> AuthenticatedUser:
    """Dependencia RBAC que restringe el endpoint únicamente al rol Analista EPM."""
    if user.role != "analyst":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Acceso denegado: este recurso es exclusivo para Analistas EPM",
        )
    return user
