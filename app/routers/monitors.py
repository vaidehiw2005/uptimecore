from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Monitor, PingLog, User
from app.schemas import (
    MonitorCreate,
    MonitorResponse,
    MonitorSummary,
    PingLogResponse,
)
from app.security import get_current_user
from app.services.pinger import (
    get_monitors_summary_sql,
    ping_all_monitors_and_log,
    ping_monitor_and_log,
)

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


@router.get("/summary", response_model=list[MonitorSummary])
def get_monitors_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return get_monitors_summary_sql(db=db, owner_id=current_user.id)


@router.post("/ping-all", response_model=list[PingLogResponse])
async def ping_all_monitors(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    monitors = (
        db.query(Monitor)
        .filter(Monitor.owner_id == current_user.id)
        .order_by(Monitor.id.asc())
        .all()
    )
    return await ping_all_monitors_and_log(db=db, monitors=monitors)


@router.post("/{monitor_id}/ping", response_model=PingLogResponse)
async def ping_single_monitor(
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
    return await ping_monitor_and_log(db=db, monitor=monitor)


@router.get("/{monitor_id}/logs", response_model=list[PingLogResponse])
def get_monitor_logs(
    monitor_id: int,
    limit: int = Query(default=20, ge=1, le=100),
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
    return (
        db.query(PingLog)
        .filter(PingLog.monitor_id == monitor.id)
        .order_by(PingLog.checked_at.desc(), PingLog.id.desc())
        .limit(limit)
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