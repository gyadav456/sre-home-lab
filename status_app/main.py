"""
Status App - Local Status + Incident Management Web App
FastAPI backend with WebSocket support for real-time updates
"""
import asyncio
from contextlib import asynccontextmanager
from datetime import datetime, timedelta
from typing import List, Optional, Set

import structlog
from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect, Depends, status
from fastapi.security import OAuth2PasswordRequestForm
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi.encoders import jsonable_encoder

from models import (
    Incident, IncidentCreate, IncidentUpdate, IncidentStatus, IncidentSeverity,
    ServiceStatus, Metric, MetricType, WSMessage, WSMessageType, User, Token
)
from database import db, init_db, close_db
from monitor import monitor
from auth import (
    create_access_token, get_current_active_user,
    verify_password, get_password_hash
)
import config

from asgi_correlation_id import CorrelationIdMiddleware
import logging_config
import otel_config

# ============================================================================
# LOGGING CONFIGURATION
# ============================================================================

logging_config.configure_logging()
logger = structlog.get_logger(__name__)


# ============================================================================
# WEBSOCKET CONNECTION MANAGER
# ============================================================================

class ConnectionManager:
    def __init__(self):
        self.active_connections: Set[WebSocket] = set()

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.add(websocket)
        logger.info("websocket_connected", total_connections=len(self.active_connections))

    def disconnect(self, websocket: WebSocket):
        self.active_connections.discard(websocket)
        logger.info("websocket_disconnected", total_connections=len(self.active_connections))

    async def broadcast(self, message: WSMessage):
        """Broadcast message to all connected clients"""
        disconnected = set()
        for connection in self.active_connections:
            try:
                await connection.send_json(jsonable_encoder(message))
            except Exception as e:
                logger.error("websocket_send_failed", error=str(e))
                disconnected.add(connection)
        
        # Clean up disconnected clients
        for conn in disconnected:
            self.disconnect(conn)


manager = ConnectionManager()


# ============================================================================
# APPLICATION LIFECYCLE
# ============================================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager"""
    logger.info("app_startup_start")
    
    # Initialize database
    await init_db()
    
    # Create default admin user
    try:
        admin = await db.get_user("admin")
        if not admin:
            hashed = get_password_hash("admin")
            await db.create_user(User(username="admin", hashed_password=hashed))
            logger.info("admin_user_created")
    except Exception as e:
        logger.error("admin_creation_failed", error=str(e))
    
    # Start service monitor
    await monitor.start()
    
    # Start status broadcast task
    broadcast_task = asyncio.create_task(broadcast_status_updates())
    
    logger.info("app_startup_complete", port=config.PORT)
    
    yield
    
    # Shutdown
    logger.info("app_shutdown_start")
    broadcast_task.cancel()
    await monitor.stop()
    await close_db()
    logger.info("app_shutdown_complete")


app = FastAPI(
    title="Status App",
    description="Local Status + Incident Management for SRE Operations",
    version="1.0.0",
    lifespan=lifespan
)

# Add middleware for request metrics/logging (Tracing)
app.add_middleware(CorrelationIdMiddleware)

# Configure OpenTelemetry (Jaeger + Prometheus)
otel_config.configure_opentelemetry(app)


# ============================================================================
# BACKGROUND TASKS
# ============================================================================

async def broadcast_status_updates():
    """Periodically broadcast service status to all connected clients"""
    while True:
        try:
            await asyncio.sleep(5)  # Broadcast every 5 seconds
            
            if manager.active_connections:
                statuses = monitor.get_all_statuses()
                message = WSMessage(
                    type=WSMessageType.SERVICE_STATUS_UPDATE,
                    data={"services": [s.dict() for s in statuses]}
                )
                await manager.broadcast(message)
        
        except asyncio.CancelledError:
            break
        except Exception as e:
            logger.error("broadcast_error", error=str(e))


# ============================================================================
# AUTH ENDPOINTS
# ============================================================================

@app.post("/token", response_model=Token)
async def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends()):
    user = await db.get_user(form_data.username)
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token_expires = timedelta(minutes=config.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.username}, expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer"}


# ============================================================================
# API ENDPOINTS - INCIDENTS
# ============================================================================

@app.post("/api/incidents", response_model=Incident, status_code=201)
async def create_incident(
    incident: IncidentCreate,
    current_user: User = Depends(get_current_active_user)
):
    """Create a new incident (Protected)"""
    try:
        new_incident = await db.create_incident(
            title=incident.title,
            description=incident.description,
            severity=incident.severity,
            affected_services=incident.affected_services,
            auto_created=False
        )
        
        # Broadcast to connected clients
        message = WSMessage(
            type=WSMessageType.INCIDENT_CREATED,
            data={"incident": new_incident.dict()}
        )
        await manager.broadcast(message)
        
        logger.info("incident_created", incident_id=new_incident.id, severity=incident.severity, user=current_user.username)
        return new_incident
    
    except Exception as e:
        logger.error("create_incident_failed", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to create incident")


@app.get("/api/incidents", response_model=List[Incident])
async def list_incidents(
    status: Optional[IncidentStatus] = None,
    severity: Optional[IncidentSeverity] = None,
    limit: int = 100
):
    """List incidents with optional filters"""
    try:
        incidents = await db.list_incidents(status=status, severity=severity, limit=limit)
        return incidents
    except Exception as e:
        logger.error("list_incidents_failed", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to list incidents")


@app.get("/api/incidents/active", response_model=List[Incident])
async def get_active_incidents():
    """Get all active (non-resolved) incidents"""
    try:
        incidents = await db.get_active_incidents()
        return incidents
    except Exception as e:
        logger.error("get_active_incidents_failed", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to get active incidents")


@app.get("/api/incidents/{incident_id}", response_model=Incident)
async def get_incident(incident_id: int):
    """Get incident by ID"""
    incident = await db.get_incident(incident_id)
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")
    return incident


@app.patch("/api/incidents/{incident_id}", response_model=Incident)
async def update_incident(
    incident_id: int, 
    update: IncidentUpdate,
    current_user: User = Depends(get_current_active_user)
):
    """Update incident status or resolution notes (Protected)"""
    try:
        updated_incident = await db.update_incident(
            incident_id=incident_id,
            status=update.status,
            resolution_notes=update.resolution_notes
        )
        
        if not updated_incident:
            raise HTTPException(status_code=404, detail="Incident not found")
        
        # Broadcast update
        message = WSMessage(
            type=WSMessageType.INCIDENT_UPDATED,
            data={"incident": updated_incident.dict()}
        )
        await manager.broadcast(message)
        
        logger.info(
            "incident_updated",
            incident_id=incident_id,
            status=update.status,
            has_resolution=bool(update.resolution_notes)
        )
        return updated_incident
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error("update_incident_failed", incident_id=incident_id, error=str(e))
        raise HTTPException(status_code=500, detail="Failed to update incident")


# ============================================================================
# API ENDPOINTS - SERVICE STATUS
# ============================================================================

@app.get("/api/services", response_model=List[ServiceStatus])
async def get_all_services():
    """Get status of all services"""
    return monitor.get_all_statuses()


@app.get("/api/services/{service_name}", response_model=ServiceStatus)
async def get_service_status(service_name: str):
    """Get status of a specific service"""
    status = monitor.get_service_status(service_name)
    if not status:
        raise HTTPException(status_code=404, detail="Service not found")
    return status


# ============================================================================
# API ENDPOINTS - METRICS
# ============================================================================

@app.get("/api/metrics/{service_name}")
async def get_service_metrics(
    service_name: str,
    range: str = "1h",
    limit: int = 1000
):
    """Get metrics history from DB"""
    now = datetime.utcnow()
    
    if range == "6h":
        start_time = now - timedelta(hours=6)
    elif range == "24h":
        start_time = now - timedelta(hours=24)
    elif range == "7d":
        start_time = now - timedelta(days=7)
    else: # Default 1h
        start_time = now - timedelta(hours=1)
        
    metrics = await db.get_metrics_history(service_name, start_time, now)
    
    # Downsample if needed
    if len(metrics) > limit:
        step = len(metrics) // limit
        metrics = metrics[::step]
        
    return metrics


# ============================================================================
# WEBSOCKET ENDPOINT
# ============================================================================

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for real-time updates"""
    await manager.connect(websocket)
    
    try:
        # Send initial data
        statuses = monitor.get_all_statuses()
        active_incidents = await db.get_active_incidents()
        
        initial_message = {
            "type": "initial_data",
            "data": {
                "services": [s.dict() for s in statuses],
                "active_incidents": [i.dict() for i in active_incidents]
            }
        }
        await websocket.send_json(jsonable_encoder(initial_message))
        
        # Keep connection alive
        while True:
            # Wait for client messages (ping/pong)
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text("pong")
    
    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception as e:
        logger.error("websocket_error", error=str(e))
        manager.disconnect(websocket)


# ============================================================================
# HEALTH CHECK
# ============================================================================

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "monitored_services": len(config.SERVICES),
        "active_connections": len(manager.active_connections)
    }


@app.get("/metrics")
async def metrics():
    """Prometheus metrics endpoint"""
    from prometheus_client import generate_latest, CONTENT_TYPE_LATEST
    from fastapi.responses import Response
    
    return Response(
        content=generate_latest(),
        media_type=CONTENT_TYPE_LATEST
    )


# ============================================================================
# STATIC FILES & ROOT
# ============================================================================

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/")
async def root():
    """Serve the main UI"""
    return FileResponse("static/index.html")


# ============================================================================
# MAIN ENTRY POINT
# ============================================================================

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=config.HOST,
        port=config.PORT,
        reload=True,
        log_level="info"
    )
