# UptimeCore — API Uptime & Latency Monitoring Service

A production-structured REST API and live monitoring dashboard built with **FastAPI**, **PostgreSQL**, **Redis**, **Docker**, and **GitHub Actions CI/CD**.

## Architecture & Engineering Highlights
- **Concurrent HTTP Ping Engine (`httpx` + `asyncio.gather`):** Pings all user-registered endpoints concurrently and logs HTTP status codes, monotonic latency (`time.perf_counter()`), and availability to PostgreSQL.
- **PostgreSQL Analytics (`SQLAlchemy` + Raw SQL):** Computes per-monitor uptime percentages (`COUNT(*) FILTER (WHERE is_up = TRUE)`), average latency, and latest check status in a single `LEFT JOIN` query.
- **Redis Cache-Aside & Rate Limiting:** Caches `/monitors/summary` responses for 30s (`X-Cache: HIT / MISS`) with automatic cache invalidation on writes, plus fixed-window IP rate limiting (`429 Too Many Requests`) on login and bulk-ping endpoints.
- **Stateless JWT Security:** `bcrypt` password hashing, `PyJWT` bearer tokens, and strict user-scoped queries preventing IDOR vulnerabilities.
- **DevOps Ready:** Multi-service `docker-compose.yml`, non-root `python:3.12-slim` `Dockerfile`, and automated `pytest` + Docker build checks via GitHub Actions.

## Quick Start (Docker Compose)
```bash
docker compose up --build