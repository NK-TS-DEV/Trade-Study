import logging

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.database import get_async_session
from app.core.email import send_verification_email
from app.core.security import create_email_verification_token
from app.modules.users.models import User
from app.modules.users.schemas import (
    ChangePasswordSchema,
    LogoutResponse,
    RefreshTokenSchema,
    ResendEmailRequest,
    Token,
    UserCreate,
    UserLogin,
    UserRead,
)
from app.modules.users.services import UserService

router = APIRouter()


@router.post("/register", response_model=UserRead, status_code=status.HTTP_201_CREATED)
async def register_user(user_in: UserCreate, session: AsyncSession = Depends(get_async_session)):
    service = UserService(session)
    if await service.get_user_by_email(email=user_in.email):
        raise HTTPException(status_code=400, detail="Email already registered")
    if await service.get_user_by_name(name=user_in.name):
        raise HTTPException(status_code=400, detail="User name already registered")

    user = await service.register(user_in)

    token = create_email_verification_token(user.email)

    try:
        await send_verification_email(user.email, token)
    except Exception as e:
        logging.exception(e)

    return user


@router.post("/login", response_model=Token)
async def login_user(
    form_data: OAuth2PasswordRequestForm = Depends(),
    session: AsyncSession = Depends(get_async_session),
):
    service = UserService(session)
    user_login_data = UserLogin(email=form_data.username, password=form_data.password)
    try:
        return await service.login(user_login_data)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e),
            headers={"WWW-Authenticate": "Bearer"},
        ) from e


@router.post("/refresh", response_model=Token)
async def refresh_token(
    body: RefreshTokenSchema,
    session: AsyncSession = Depends(get_async_session),
):
    service = UserService(session)
    return await service.refresh_tokens(refresh_token=body.refresh_token)


@router.post("/change-password", status_code=status.HTTP_200_OK)
async def change_password(
    body: ChangePasswordSchema,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_async_session),
):
    service = UserService(session)
    try:
        await service.change_password(user=current_user, data=body)
        return {"detail": "Password successfully changed"}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e


@router.get("/verify-email")
async def verify_email(token: str, session: AsyncSession = Depends(get_async_session)):
    service = UserService(session)
    return await service.verify_user_email(token)


@router.post("/resend-verification")
async def resend_verification(
    body: ResendEmailRequest, session: AsyncSession = Depends(get_async_session)
):
    service = UserService(session)
    return await service.resend_verification_email(body.email)


@router.post("/logout", response_model=LogoutResponse)
async def logout_user(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_async_session),
):
    service = UserService(session)
    await service.logout(current_user)
    return LogoutResponse(message="Successfully logged out")
