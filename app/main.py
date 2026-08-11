from contextlib import asynccontextmanager
from fastapi import FastAPI
from app.core.database import init_db
from app.api.v1.router import api_router

# Автоматичний запуск init_db при старті сервера
@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db() # Створює таблиці в БД
    yield

app = FastAPI(title="Trade&Study", lifespan=lifespan)

@app.get("/")
def home():
    return {"message": "Сервер працює!"}

app.include_router(api_router, prefix="/api/v1")