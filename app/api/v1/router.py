from fastapi import APIRouter

from app.api.v1.endpoints import users

api_router = APIRouter()

api_router.include_router(users.api_router, prefix="/users", tags=["Users"])
# api_router.include_router(auth.api_router, prefix="/auth", tags=["Auth"])
