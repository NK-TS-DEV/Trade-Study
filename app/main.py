from fastapi import FastAPI
from app.api.v1.router import api_router

# 1. Створюємо додаток
app = FastAPI(title="Trade&Study")

# 2. Простий перевірочний ендпоінт
@app.get("/")
def home():
    return {"message": "Сервер працює!"}

# 3. Підключаємо твої майбутні роути (авторизацію, юзерів і т.д.)
app.include_router(api_router, prefix="/api/v1")