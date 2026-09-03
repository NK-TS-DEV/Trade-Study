from pydantic import BaseModel, EmailStr, field_validator

# Що робить: Описує структури даних для вхідних та вихідних запитів (DTO):
#
# UserCreate — що очікуємо від клієнта при реєстрації (email, password).


class UserCreate(BaseModel):
    name: str
    email: EmailStr
    password: str

    @field_validator("password")
    @classmethod
    def validate_password(cls, password: str) -> str:
        special_chars = set("!@#$%^&*()[]{}")

        if not any(c in special_chars for c in password):
            raise ValueError("Password must contain at least one special character")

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


class Userlogin(BaseModel):
    email: EmailStr
    password: str


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
