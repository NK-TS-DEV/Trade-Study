from pydantic import BaseModel, EmailStr, field_validator

# Що робить: Описує структури даних для вхідних та вихідних запитів (DTO):
#
# UserCreate — що очікуємо від клієнта при реєстрації (email, password).

class UserCreat(BaseModel):
    name: str
    email:EmailStr
    password: str

    @field_validator("password")
    @classmethod
    def validate_password(cls, password: str) -> str:
        special_chars = set("!@#$%^&*()[]{}")

        if not (8 <= len(password) <= 24):
            raise ValueError("Password have to have at least 8 characters and no more 24 characters ")

        if any(c in special_chars for c in password):
            raise ValueError("Password must not contain any special characters")

        if not any(char.isdigit() for char in password):
            raise ValueError("password must contain at least one number")

        if not any(char.isupper() for char in password):
            raise ValueError("Password must contain at least one uppercase character")

        if not any(char.islower() for char in password):
            raise ValueError("Password must contain at least one lowercase character")


        return password

#
# UserRead — що повертаємо клієнту у відповідь (id, email, is_active, без пароля!).
#
# Навіщо: Валідація вхідного JSON та захист від витоку чутливих даних (як-от хеші паролів).

class UserRead(BaseModel):
    id: int
    name: str
    email: EmailStr
    is_active: bool
