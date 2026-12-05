from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Monitor
from app.schemas import MonitorCreate, MonitorResponse

router = APIRouter(prefix="/monitors", tags=["Monitors"])


@router.post("", response_model=MonitorResponse, status_code=status.HTTP_201_CREATED)
def create_monitor(payload: MonitorCreate, db: Session = Depends(get_db)):
    new_monitor = Monitor(
        name=payload.name,
        url=str(payload.url),
    )
    db.add(new_monitor)
    db.commit()
    db.refresh(new_monitor)  # Fetches DB-generated id and created_at
    return new_monitor


@router.get("", response_model=list[MonitorResponse])
def list_monitors(db: Session = Depends(get_db)):
    return db.query(Monitor).order_by(Monitor.id.asc()).all()


@router.delete("/{monitor_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_monitor(monitor_id: int, db: Session = Depends(get_db)):
    monitor = db.query(Monitor).filter(Monitor.id == monitor_id).first()
    if not monitor:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Monitor with id {monitor_id} not found",
        )
    db.delete(monitor)
    db.commit()