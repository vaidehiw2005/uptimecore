from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Monitor, User
from app.schemas import MonitorCreate, MonitorResponse
from app.security import get_current_user

router = APIRouter(prefix="/monitors", tags=["Monitors"])


@router.post("", response_model=MonitorResponse, status_code=status.HTTP_201_CREATED)
def create_monitor(
    payload: MonitorCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    new_monitor = Monitor(
        name=payload.name,
        url=str(payload.url),
        owner_id=current_user.id,
    )
    db.add(new_monitor)
    db.commit()
    db.refresh(new_monitor)
    return new_monitor


@router.get("", response_model=list[MonitorResponse])
def list_monitors(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return (
        db.query(Monitor)
        .filter(Monitor.owner_id == current_user.id)
        .order_by(Monitor.id.asc())
        .all()
    )


@router.delete("/{monitor_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_monitor(
    monitor_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    monitor = (
        db.query(Monitor)
        .filter(Monitor.id == monitor_id, Monitor.owner_id == current_user.id)
        .first()
    )
    if not monitor:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Monitor with id {monitor_id} not found",
        )
    db.delete(monitor)
    db.commit()