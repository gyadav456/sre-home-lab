# Technology Stack - Latest Stable Versions (Feb 2026)

## Runtime & Infrastructure
- **Python**: `3.13-slim` (Latest Stable - Released Oct 2024)
- **PostgreSQL**: `17-alpine` (Latest Stable - Released Nov 2025)

## Core Framework
- **FastAPI**: `0.128.0` (Released Dec 2025)
- **Uvicorn**: `0.40.0` (Released Dec 2025)

## Database & ORM
- **SQLModel**: `0.0.32` (Latest - Feb 2026)
- **Pydantic**: `2.12.5` (Released Nov 2025)
- **AsyncPG**: `0.29.0` (PostgreSQL async driver)
- **AIOSQLite**: `0.19.0` (SQLite async driver)

## Authentication & Security
- **python-jose**: `3.3.0` (JWT handling)
- **passlib**: `1.7.4` (Password hashing)
- **bcrypt**: `4.0.1` (Pinned for passlib compatibility)

## Observability
- **Structlog**: `25.5.0` (Latest - Oct 2025)
- **asgi-correlation-id**: `4.3.0` (Request tracing)

## Additional
- **python-multipart**: `0.0.9` (Form data handling)
- **requests**: `2.31.0` (HTTP client)
- **websockets**: `12.0` (WebSocket support)

## Deployment Configuration
All versions are configured in:
- `requirements.txt` - Python dependencies
- `Dockerfile` - Python 3.13-slim base image
- `docker-compose.yml` - PostgreSQL 17-alpine

## Compatibility Notes
- All packages are compatible with Python 3.13
- Pydantic v2 is used (required for SQLModel 0.0.32)
- bcrypt pinned to 4.0.1 for passlib compatibility
