import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_async_session
from app.core.security import ALGORITHM, SECRET_KEY
from app.modules.users.models import User
from app.modules.users.services import UserService

# tokenUrl вказує Swagger UI, де брати токен (з'явиться кнопка Authorize)
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/users/login")

# app/api/deps.py


async def get_current_user(
    token: str = Depends(oauth2_scheme), session: AsyncSession = Depends(get_async_session)
) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id_raw = payload.get("sub")
        if user_id_raw is None:
            raise credentials_exception
        user_id = int(user_id_raw)
    except (jwt.PyJWTError, ValueError) as e:
        raise credentials_exception from e

    service = UserService(session)
    user = await service.get_user_by_id(user_id)
    if user is None:
        raise credentials_exception

    return user
