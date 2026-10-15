# . app/modules/users/services.py (Бізнес-логіка)
#
# Що робить: Містить чисто функціональний код (наприклад, хешування пароля, створення юзера в БД, пошук юзера за email).
#
# Навіщо: Щоб не захаращувати ендпоінти логікою (принцип single responsibility).
# - register(user_data: dict)-> User
# - login(email: str,password)-> User
# - logout()-> None
# get_password_hash
# get_userbyeemail +
# - change_password(old_password,new_password)->new_password
import jwt
from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

from app.core.config import settings
from app.core.security import (
    create_access_token,
    create_refresh_token,
    get_password_hash,
    verify_password,
)
from app.modules.users.models import User
from app.modules.users.schemas import ChangePasswordSchema, Token, UserCreate, UserLogin
import logging
from app.core.security import create_email_verification_token

logger = logging.getLogger(__name__)

class UserService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_user_by_email(self, email: str) -> User | None:
        query = select(User).where(User.email == email)
        res = await self.session.execute(query)
        # scalar_one_or_none повертає саме об'єкт User або None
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
        hashed_password = get_password_hash(user_data.password)

        db_user = User(email=user_data.email, name=user_data.name, password=hashed_password)

        self.session.add(db_user)
        await self.session.commit()
        await self.session.refresh(db_user)

        return db_user

    async def login(self, user_data: UserLogin) -> Token:
        user = await self.get_user_by_email(user_data.email)

        if not user or not verify_password(user_data.password, user.password):
            raise ValueError("Invalid email or password")

        if not user.is_verified:
            raise HTTPException(status_code=403, detail="Inactive user")

        if not user.is_active:
            raise HTTPException(status_code=403, detail="Inactive user")

        payload = {"sub": str(user.id), "email": user.email}

        access_token = create_access_token(data=payload)
        refresh_token = create_refresh_token(data=payload)

        return Token(access_token=access_token, refresh_token=refresh_token, token_type="bearer")

    async def refresh_tokens(self, refresh_token: str) -> Token:
        try:
            payload = jwt.decode(
                refresh_token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM]
            )

            if payload.get("type") != "refresh":
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token type"
                )

            user_id: str | None = payload.get("sub")
            if user_id is None:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token payload"
                )

        except jwt.PyJWTError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Could not validate credentials / Token expired",
            ) from None

        user = await self.get_user_by_id(int(user_id))
        if not user:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

        new_payload = {"sub": str(user.id), "email": user.email}
        new_access_token = create_access_token(data=new_payload)
        new_refresh_token = create_refresh_token(data=new_payload)

        return Token(
            access_token=new_access_token, refresh_token=new_refresh_token, token_type="bearer"
        )

    async def change_password(self, user: User, data: ChangePasswordSchema) -> None:
        if not verify_password(data.old_password, user.password):
            raise ValueError("Incorrect old password")

        if data.old_password == data.new_password:
            raise ValueError("New password cannot be the same as the old password")

        new_hashed_password = get_password_hash(data.new_password)

        user.password = new_hashed_password
        self.session.add(user)
        await self.session.commit()
        await self.session.refresh(user)

    async def logout(self, user: User) -> None:
        pass


    async def verify_user_email(self, token: str):
        try:
            payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
            if payload.get("type") != "email_verify":
                raise HTTPException(status_code=400, detail="Invalid token type")
            email = payload.get("sub")
            if not email:
                raise HTTPException(status_code=400, detail="Invalid token payload")
        except jwt.PyJWTError:
            raise HTTPException(status_code=400, detail="Token expired or invalid")

        user = await self.get_user_by_email(email)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        if user.is_verified:
            return {"message": "Email is already verified"}

        user.is_verified = True
        await self.session.commit()
        return {"message": "Email verified successfully"}


    async def resend_verification_email(self, email: str) -> dict:
        # 1. Ищем пользователя по email
        user = await self.get_user_by_email(email)

        # Требование: ответ всегда одинаковый (даже если пользователя нет),
        # чтобы злоумышленники не могли сканировать базу зарегистрированных почт.
        if not user:
            logger.warning(f"Attempt to resend verification for non-existent email: {email}")
            return {"message": "If the email exists, a verification link has been sent."}

        # 2. Если уже подтвержден — новое письмо не отправляем
        if user.is_verified:
            logger.info(f"Attempt to resend verification for already verified email: {email}")
            return {"message": "If the email exists, a verification link has been sent."}

        # 3. Генерируем новый токен верификации (если ещё не реализована отдельная функция)
        token = create_email_verification_token(user.email)

        # 4. Отправка письма (заменяем print на logger)
        # Здесь вместо логирования будет вызов твоего сервиса отправки писем (например, Celery / SMTP / SendGrid)
        logger.info(f"Sending verification email to {email} with token: {token}")

        return {"message": "If the email exists, a verification link has been sent."}