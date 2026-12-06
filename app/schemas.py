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


class PingLogResponse(BaseModel):
    id: int
    monitor_id: int
    status_code: int | None
    latency_ms: float
    is_up: bool
    checked_at: datetime

    model_config = ConfigDict(from_attributes=True)


class MonitorSummary(BaseModel):
    monitor_id: int
    name: str
    url: str
    total_pings: int
    successful_pings: int
    uptime_percentage: float
    avg_latency_ms: float | None
    last_status_code: int | None
    last_checked_at: datetime | None