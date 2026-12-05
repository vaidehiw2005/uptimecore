from fastapi import FastAPI, Depends
from app.config import Settings, get_settings
from app.routers import monitors

settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    description="API Uptime & Latency Monitoring Service",
    version="0.1.0",
)

app.include_router(monitors.router)


@app.get("/health", tags=["System"])
def health_check(current_settings: Settings = Depends(get_settings)):
    return {
        "status": "healthy",
        "service": current_settings.app_name,
        "environment": current_settings.environment,
    }