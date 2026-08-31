from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import Session

from app.core.database import get_async_session
from app.modules.users import schemas
from app.modules.users.services import UserService
from app.modules.users.schemas import UserCreat,UserRead
from app.core.database import get_async_session
# заглушка


api_router = APIRouter()

@api_router.post("/register",response_model=schemas.UserRead,status_code=status.HTTP_201_CREATED)
async def register_user(user_in:UserCreat
                        ,session:AsyncSession=Depends(get_async_session)):

    service = UserService(session)

    existing_user = await service.get_user_by_email(email=user_in.email)

    if existing_user:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST,
                            detail="Email already registered")

    existing_user_name = await service.get_user_by_name(name=user_in.name)
    if existing_user_name:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST,
                            detail="User name already registered")


    new_user = await service.register(user_in)
    return new_user

