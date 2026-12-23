import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_async_session
from app.modules.users.models import User
from app.modules.users.services import UserService

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


async def get_current_user(
    token: str = Depends(oauth2_scheme),
    session: AsyncSession = Depends(get_async_session),
) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY.get_secret_value(),
            algorithms=[settings.ALGORITHM],
        )
    except jwt.PyJWTError:
        raise credentials_exception from None

    if payload.get("type") != "access":
        raise credentials_exception

    user_id: str | None = payload.get("sub")
    token_version = payload.get("ver")
    if user_id is None or not isinstance(token_version, int):
        raise credentials_exception

    service = UserService(session)
    user = await service.get_user_by_id(int(user_id))

    if user is None or token_version != user.token_version:
        raise credentials_exception

    return user
