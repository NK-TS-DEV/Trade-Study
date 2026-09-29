import sys
from contextlib import asynccontextmanager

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


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield


app = FastAPI(title="Trade&Study", lifespan=lifespan)

app.include_router(api_router, prefix="/api/v1")
