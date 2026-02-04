# OpenTelemetry Observability Stack - Quick Start Guide

## 🎯 What You Get

Your SRE Lab now includes enterprise-grade observability with:
- **Jaeger** (http://localhost:16686) - Distributed tracing
- **Prometheus** (http://localhost:9090) - Metrics collection
- **Grafana** (http://localhost:3000) - Unified dashboards

## 🚀 Quick Start

### 1. Start the Full Stack

```bash
cd /Users/gaurav/Desktop/sre-lab/sre-home-lab
docker-compose up --build
```

This starts 8 containers:
- `app` - Status App (port 9000)
- `db` - PostgreSQL (port 5432)
- `jaeger` - Tracing backend (ports 16686, 4317, 4318)
- `prometheus` - Metrics storage (port 9090)
- `grafana` - Dashboards (port 3000)
- `service-a`, `service-b`, `service-c`, `service-d` - Mock services

### 2. Access the Dashboards

| Service | URL | Credentials |
|---------|-----|-------------|
| **Status App** | http://localhost:9000 | admin/admin |
| **Jaeger UI** | http://localhost:16686 | No auth |
| **Prometheus** | http://localhost:9090 | No auth |
| **Grafana** | http://localhost:3000 | admin/admin |

### 3. Generate Some Traffic

1. **Login** to Status App (http://localhost:9000)
2. **Create incidents** via the UI
3. **Trigger failures** by stopping a service:
   ```bash
   docker stop service-a
   ```
4. **Restart** the service:
   ```bash
   docker start service-a
   ```

## 📊 Exploring Observability

### Jaeger - Distributed Tracing

**URL:** http://localhost:16686

**What to do:**
1. Select **Service:** `status-app`
2. Click **Find Traces**
3. Click on any trace to see the full request flow
4. Observe spans for:
   - HTTP requests (FastAPI auto-instrumentation)
   - Database queries (SQLAlchemy auto-instrumentation)
   - Custom business logic

**Key Features:**
- See exact request paths through your system
- Identify slow database queries
- Correlate errors with specific requests
- Understand service dependencies

### Prometheus - Metrics

**URL:** http://localhost:9090

**Sample Queries:**

```promql
# HTTP request rate
rate(http_requests_total[1m])

# Request duration (p95)
histogram_quantile(0.95, rate(http_request_duration_seconds_bucket[5m]))

# Active WebSocket connections
websocket_connections_active

# Total incidents by severity
sum by (severity) (incidents_total)

# Service health status
service_health_status

# Incident creation rate
rate(incidents_created_total[5m])
```

**What to do:**
1. Go to **Graph** tab
2. Enter a query from above
3. Click **Execute**
4. Switch between **Graph** and **Table** views

### Grafana - Unified Dashboards

**URL:** http://localhost:3000
**Login:** admin/admin

**Pre-built Dashboard:**
1. Go to **Dashboards** → **Browse**
2. Open **Status App - SRE Dashboard**

**Dashboard Panels:**
- HTTP Request Rate
- HTTP Request Duration (p95)
- Active WebSocket Connections
- Total Incidents
- Incidents by Severity (pie chart)
- Service Health Status
- Service Check Duration
- Incidents Created Rate
- Incidents Resolved Rate

**Explore Traces from Grafana:**
1. Click on any metric data point
2. Select **Explore** → **Jaeger**
3. View related traces for that time period

## 🔍 Custom Metrics Available

### Application Metrics

| Metric | Type | Description |
|--------|------|-------------|
| `http_requests_total` | Counter | Total HTTP requests by endpoint, method, status |
| `http_request_duration_seconds` | Histogram | Request latency distribution |
| `websocket_connections_active` | Gauge | Current WebSocket connections |
| `incidents_total` | Counter | Total incidents by severity, status |
| `incidents_created_total` | Counter | New incidents created (by severity, auto_created) |
| `incidents_resolved_total` | Counter | Resolved incidents (by severity) |
| `service_health_status` | Gauge | Service health (0=down, 1=degraded, 2=healthy) |
| `service_check_duration_seconds` | Histogram | Health check latency |

### OpenTelemetry Auto-Instrumentation

**FastAPI:**
- All HTTP endpoints automatically traced
- Request/response metadata captured
- Error tracking

**SQLAlchemy:**
- Database queries traced
- Query duration measured
- Connection pool metrics

**Requests Library:**
- Outbound HTTP calls traced
- Service-to-service communication visible

## 🎓 Learning Exercises

### Beginner

1. **View a Trace:**
   - Create an incident via UI
   - Find the trace in Jaeger
   - Identify all spans (HTTP → Auth → Database)

2. **Query Metrics:**
   - Open Prometheus
   - Run: `rate(http_requests_total[1m])`
   - Observe request rate changes

3. **Use Grafana Dashboard:**
   - Open pre-built dashboard
   - Create an incident
   - Watch metrics update in real-time

### Intermediate

4. **Correlate Logs with Traces:**
   - Check `docker logs status-app`
   - Find a correlation ID in logs
   - Search for that trace ID in Jaeger

5. **Create Custom Dashboard:**
   - Add a new panel in Grafana
   - Query: `sum(rate(incidents_created_total[5m])) by (severity)`
   - Visualize incident creation trends

6. **Analyze Slow Requests:**
   - Query: `histogram_quantile(0.99, rate(http_request_duration_seconds_bucket[5m]))`
   - Identify p99 latency spikes
   - Find corresponding traces in Jaeger

### Advanced

7. **Service Dependency Graph:**
   - In Jaeger, go to **System Architecture**
   - View service call graph
   - Identify bottlenecks

8. **Set Up Alerts:**
   - Create `prometheus/alerts.yml`
   - Define alert rules (e.g., high error rate)
   - Configure AlertManager

9. **Trace Sampling:**
   - Modify `otel_config.py`
   - Implement probabilistic sampling
   - Reduce trace volume for high-traffic scenarios

## 🛠️ Configuration

### Environment Variables

**Status App:**
```yaml
OTEL_EXPORTER_OTLP_ENDPOINT: http://jaeger:4317
ENVIRONMENT: production
```

### Prometheus Scrape Targets

Edit `prometheus.yml` to add more services:
```yaml
scrape_configs:
  - job_name: 'my-new-service'
    static_configs:
      - targets: ['my-service:8080']
```

### Grafana Datasources

Auto-configured via `grafana/provisioning/datasources/datasources.yml`:
- Prometheus (default)
- Jaeger

## 📈 Production Best Practices

### Trace Sampling
For high-volume production, implement sampling:
```python
# In otel_config.py
from opentelemetry.sdk.trace.sampling import TraceIdRatioBased

tracer_provider = TracerProvider(
    resource=resource,
    sampler=TraceIdRatioBased(0.1)  # Sample 10% of traces
)
```

### Metric Cardinality
Avoid high-cardinality labels:
- ❌ Bad: `user_id`, `request_id`
- ✅ Good: `severity`, `status`, `service_name`

### Retention Policies
Configure in `prometheus.yml`:
```yaml
global:
  storage.tsdb.retention.time: 15d
  storage.tsdb.retention.size: 10GB
```

## 🔧 Troubleshooting

### Jaeger Not Receiving Traces

**Check:**
```bash
docker logs jaeger
docker logs status-app | grep opentelemetry
```

**Fix:**
- Ensure `OTEL_EXPORTER_OTLP_ENDPOINT` is set correctly
- Verify Jaeger is running: `docker ps | grep jaeger`

### Prometheus Not Scraping

**Check:**
```bash
# Open Prometheus UI
http://localhost:9090/targets
```

**Fix:**
- Verify service names in `prometheus.yml` match docker-compose
- Check `/metrics` endpoint: `curl http://localhost:9000/metrics`

### Grafana Dashboard Empty

**Check:**
- Datasources configured: **Configuration** → **Data Sources**
- Query syntax correct
- Time range appropriate

**Fix:**
- Restart Grafana: `docker restart grafana`
- Check provisioning: `docker logs grafana`

## 📚 Additional Resources

### OpenTelemetry
- [Official Docs](https://opentelemetry.io/docs/)
- [Python SDK](https://opentelemetry-python.readthedocs.io/)

### Jaeger
- [Getting Started](https://www.jaegertracing.io/docs/latest/getting-started/)
- [Architecture](https://www.jaegertracing.io/docs/latest/architecture/)

### Prometheus
- [Query Language](https://prometheus.io/docs/prometheus/latest/querying/basics/)
- [Best Practices](https://prometheus.io/docs/practices/naming/)

### Grafana
- [Dashboard Guide](https://grafana.com/docs/grafana/latest/dashboards/)
- [Explore Mode](https://grafana.com/docs/grafana/latest/explore/)

## 🎯 Next Steps

1. **Add Custom Spans:**
   ```python
   from otel_config import get_tracer
   
   tracer = get_tracer(__name__)
   
   with tracer.start_as_current_span("my_operation"):
       # Your code here
       pass
   ```

2. **Create Alerts:**
   - Set up AlertManager
   - Define alert rules for SLOs
   - Integrate with Slack/PagerDuty

3. **Advanced Dashboards:**
   - Create role-specific views (Dev, SRE, Business)
   - Add SLO tracking panels
   - Implement error budget visualization

---

**Your SRE Lab is now enterprise-ready with full observability! 🚀**
