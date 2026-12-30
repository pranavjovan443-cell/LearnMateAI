import hashlib
import html
import re
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any, Optional, Union
from jose import jwt

from app.core.config import settings

PBKDF2_ITERATIONS = 150_000


def get_password_hash(password: str) -> str:
    """Hashes a password using PBKDF2-HMAC-SHA256 with a unique 16-byte random salt."""
    salt = secrets.token_hex(16)
    pwd_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        PBKDF2_ITERATIONS,
    ).hex()
    return f"pbkdf2${PBKDF2_ITERATIONS}${salt}${pwd_hash}"


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verifies a plain password against stored PBKDF2 salt and hash (supports legacy format)."""
    try:
        if hashed_password.startswith("pbkdf2$"):
            _, iter_str, salt, expected_hash = hashed_password.split("$", 3)
            iterations = int(iter_str)
        elif "$" in hashed_password:
            salt, expected_hash = hashed_password.split("$", 1)
            iterations = 100_000
        else:
            return False

        pwd_hash = hashlib.pbkdf2_hmac(
            "sha256",
            plain_password.encode("utf-8"),
            salt.encode("utf-8"),
            iterations,
        ).hex()
        return secrets.compare_digest(pwd_hash, expected_hash)
    except Exception:
        return False


def create_access_token(
    subject: Union[str, Any],
    role: str = "student",
    expires_delta: Optional[timedelta] = None,
) -> str:
    """Creates a signed JWT access token."""
    expire = datetime.now(timezone.utc) + (
        expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    to_encode = {
        "exp": expire,
        "iat": datetime.now(timezone.utc),
        "sub": str(subject),
        "role": role,
        "type": "access",
        "jti": secrets.token_hex(8),
    }
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def generate_opaque_token(nbytes: int = 32) -> str:
    """Generates a cryptographically secure URL-safe random token."""
    return secrets.token_urlsafe(nbytes)


def hash_token(raw_token: str) -> str:
    """Hashes a refresh or password-reset token with SHA-256 before persisting."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def sanitize_text(value: Optional[str], max_len: int = 5000) -> str:
    """Strips control characters and bounds length while keeping safe readable text."""
    if not value:
        return ""
    cleaned = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", str(value))
    return cleaned.strip()[:max_len]


def sanitize_filename(filename: str) -> str:
    """Removes path traversal segments and unsafe characters from uploaded filenames."""
    base = filename.replace("\\", "/").split("/")[-1]
    base = re.sub(r"[^a-zA-Z0-9._\- ]+", "_", base).strip()
    return base[:120] or "document.txt"


def escape_html(value: str) -> str:
    return html.escape(value, quote=True)
