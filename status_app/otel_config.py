"""
OpenTelemetry Configuration for Status App
Configures distributed tracing (Jaeger) and metrics (Prometheus)
"""
import os
from opentelemetry import trace, metrics
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
from opentelemetry.sdk.resources import Resource, SERVICE_NAME, SERVICE_VERSION
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.exporter.prometheus import PrometheusMetricReader
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentation
from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentation
from opentelemetry.instrumentation.requests import RequestsInstrumentation
from prometheus_client import start_http_server, Counter, Gauge, Histogram
import structlog

logger = structlog.get_logger(__name__)

# Custom Prometheus Metrics
INCIDENTS_TOTAL = Counter(
    'incidents_total',
    'Total number of incidents',
    ['severity', 'status']
)

INCIDENTS_CREATED = Counter(
    'incidents_created_total',
    'Total incidents created',
    ['severity', 'auto_created']
)

INCIDENTS_RESOLVED = Counter(
    'incidents_resolved_total',
    'Total incidents resolved',
    ['severity']
)

SERVICE_HEALTH_STATUS = Gauge(
    'service_health_status',
    'Service health status (0=down, 1=degraded, 2=healthy)',
    ['service_name']
)

SERVICE_CHECK_DURATION = Histogram(
    'service_check_duration_seconds',
    'Service health check duration',
    ['service_name']
)

WEBSOCKET_CONNECTIONS = Gauge(
    'websocket_connections_active',
    'Active WebSocket connections'
)


def configure_opentelemetry(app):
    """
    Configure OpenTelemetry for the FastAPI application
    """
    # Service resource
    resource = Resource(attributes={
        SERVICE_NAME: "status-app",
        SERVICE_VERSION: "1.0.0",
        "deployment.environment": os.getenv("ENVIRONMENT", "development")
    })
    
    # Configure Tracing
    jaeger_endpoint = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://jaeger:4317")
    
    try:
        # Tracer Provider
        tracer_provider = TracerProvider(resource=resource)
        
        # OTLP Exporter for Jaeger
        otlp_exporter = OTLPSpanExporter(
            endpoint=jaeger_endpoint,
            insecure=True  # Use insecure for local development
        )
        
        # Batch Span Processor
        span_processor = BatchSpanProcessor(otlp_exporter)
        tracer_provider.add_span_processor(span_processor)
        
        # Set global tracer provider
        trace.set_tracer_provider(tracer_provider)
        
        logger.info("opentelemetry_tracing_configured", endpoint=jaeger_endpoint)
    except Exception as e:
        logger.error("opentelemetry_tracing_failed", error=str(e))
    
    # Configure Metrics
    try:
        # Prometheus Metric Reader
        prometheus_reader = PrometheusMetricReader()
        
        # Meter Provider
        meter_provider = MeterProvider(
            resource=resource,
            metric_readers=[prometheus_reader]
        )
        
        # Set global meter provider
        metrics.set_meter_provider(meter_provider)
        
        logger.info("opentelemetry_metrics_configured")
    except Exception as e:
        logger.error("opentelemetry_metrics_failed", error=str(e))
    
    # Auto-instrument FastAPI
    try:
        FastAPIInstrumentation().instrument_app(app)
        logger.info("fastapi_instrumentation_enabled")
    except Exception as e:
        logger.error("fastapi_instrumentation_failed", error=str(e))
    
    # Auto-instrument SQLAlchemy (will be applied when engine is created)
    try:
        SQLAlchemyInstrumentation().instrument()
        logger.info("sqlalchemy_instrumentation_enabled")
    except Exception as e:
        logger.error("sqlalchemy_instrumentation_failed", error=str(e))
    
    # Auto-instrument Requests library
    try:
        RequestsInstrumentation().instrument()
        logger.info("requests_instrumentation_enabled")
    except Exception as e:
        logger.error("requests_instrumentation_failed", error=str(e))


def get_tracer(name: str):
    """Get a tracer instance"""
    return trace.get_tracer(name)


def get_meter(name: str):
    """Get a meter instance"""
    return metrics.get_meter(name)
