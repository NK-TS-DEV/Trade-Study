import sys
from contextlib import asynccontextmanager
from fastapi.middleware.cors import CORSMiddleware


if sys.platform == "win32":
    try:
        import winloop

        winloop.install()
        print("use winloop")
    except ImportError:
        print("use standart asincio")
else:
    try:
        import uvloop

        uvloop.install()
        print("use uvloop")
    except ImportError:
        print("Use  common asyncio")

from fastapi import FastAPI

from app.api.v1.router import api_router
from app.core.database import init_db


origins = [
    "http://localhost:5174",
    "http://localhost:8000",
    "http://127.0.0.1:8000",
    "http://localhost:5175/",
    "http://127.0.0.1:8000/docs",
    "http://localhost:5173",

]

@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield


app = FastAPI(title="Trade&Study", lifespan=lifespan)


app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(api_router, prefix="/api/v1")

@app.get("/")
async def root():
    return {"message": "Welcome to Trade&Study API!", "docs": "/docs"}