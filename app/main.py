from fastapi import FastAPI, Depends, HTTPException, status
from redis.exceptions import RedisError
from sqlalchemy import text
from sqlalchemy.orm import Session
from app.config import Settings, get_settings
from app.database import Base, engine, get_db
import app.models  # noqa: F401
from app.redis_client import redis_client
from app.routers import auth, monitors

settings = get_settings()

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title=settings.app_name,
    description="API Uptime & Latency Monitoring Service",
    version="0.5.0",
)

app.include_router(auth.router)
app.include_router(monitors.router)


@app.get("/health", tags=["System"])
def health_check(
    current_settings: Settings = Depends(get_settings),
    db: Session = Depends(get_db),
):
    try:
        db.execute(text("SELECT 1"))
        db_status = "connected"
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Database unreachable: {exc}",
        )

    try:
        redis_client.ping()
        redis_status = "connected"
    except RedisError:
        redis_status = "disconnected (degraded mode)"

    return {
        "status": "healthy",
        "service": current_settings.app_name,
        "environment": current_settings.environment,
        "database": db_status,
        "redis": redis_status,
    }