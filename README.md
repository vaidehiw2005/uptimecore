# UptimeCore — API Uptime & Latency Monitoring Service

A production-structured REST API and live monitoring dashboard built with **FastAPI**, **PostgreSQL**, **Redis**, **Docker**, and **GitHub Actions CI/CD**.

## 🚀 Live Demo
- **Live Monitoring Dashboard:** [https://uptimecore.onrender.com/](https://uptimecore.onrender.com/)
- **Interactive Swagger API Docs:** [https://uptimecore.onrender.com/docs](https://uptimecore.onrender.com/docs)
- **System Health Check:** [https://uptimecore.onrender.com/health](https://uptimecore.onrender.com/health)

*(Tip: Register a demo account on the dashboard, add `https://api.github.com`, click **Ping All Now**, and click **Refresh Stats** within 30s to observe the `X-Cache: HIT` badge from Redis.)*

---

## Architecture & Engineering Highlights
- **Concurrent HTTP Ping Engine (`httpx` + `asyncio.gather`):** Pings all user-registered endpoints concurrently and logs HTTP status codes, monotonic latency (`time.perf_counter()`), and availability to PostgreSQL.
- **PostgreSQL Analytics (`SQLAlchemy` + Raw SQL):** Computes per-monitor uptime percentages (`COUNT(*) FILTER (WHERE is_up = TRUE)`), average latency, and latest check status in a single `LEFT JOIN` query.
- **Redis Cache-Aside & Rate Limiting:** Caches `/monitors/summary` responses for 30s (`X-Cache: HIT / MISS`) with automatic cache invalidation on writes, plus fixed-window IP rate limiting (`429 Too Many Requests`) on login and bulk-ping endpoints.
- **Stateless JWT Security:** `bcrypt` password hashing, `PyJWT` bearer tokens, and strict user-scoped queries preventing IDOR vulnerabilities.
- **DevOps & Cloud Ready:** Multi-service `docker-compose.yml`, non-root `python:3.12-slim` `Dockerfile`, automated `pytest` + Docker build checks via GitHub Actions, and cloud deployment on Render, Neon (PostgreSQL), and Upstash (Redis).

---

## Tech Stack
- **Backend:** Python 3.12, FastAPI, Pydantic v2, httpx
- **Database:** PostgreSQL, SQLAlchemy 2.0, Psycopg 3
- **Caching & Rate Limiting:** Redis
- **Authentication:** PyJWT, bcrypt
- **DevOps & Testing:** Docker, Docker Compose, pytest, GitHub Actions CI/CD

---

## Quick Start (Docker Compose)
```bash
docker compose up --build