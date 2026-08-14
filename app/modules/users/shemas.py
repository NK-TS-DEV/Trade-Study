from passlib.context import CryptContext
from pydantic import BaseModel

# Що робить: Описує структури даних для вхідних та вихідних запитів (DTO):
#
# UserCreate — що очікуємо від клієнта при реєстрації (email, password).
#
# UserRead — що повертаємо клієнту у відповідь (id, email, is_active, без пароля!).
#
# Навіщо: Валідація вхідного JSON та захист від витоку чутливих даних (як-от хеші паролів).

class UserCreat(BaseModel):
    pass


class UserRead:
    pass
