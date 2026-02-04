"""
Configuration for Status App
"""
import os

# Service endpoints to monitor
import json

# Service endpoints to monitor
# Allow overriding via environment variable for Docker/Cloud environments
_services_env = os.getenv("SERVICES_CONFIG")
if _services_env:
    try:
        SERVICES = json.loads(_services_env)
    except json.JSONDecodeError:
        print("Warning: Invalid JSON in SERVICES_CONFIG, using defaults")
        SERVICES = {
            "Service A": "http://localhost:8000",
            "Service B": "http://localhost:8001",
            "Service C": "http://localhost:8002",
            "Service D": "http://localhost:8003"
        }
else:
    SERVICES = {
        "Service A": "http://localhost:8000",
        "Service B": "http://localhost:8001",
        "Service C": "http://localhost:8002",
        "Service D": "http://localhost:8003"
    }

# Monitoring configuration
POLL_INTERVAL_SECONDS = 5
HEALTH_CHECK_TIMEOUT = 2.0


# Database
INCIDENT_DB_PATH = "incidents.db"
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite+aiosqlite:///./{INCIDENT_DB_PATH}")

# Security
SECRET_KEY = os.getenv("SECRET_KEY", "super-secret-key-change-me")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

# Server
PORT = 9000
HOST = "0.0.0.0"

# Metrics retention
METRICS_RETENTION_SECONDS = 3600  # Keep 1 hour of metrics in memory

