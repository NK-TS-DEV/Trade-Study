import datetime
from datetime import datetime, timezone
from pydantic import EmailStr
from sqlmodel import Field,SQLModel

class User(SQLModel, table=True):
    __tablename__ = "users"


    id: int = Field(primary_key=True)
    email: EmailStr
    name:str = Field(unique=True)
    password: str = Field(min_length=8)
    is_active: bool = Field(default=True)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))



