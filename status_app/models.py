"""
Data models for Status App
Refactored to use SQLModel for ORM and PostgreSQL support
"""
from datetime import datetime
from enum import Enum
from typing import Optional, List
from sqlmodel import SQLModel, Field, Column
from pydantic import BaseModel
from sqlalchemy import JSON

# ============================================================================
# ENUMS
# ============================================================================

class IncidentSeverity(str, Enum):
    P0 = "P0"  # Critical
    P1 = "P1"  # High
    P2 = "P2"  # Medium
    P3 = "P3"  # Low
    P4 = "P4"  # Info

class IncidentStatus(str, Enum):
    OPEN = "open"
    ACKNOWLEDGED = "acknowledged"
    INVESTIGATING = "investigating"
    RESOLVED = "resolved"

class ServiceHealth(str, Enum):
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    DOWN = "down"
    UNKNOWN = "unknown"

class MetricType(str, Enum):
    LATENCY_P50 = "latency_p50"
    LATENCY_P95 = "latency_p95"
    LATENCY_P99 = "latency_p99"
    ERROR_RATE = "error_rate"
    THROUGHPUT = "throughput"

# ============================================================================
# AUTH MODELS
# ============================================================================

class User(SQLModel, table=True):
    username: str = Field(primary_key=True)
    hashed_password: str
    disabled: bool = Field(default=False)

class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    username: Optional[str] = None

# ============================================================================
# INCIDENT MODELS
# ============================================================================

class IncidentBase(SQLModel):
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(min_length=1)
    severity: IncidentSeverity
    affected_services: List[str] = Field(default_factory=list, sa_column=Column(JSON))

class Incident(IncidentBase, table=True):
    __tablename__ = "incidents"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    status: IncidentStatus = Field(default=IncidentStatus.OPEN)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    resolved_at: Optional[datetime] = None
    resolution_notes: Optional[str] = None
    auto_created: bool = Field(default=False)

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }

class IncidentCreate(IncidentBase):
    pass

class IncidentUpdate(BaseModel):
    status: Optional[IncidentStatus] = None
    resolution_notes: Optional[str] = None

# ============================================================================
# METRICS MODELS (DB)
# ============================================================================

class MetricRecord(SQLModel, table=True):
    __tablename__ = "metrics"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    service_name: str = Field(index=True)
    timestamp: datetime = Field(index=True)
    latency_ms: Optional[float] = None
    error_rate: Optional[float] = None
    status: str
    cpu_usage: Optional[float] = None
    memory_usage: Optional[float] = None

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }

# ============================================================================
# API / SERVICE MODELS (Non-DB)
# ============================================================================

class ServiceStatus(BaseModel):
    name: str
    health: ServiceHealth
    latency_ms: Optional[float] = None
    error_rate: Optional[float] = None
    last_check: datetime
    last_success: Optional[datetime] = None
    consecutive_failures: int = 0
    circuit_breaker_open: bool = False
    message: Optional[str] = None
    
    # Advanced Metrics
    p50_latency_ms: Optional[float] = None
    p99_latency_ms: Optional[float] = None
    cpu_usage: Optional[float] = None
    memory_usage: Optional[float] = None

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }

class Metric(BaseModel):
    service: str
    metric_type: MetricType
    value: float
    timestamp: datetime

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }

# ============================================================================
# WEBSOCKET MESSAGES
# ============================================================================

class WSMessageType(str, Enum):
    SERVICE_STATUS_UPDATE = "service_status_update"
    INCIDENT_CREATED = "incident_created"
    INCIDENT_UPDATED = "incident_updated"
    METRICS_UPDATE = "metrics_update"

class WSMessage(BaseModel):
    type: WSMessageType
    data: dict

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }
