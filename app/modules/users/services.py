# . app/modules/users/services.py (Бізнес-логіка)
#
# Що робить: Містить чисто функціональний код (наприклад, хешування пароля, створення юзера в БД, пошук юзера за email).
#
# Навіщо: Щоб не захаращувати ендпоінти логікою (принцип single responsibility).



from passlib.context import CryptContext
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")



def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)


class UserService:
    pass