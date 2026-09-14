from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.database import get_async_session
from app.modules.users.models import User
from app.modules.users.schemas import (
    ChangePasswordSchema,
    LogoutResponse,
    Token,
    UserCreate,
    UserLogin,
    UserRead,
)
from app.modules.users.services import UserService

api_router = APIRouter()


@api_router.post("/register", response_model=UserRead, status_code=status.HTTP_201_CREATED)
async def register_user(user_in: UserCreate, session: AsyncSession = Depends(get_async_session)):
    service = UserService(session)

    existing_user = await service.get_user_by_email(email=user_in.email)

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Email already registered"
        )

    existing_user_name = await service.get_user_by_name(name=user_in.name)
    if existing_user_name:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User name already registered",
        )

    new_user = await service.register(user_in)
    return new_user


@api_router.get("/me", response_model=UserRead)
async def get_me(current_user: User = Depends(get_current_user)):
    return current_user


@api_router.post("/login", response_model=Token)
async def login_user(
    form_data: OAuth2PasswordRequestForm = Depends(),
    session: AsyncSession = Depends(get_async_session),
):
    service = UserService(session)
    user_login_data = UserLogin(email=form_data.username, password=form_data.password)
    try:
        token = await service.login(user_login_data)
        return Token(access_token=token, token_type="bearer")
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e),
            headers={"WWW-Authenticate": "Bearer"},
        ) from e


@api_router.post("/change-password", status_code=status.HTTP_200_OK)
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
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        ) from e


@api_router.post("/logout", response_model=LogoutResponse)
async def logout_user(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_async_session),
):
    service = UserService(session)
    await service.logout(current_user)
    return LogoutResponse(message="Successfully logged out")
