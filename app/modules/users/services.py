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


import bcrypt
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

from app.modules.users.models import User
from app.modules.users.schemas import UserCreate, Userlogin


def get_password_hash(password: str) -> str:
    pwd_bytes = password.encode("utf-8")
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(pwd_bytes, salt).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))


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

    async def register(self, user_data: UserCreate) -> User:
        hashed_password = get_password_hash(user_data.password)

        db_user = User(email=user_data.email, name=user_data.name, password=hashed_password)

        self.session.add(db_user)
        await self.session.commit()
        await self.session.refresh(db_user)

        return db_user

    async def login(self, user_data: Userlogin):
        user = await self.get_user_by_email(user_data.email)

        if not user:
            raise ValueError("User email does not exist")

        if not verify_password(user_data.password, user.password):
            raise ValueError("Invalid password")

        return user
