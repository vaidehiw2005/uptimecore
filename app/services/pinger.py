import asyncio
import time
from datetime import datetime, timezone
import httpx
from sqlalchemy import text
from sqlalchemy.orm import Session
from app.models import Monitor, PingLog

PING_TIMEOUT_SECONDS = 5.0


async def execute_single_http_check(
    client: httpx.AsyncClient, url: str
) -> tuple[int | None, float, bool]:
    """Performs an HTTP GET request and returns (status_code, latency_ms, is_up)."""
    start = time.perf_counter()
    try:
        response = await client.get(url)
        elapsed_ms = round((time.perf_counter() - start) * 1000, 2)
        # Treat 2xx and 3xx responses as healthy ("up")
        is_up = 200 <= response.status_code < 400
        return response.status_code, elapsed_ms, is_up
    except httpx.RequestError:
        # Covers DNS failures, connection refused, SSL errors, and timeouts
        elapsed_ms = round((time.perf_counter() - start) * 1000, 2)
        return None, elapsed_ms, False


async def ping_monitor_and_log(db: Session, monitor: Monitor) -> PingLog:
    """Pings one monitor, saves the PingLog row in PostgreSQL, and returns it."""
    async with httpx.AsyncClient(
        timeout=PING_TIMEOUT_SECONDS,
        follow_redirects=True,
        headers={"User-Agent": "UptimeCore-Monitor/1.0"},
    ) as client:
        status_code, latency_ms, is_up = await execute_single_http_check(
            client, monitor.url
        )

    log_entry = PingLog(
        monitor_id=monitor.id,
        status_code=status_code,
        latency_ms=latency_ms,
        is_up=is_up,
        checked_at=datetime.now(timezone.utc),
    )
    db.add(log_entry)
    db.commit()
    db.refresh(log_entry)
    return log_entry


async def ping_all_monitors_and_log(
    db: Session, monitors: list[Monitor]
) -> list[PingLog]:
    """Concurrently pings all monitors using asyncio.gather and batch-inserts logs."""
    if not monitors:
        return []

    async with httpx.AsyncClient(
        timeout=PING_TIMEOUT_SECONDS,
        follow_redirects=True,
        headers={"User-Agent": "UptimeCore-Monitor/1.0"},
    ) as client:
        tasks = [execute_single_http_check(client, m.url) for m in monitors]
        results = await asyncio.gather(*tasks)

    now = datetime.now(timezone.utc)
    log_entries: list[PingLog] = []
    for monitor, (status_code, latency_ms, is_up) in zip(monitors, results):
        entry = PingLog(
            monitor_id=monitor.id,
            status_code=status_code,
            latency_ms=latency_ms,
            is_up=is_up,
            checked_at=now,
        )
        db.add(entry)
        log_entries.append(entry)

    db.commit()
    for entry in log_entries:
        db.refresh(entry)
    return log_entries


def get_monitors_summary_sql(db: Session, owner_id: int) -> list[dict]:
    """Computes per-monitor uptime %, average latency, and latest check via raw SQL."""
    query = text("""
        SELECT
            m.id AS monitor_id,
            m.name AS name,
            m.url AS url,
            COUNT(p.id) AS total_pings,
            COUNT(p.id) FILTER (WHERE p.is_up = TRUE) AS successful_pings,
            COALESCE(
                ROUND(
                    (COUNT(p.id) FILTER (WHERE p.is_up = TRUE)::numeric / NULLIF(COUNT(p.id), 0)) * 100,
                    2
                ),
                0.0
            ) AS uptime_percentage,
            ROUND(AVG(p.latency_ms)::numeric, 2) AS avg_latency_ms,
            (
                SELECT pl.status_code
                FROM ping_logs pl
                WHERE pl.monitor_id = m.id
                ORDER BY pl.checked_at DESC, pl.id DESC
                LIMIT 1
            ) AS last_status_code,
            MAX(p.checked_at) AS last_checked_at
        FROM monitors m
        LEFT JOIN ping_logs p ON p.monitor_id = m.id
        WHERE m.owner_id = :owner_id
        GROUP BY m.id, m.name, m.url
        ORDER BY m.id ASC
    """)

    rows = db.execute(query, {"owner_id": owner_id}).mappings().all()
    return [
        {
            "monitor_id": row["monitor_id"],
            "name": row["name"],
            "url": row["url"],
            "total_pings": int(row["total_pings"]),
            "successful_pings": int(row["successful_pings"]),
            "uptime_percentage": float(row["uptime_percentage"]),
            "avg_latency_ms": (
                float(row["avg_latency_ms"])
                if row["avg_latency_ms"] is not None
                else None
            ),
            "last_status_code": row["last_status_code"],
            "last_checked_at": row["last_checked_at"],
        }
        for row in rows
    ]