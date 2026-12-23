from datetime import UTC, datetime, timedelta

import bcrypt
import jwt

from app.core.config import settings


def get_password_hash(password: str) -> str:
    pwd_bytes = password.encode("utf-8")
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(pwd_bytes, salt).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return bcrypt.checkpw(
        plain_password.encode("utf-8"),
        hashed_password.encode("utf-8"),
    )


def _create_token(payload: dict, expires_delta: timedelta) -> str:
    to_encode = payload.copy()
    to_encode["exp"] = datetime.now(UTC) + expires_delta
    token = jwt.encode(to_encode,settings.SECRET_KEY.get_secret_value(), algorithm=settings.ALGORITHM)
    if isinstance(token, bytes):
        return token.decode("utf-8")
    return str(token)


def create_access_token(data: dict, expires_delta: timedelta | None = None) -> str:
    delta = expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    return _create_token({**data, "type": "access"}, delta)


def create_refresh_token(data: dict, expires_delta: timedelta | None = None) -> str:
    delta = expires_delta or timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    return _create_token({**data, "type": "refresh"}, delta)


def create_email_verification_token(email: str) -> str:
    return _create_token(
        {"sub": email, "type": "email_verify"},
        timedelta(hours=1),
    )
