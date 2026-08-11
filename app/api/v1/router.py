from fastapi import APIRouter
from app.api.v1.endpoints import auth, users

# Створюємо головний роутер для v1
api_router = APIRouter()

# Підключаємо окремі роутери
api_router.include_router(users.api_router, prefix="/users", tags=["Users"])
api_router.include_router(auth.api_router, prefix="/auth", tags=["Auth"])