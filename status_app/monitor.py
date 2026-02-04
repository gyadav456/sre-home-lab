"""
Service monitoring engine
Polls services for health and auto-creates incidents on failures
"""
import asyncio
import time
import random
import statistics
from datetime import datetime
from typing import Dict, List, Optional
from collections import deque, defaultdict

import httpx
import structlog

from models import ServiceStatus, ServiceHealth, IncidentSeverity, Metric, MetricType, IncidentStatus
from database import db
import config
import models

logger = structlog.get_logger(__name__)


class ServiceMonitor:
    def __init__(self):
        self.service_statuses: Dict[str, ServiceStatus] = {}
        self.metrics_history: Dict[str, deque] = defaultdict(lambda: deque(maxlen=720))  # 1 hour at 5s intervals
        self.http_client: Optional[httpx.AsyncClient] = None
        self._monitoring_task: Optional[asyncio.Task] = None
        self._incident_created_for: Dict[str, int] = {}  # service_name -> incident_id
        
        # Simulated resource usage (random walk)
        self._resource_usage: Dict[str, Dict[str, float]] = defaultdict(
            lambda: {"cpu": random.uniform(20, 40), "memory": random.uniform(30, 60)}
        )

    async def start(self):
        """Start monitoring services"""
        self.http_client = httpx.AsyncClient(timeout=config.HEALTH_CHECK_TIMEOUT)
        
        # Initialize service statuses
        for service_name in config.SERVICES.keys():
            self.service_statuses[service_name] = ServiceStatus(
                name=service_name,
                health=ServiceHealth.UNKNOWN,
                last_check=datetime.utcnow(),
                consecutive_failures=0
            )
        
        # Start monitoring loop
        self._monitoring_task = asyncio.create_task(self._monitor_loop())
        logger.info("service_monitor_started", services=list(config.SERVICES.keys()))

    async def stop(self):
        """Stop monitoring services"""
        if self._monitoring_task:
            self._monitoring_task.cancel()
            try:
                await self._monitoring_task
            except asyncio.CancelledError:
                pass
        
        if self.http_client:
            await self.http_client.aclose()
        
        logger.info("service_monitor_stopped")

    async def _monitor_loop(self):
        """Main monitoring loop"""
        while True:
            try:
                await self._check_all_services()
                await asyncio.sleep(config.POLL_INTERVAL_SECONDS)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error("monitor_loop_error", error=str(e))
                await asyncio.sleep(config.POLL_INTERVAL_SECONDS)

    async def _check_all_services(self):
        """Check health of all services"""
        tasks = [
            self._check_service(service_name, url)
            for service_name, url in config.SERVICES.items()
        ]
        await asyncio.gather(*tasks, return_exceptions=True)

    async def _check_service(self, service_name: str, base_url: str):
        """Check health of a single service"""
        start_time = time.perf_counter()
        now = datetime.utcnow()
        cpu = 0.0
        memory = 0.0
        
        try:
            # Try to hit /health endpoint
            health_url = f"{base_url}/health"
            response = await self.http_client.get(health_url)
            latency_ms = (time.perf_counter() - start_time) * 1000
            
            # Parse resource usage from response if available
            if response.status_code == 200:
                try:
                    data = response.json()
                    if isinstance(data, dict):
                        cpu = data.get("cpu_usage", self._simulate_resource(service_name, "cpu"))
                        memory = data.get("memory_usage", self._simulate_resource(service_name, "memory"))
                except:
                    # Fallback to simulation
                    cpu = self._simulate_resource(service_name, "cpu")
                    memory = self._simulate_resource(service_name, "memory")
                
                # Service is healthy
                await self._record_success(service_name, latency_ms, now, cpu, memory)
            else:
                # Service returned non-200
                await self._record_failure(
                    service_name,
                    now,
                    f"Health check returned {response.status_code}",
                    0.0, 0.0 # No resources on failure
                )
        
        except httpx.TimeoutException:
            await self._record_failure(service_name, now, "Health check timed out", 0.0, 0.0)
        
        except httpx.ConnectError:
            await self._record_failure(service_name, now, "Connection refused", 0.0, 0.0)
        
        except Exception as e:
            await self._record_failure(service_name, now, f"Error: {str(e)}", 0.0, 0.0)

    def _simulate_resource(self, service_name: str, resource: str) -> float:
        """Simulate resource usage with random walk"""
        current = self._resource_usage[service_name][resource]
        delta = random.uniform(-5, 5)
        new_val = max(0, min(100, current + delta))
        self._resource_usage[service_name][resource] = new_val
        return round(new_val, 1)

    async def _record_success(self, service_name: str, latency_ms: float, timestamp: datetime, cpu: float, memory: float):
        """Record successful health check"""
        status = self.service_statuses[service_name]
        
        # Update status
        previous_health = status.health
        status.health = ServiceHealth.HEALTHY
        status.latency_ms = round(latency_ms, 2)
        status.last_check = timestamp
        status.last_success = timestamp
        status.consecutive_failures = 0
        status.message = None
        
        status.cpu_usage = cpu
        status.memory_usage = memory
        
        # Calculate stats
        self.metrics_history[service_name].append(Metric(
            service=service_name,
            metric_type=MetricType.LATENCY_P95,
            value=latency_ms,
            timestamp=timestamp
        ))
        
        stats = self._calculate_stats(service_name)
        status.p50_latency_ms = round(stats["p50"], 2)
        status.p99_latency_ms = round(stats["p99"], 2)
        
        # Save to DB
        await db.save_metric(
            service_name=service_name,
            latency=latency_ms,
            error_rate=0.0, # Healthy = 0% error rate for this check
            status="healthy",
            cpu=cpu,
            memory=memory
        )
        
        # If service recovered, resolve auto-created incident
        if previous_health == ServiceHealth.DOWN and service_name in self._incident_created_for:
            incident_id = self._incident_created_for[service_name]
            await db.update_incident(
                incident_id,
                status=models.IncidentStatus.RESOLVED,
                resolution_notes=f"Service {service_name} recovered automatically"
            )
            del self._incident_created_for[service_name]
            logger.info("service_recovered", service=service_name, incident_id=incident_id)
        
        logger.info(
            "health_check_success",
            service=service_name,
            latency_ms=round(latency_ms, 2),
            p99_ms=status.p99_latency_ms
        )

    async def _record_failure(self, service_name: str, timestamp: datetime, message: str, cpu: float, memory: float):
        """Record failed health check"""
        status = self.service_statuses[service_name]
        
        status.consecutive_failures += 1
        status.last_check = timestamp
        status.message = message
        
        status.cpu_usage = cpu
        status.memory_usage = memory
        status.p50_latency_ms = None
        status.p99_latency_ms = None
        
        # Save to DB
        await db.save_metric(
            service_name=service_name,
            latency=0.0,
            error_rate=100.0, # Failure = 100% error rate
            status="down",
            cpu=cpu,
            memory=memory
        )
        
        # Determine health based on consecutive failures
        if status.consecutive_failures >= 3:
            previous_health = status.health
            status.health = ServiceHealth.DOWN
            
            # Auto-create incident if service just went down
            if previous_health != ServiceHealth.DOWN and service_name not in self._incident_created_for:
                incident = await db.create_incident(
                    title=f"{service_name} is DOWN",
                    description=f"Service {service_name} failed health checks. Last error: {message}",
                    severity=IncidentSeverity.P1,
                    affected_services=[service_name],
                    auto_created=True
                )
                self._incident_created_for[service_name] = incident.id
                logger.warning(
                    "auto_incident_created",
                    service=service_name,
                    incident_id=incident.id,
                    consecutive_failures=status.consecutive_failures
                )
        
        elif status.consecutive_failures >= 1:
            status.health = ServiceHealth.DEGRADED
        
        logger.warning(
            "health_check_failed",
            service=service_name,
            consecutive_failures=status.consecutive_failures,
            message=message
        )

    def _calculate_stats(self, service_name: str) -> Dict[str, float]:
        """Calculate p50 and p99 latency from history"""
        history = list(self.metrics_history[service_name])
        if not history:
            return {"p50": 0.0, "p99": 0.0}
        
        values = sorted([m.value for m in history])
        if not values:
            return {"p50": 0.0, "p99": 0.0}
            
        n = len(values)
        p50 = values[int(n * 0.5)]
        p99 = values[int(n * 0.95)] # Using p95 as p99 approximation for small samples, or just use 0.99
        if n > 100:
             p99 = values[int(n * 0.99)]
        
        return {"p50": p50, "p99": p99}

    def get_service_status(self, service_name: str) -> Optional[ServiceStatus]:
        """Get current status of a service"""
        return self.service_statuses.get(service_name)

    def get_all_statuses(self) -> List[ServiceStatus]:
        """Get status of all services"""
        return list(self.service_statuses.values())

    def get_metrics(self, service_name: str, metric_type: MetricType, limit: int = 60) -> List[Metric]:
        """Get recent metrics for a service"""
        if service_name not in self.metrics_history:
            return []
        
        metrics = list(self.metrics_history[service_name])
        # Filter by metric type and return most recent
        filtered = [m for m in metrics if m.metric_type == metric_type]
        return filtered[-limit:]


# Global monitor instance
monitor = ServiceMonitor()
