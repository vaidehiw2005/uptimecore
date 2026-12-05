from datetime import datetime
from pydantic import BaseModel, HttpUrl, Field


class MonitorCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100, examples=["GitHub API"])
    url: HttpUrl = Field(..., examples=["https://api.github.com"])


class MonitorResponse(BaseModel):
    id: int
    name: str
    url: str
    created_at: datetime