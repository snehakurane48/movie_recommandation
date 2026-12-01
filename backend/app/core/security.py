"""Security utilities for password hashing and HMAC-signed tokens.

Uses Python standard library (`hashlib.pbkdf2_hmac`, `hmac`) so it works
reliably without external crypto dependencies while maintaining proper
password salting and token signature verification.
"""

import base64
import hashlib
import hmac
import json
import os
from datetime import datetime, timedelta, timezone
from typing import Optional
from .config import settings


class JWTError(Exception):
    pass


def _b64_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode().rstrip("=")


def _b64_decode(data: str) -> bytes:
    padding = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(data + padding)


def get_password_hash(password: str) -> str:
    """Hash a password with a random 16-byte salt using PBKDF2-HMAC-SHA256."""
    salt = os.urandom(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 100_000)
    return f"pbkdf2_sha256${salt.hex()}${dk.hex()}"


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plaintext password against a stored PBKDF2 hash."""
    try:
        scheme, salt_hex, dk_hex = hashed_password.split("$", 2)
        if scheme != "pbkdf2_sha256":
            return False
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(dk_hex)
        actual = hashlib.pbkdf2_hmac("sha256", plain_password.encode("utf-8"), salt, 100_000)
        return hmac.compare_digest(actual, expected)
    except Exception:
        return False


def _sign(signing_input: bytes) -> str:
    sig = hmac.new(settings.SECRET_KEY.encode("utf-8"), signing_input, hashlib.sha256).digest()
    return _b64_encode(sig)


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """Create an HMAC-SHA256 signed JWT-like access token."""
    header = _b64_encode(json.dumps({"alg": "HS256", "typ": "JWT"}).encode("utf-8"))
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (
        expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    to_encode["exp"] = expire.isoformat()
    payload = _b64_encode(json.dumps(to_encode).encode("utf-8"))
    signing_input = f"{header}.{payload}".encode("utf-8")
    signature = _sign(signing_input)
    return f"{header}.{payload}.{signature}"


def decode_access_token(token: str) -> dict:
    """Verify and decode a signed access token; raise JWTError if invalid or expired."""
    try:
        parts = token.split(".")
        if len(parts) != 3:
            raise JWTError("Malformed token")
        header_b64, payload_b64, sig_b64 = parts
        signing_input = f"{header_b64}.{payload_b64}".encode("utf-8")
        expected_sig = _sign(signing_input)
        if not hmac.compare_digest(sig_b64, expected_sig):
            raise JWTError("Invalid token signature")
        payload = json.loads(_b64_decode(payload_b64))
    except JWTError:
        raise
    except Exception as exc:
        raise JWTError(str(exc))

    exp_str = payload.get("exp")
    if exp_str:
        try:
            exp = datetime.fromisoformat(exp_str)
            if exp.tzinfo is None:
                exp = exp.replace(tzinfo=timezone.utc)
            if datetime.now(timezone.utc) > exp:
                raise JWTError("Token expired")
        except JWTError:
            raise
        except Exception:
            raise JWTError("Invalid expiry")
    return payload
