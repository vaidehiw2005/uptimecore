from datetime import datetime, timezone
from fastapi import APIRouter, HTTPException, status
from app.schemas import MonitorCreate, MonitorResponse

router = APIRouter(prefix="/monitors", tags=["Monitors"])

# Temporary in-memory store (replaced by PostgreSQL in Milestone 2)
fake_monitors_db: list[dict] = []
next_id = 1


@router.post("", response_model=MonitorResponse, status_code=status.HTTP_201_CREATED)
def create_monitor(payload: MonitorCreate):
    global next_id
    new_monitor = {
        "id": next_id,
        "name": payload.name,
        "url": str(payload.url),  # Convert Pydantic HttpUrl object to plain string
        "created_at": datetime.now(timezone.utc),
    }
    fake_monitors_db.append(new_monitor)
    next_id += 1
    return new_monitor


@router.get("", response_model=list[MonitorResponse])
def list_monitors():
    return fake_monitors_db


@router.delete("/{monitor_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_monitor(monitor_id: int):
    for index, monitor in enumerate(fake_monitors_db):
        if monitor["id"] == monitor_id:
            fake_monitors_db.pop(index)
            return
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"Monitor with id {monitor_id} not found",
    )