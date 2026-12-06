from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session
from app.config import get_settings
from app.database import get_db
from app.models import Monitor, PingLog, User
from app.redis_client import (
    get_cached_json,
    invalidate_cache,
    rate_limiter,
    set_cached_json,
    summary_cache_key,
)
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
settings = get_settings()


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
    invalidate_cache(summary_cache_key(current_user.id))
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
    response: Response,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    cache_key = summary_cache_key(current_user.id)
    cached_summary = get_cached_json(cache_key)
    if cached_summary is not None:
        response.headers["X-Cache"] = "HIT"
        return cached_summary

    summary_data = get_monitors_summary_sql(db=db, owner_id=current_user.id)
    set_cached_json(cache_key, summary_data, ttl_seconds=settings.cache_ttl_seconds)
    response.headers["X-Cache"] = "MISS"
    return summary_data


@router.post(
    "/ping-all",
    response_model=list[PingLogResponse],
    dependencies=[Depends(rate_limiter("ping_all", max_requests=10, window_seconds=60))],
)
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
    logs = await ping_all_monitors_and_log(db=db, monitors=monitors)
    invalidate_cache(summary_cache_key(current_user.id))
    return logs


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
    log_entry = await ping_monitor_and_log(db=db, monitor=monitor)
    invalidate_cache(summary_cache_key(current_user.id))
    return log_entry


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
    invalidate_cache(summary_cache_key(current_user.id))