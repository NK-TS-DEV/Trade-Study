from datetime import datetime, timezone
from pydantic import EmailStr
from sqlmodel import Field,SQLModel

class User(SQLModel, table=True):
    __tablename__ = "users"


    id: int | None = Field(default=None, primary_key=True)
    email: EmailStr = Field(unique=True, index=True)
    name:str = Field(unique=True,default="User")
    password: str  = Field(min_length=8, max_length=128)
    is_active: bool = Field(default=False)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

