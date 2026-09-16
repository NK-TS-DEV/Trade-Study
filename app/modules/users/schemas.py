from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator

PASSWORD_REGEX = r"^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[!@#$%^&*()\[\]{}]).+$"


class UserCreate(BaseModel):
    name: str
    email: EmailStr
    password: str = Field(min_length=8, max_length=24, pattern=PASSWORD_REGEX)

    @field_validator("password")
    @classmethod
    def validate_password(cls, password: str) -> str:
        special_chars = "!@#$%^&*()[]{}"

        if not any(c in special_chars for c in password):
            raise ValueError("Password must contain at least one special character")

        if not any(char.isdigit() for char in password):
            raise ValueError("Password must contain at least one number")

        if not any(char.isupper() for char in password):
            raise ValueError("Password must contain at least one uppercase character")

        if not any(char.islower() for char in password):
            raise ValueError("Password must contain at least one lowercase character")

        return password


class UserRead(BaseModel):
    id: int
    name: str
    email: EmailStr
    is_active: bool


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    refresh_token: str


class RefreshTokenSchema(BaseModel):
    refresh_token: str


class ChangePasswordSchema(BaseModel):
    old_password: str
    new_password: str
    confirm_password: str

    @model_validator(mode="after")
    def verify_passwords_match(self):
        if self.new_password != self.confirm_password:
            raise ValueError("New passwords do not match")
        return self


class LogoutResponse(BaseModel):
    message: str = "Successfully logged out"
