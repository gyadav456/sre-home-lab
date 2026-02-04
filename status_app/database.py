"""
Database layer using SQLModel and AsyncIO
"""
from typing import List, Optional
from datetime import datetime, timedelta
import json

from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker
from sqlmodel import SQLModel, select, col
from models import Incident, IncidentCreate, IncidentStatus, IncidentSeverity, MetricRecord, User
import config

engine = create_async_engine(config.DATABASE_URL, echo=False, future=True)

async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)

async def get_session() -> AsyncSession:
    async_session = sessionmaker(
        engine, class_=AsyncSession, expire_on_commit=False
    )
    async with async_session() as session:
        yield session

class DBService:
    """
    Wrapper service to handle database operations using SQLModel.
    Maintains compatibility with previous IncidentDB interface where possible.
    """
    def __init__(self):
        self.engine = engine

    async def create_incident(
        self,
        title: str,
        description: str,
        severity: IncidentSeverity,
        affected_services: List[str],
        auto_created: bool = False
    ) -> Incident:
        async with AsyncSession(self.engine) as session:
            incident = Incident(
                title=title,
                description=description,
                severity=severity,
                affected_services=affected_services,
                auto_created=auto_created,
                status=IncidentStatus.OPEN,
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            )
            session.add(incident)
            await session.commit()
            await session.refresh(incident)
            return incident

    async def get_incident(self, incident_id: int) -> Optional[Incident]:
        async with AsyncSession(self.engine) as session:
            return await session.get(Incident, incident_id)

    async def list_incidents(
        self,
        status: Optional[IncidentStatus] = None,
        severity: Optional[IncidentSeverity] = None,
        limit: int = 100
    ) -> List[Incident]:
        async with AsyncSession(self.engine) as session:
            query = select(Incident)
            if status:
                query = query.where(Incident.status == status)
            if severity:
                query = query.where(Incident.severity == severity)
            
            query = query.order_by(col(Incident.created_at).desc()).limit(limit)
            results = await session.execute(query)
            return results.scalars().all()

    async def update_incident(
        self,
        incident_id: int,
        status: Optional[IncidentStatus] = None,
        resolution_notes: Optional[str] = None
    ) -> Optional[Incident]:
        async with AsyncSession(self.engine) as session:
            incident = await session.get(Incident, incident_id)
            if not incident:
                return None
            
            incident.updated_at = datetime.utcnow()
            if status:
                incident.status = status
                if status == IncidentStatus.RESOLVED:
                    incident.resolved_at = datetime.utcnow()
            
            if resolution_notes is not None:
                incident.resolution_notes = resolution_notes
            
            session.add(incident)
            await session.commit()
            await session.refresh(incident)
            return incident

    async def get_active_incidents(self) -> List[Incident]:
        async with AsyncSession(self.engine) as session:
            query = select(Incident).where(Incident.status != IncidentStatus.RESOLVED)
            query = query.order_by(col(Incident.severity).asc(), col(Incident.created_at).desc())
            results = await session.execute(query)
            return results.scalars().all()

    async def save_metric(
        self,
        service_name: str,
        latency: float,
        error_rate: float,
        status: str,
        cpu: float = 0.0,
        memory: float = 0.0
    ):
        async with AsyncSession(self.engine) as session:
            metric = MetricRecord(
                service_name=service_name,
                timestamp=datetime.utcnow(),
                latency_ms=latency,
                error_rate=error_rate,
                status=status,
                cpu_usage=cpu,
                memory_usage=memory
            )
            session.add(metric)
            await session.commit()

    async def get_metrics_history(
        self,
        service_name: str,
        start_time: datetime,
        end_time: datetime
    ) -> List[dict]:
        async with AsyncSession(self.engine) as session:
            query = select(MetricRecord).where(
                MetricRecord.service_name == service_name,
                MetricRecord.timestamp >= start_time,
                MetricRecord.timestamp <= end_time
            ).order_by(MetricRecord.timestamp.asc())
            
            results = await session.execute(query)
            metrics = results.scalars().all()
            
            # Return as dicts for compatibility
            return [m.dict() for m in metrics]

    async def get_user(self, username: str) -> Optional[User]:
        async with AsyncSession(self.engine) as session:
            return await session.get(User, username)

    async def create_user(self, user: User) -> User:
        async with AsyncSession(self.engine) as session:
            session.add(user)
            await session.commit()
            await session.refresh(user)
            return user

# Global database instance
db = DBService()

async def close_db():
    await engine.dispose()
