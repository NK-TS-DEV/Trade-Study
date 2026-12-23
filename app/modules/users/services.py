import logging

import jwt
from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from app.core.config import settings
from app.core.email import send_verification_email
from app.core.security import (
    create_access_token,
    create_email_verification_token,
    create_refresh_token,
    get_password_hash,
    verify_password,
)
from app.modules.users.models import User
from app.modules.users.schemas import ChangePasswordSchema, Token, UserCreate, UserLogin

logger = logging.getLogger(__name__)


class UserService:
    def __init__(self, session: AsyncSession):
        self.session = session

    @staticmethod
    def _ensure_active(user: User) -> None:
        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Account is disabled or email is not verified",
            )

    @staticmethod
    def _issue_tokens(user: User) -> Token:
        payload = {"sub": str(user.id), "ver": user.token_version}
        return Token(
            access_token=create_access_token(data=payload),
            refresh_token=create_refresh_token(data=payload),
            token_type="bearer",
        )

    async def get_user_by_email(self, email: str) -> User | None:
        query = select(User).where(User.email == email)
        res = await self.session.execute(query)
        return res.scalar_one_or_none()

    async def get_user_by_name(self, name: str) -> User | None:
        query = select(User).where(User.name == name)
        res = await self.session.execute(query)
        return res.scalar_one_or_none()

    async def get_user_by_id(self, user_id: int) -> User | None:
        query = select(User).where(User.id == user_id)
        res = await self.session.execute(query)
        return res.scalar_one_or_none()

    async def register(self, user_data: UserCreate) -> User:
        hashed_password = await run_in_threadpool(get_password_hash, user_data.password)

        db_user = User(
            email=user_data.email,
            name=user_data.name,
            password=hashed_password,
            is_active=False,
        )

        self.session.add(db_user)
        try:
            await self.session.commit()
        except IntegrityError:
            await self.session.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Email or name already registered",
            ) from None

        await self.session.refresh(db_user)
        return db_user

    async def login(self, user_data: UserLogin) -> Token:
        user = await self.get_user_by_email(user_data.email)

        password_ok = (
            await run_in_threadpool(verify_password, user_data.password, user.password)
            if user
            else False
        )
        if not user or not password_ok:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password",
            )

        self._ensure_active(user)
        return self._issue_tokens(user)

    async def refresh_tokens(self, refresh_token: str) -> Token:
        credentials_exception = HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials / Token expired or revoked",
        )

        try:
            payload = jwt.decode(
                refresh_token,
                settings.SECRET_KEY.get_secret_value(),
                algorithms=[settings.ALGORITHM],
            )
        except jwt.PyJWTError:
            raise credentials_exception from None

        if payload.get("type") != "refresh":
            raise credentials_exception

        user_id: str | None = payload.get("sub")
        token_version = payload.get("ver")
        if user_id is None or not isinstance(token_version, int):
            raise credentials_exception

        user = await self.get_user_by_id(int(user_id))
        if user is None or token_version != user.token_version:
            raise credentials_exception

        self._ensure_active(user)
        return self._issue_tokens(user)

    async def change_password(self, user: User, data: ChangePasswordSchema) -> None:
        is_valid_old = await run_in_threadpool(verify_password, data.old_password, user.password)
        if not is_valid_old:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Incorrect old password",
            )

        new_hashed_password = await run_in_threadpool(get_password_hash, data.new_password)

        user.password = new_hashed_password
        user.token_version += 1
        self.session.add(user)
        await self.session.commit()
        await self.session.refresh(user)

    async def logout(self, user: User) -> None:
        user.token_version += 1
        self.session.add(user)
        await self.session.commit()

    async def verify_user_email(self, token: str) -> dict[str, str]:
        try:
            payload = jwt.decode(token, settings.SECRET_KEY.get_secret_value(), algorithms=[settings.ALGORITHM])
            if payload.get("type") != "email_verify":
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid token type",
                )
            email = payload.get("sub")
            if not email:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid token payload",
                )
        except jwt.PyJWTError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Token expired or invalid",
            ) from None

        user = await self.get_user_by_email(email)
        if not user:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

        if user.is_active:
            return {"message": "Email is already verified"}

        user.is_active = True
        self.session.add(user)
        await self.session.commit()
        return {"message": "Email verified successfully"}

    async def resend_verification_email(self, email: str) -> dict[str, str]:
        user = await self.get_user_by_email(email)

        if not user or user.is_active:
            logger.info("Resend verification attempt for email: %s", email)
            return {"message": "If the email exists, a verification link has been sent."}

        token = create_email_verification_token(user.email)
        logger.info("Resend verification email to %s", email)

        try:
            await send_verification_email(user.email, token)
        except Exception as e:
            logger.exception(e)

        return {"message": "If the email exists, a verification link has been sent."}
