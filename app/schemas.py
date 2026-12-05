from datetime import datetime
from pydantic import BaseModel, EmailStr, HttpUrl, Field, ConfigDict


class UserCreate(BaseModel):
    email: EmailStr = Field(..., examples=["developer@example.com"])
    password: str = Field(..., min_length=8, max_length=72, examples=["StrongPass123"])


class UserResponse(BaseModel):
    id: int
    email: EmailStr
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class MonitorCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100, examples=["GitHub API"])
    url: HttpUrl = Field(..., examples=["https://api.github.com"])


class MonitorResponse(BaseModel):
    id: int
    name: str
    url: str
    owner_id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)