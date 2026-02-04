# How to Monitor Your Company's Microservices

## 🎯 Overview

This guide shows you how to adapt the SRE Lab to monitor your company's **real microservices** instead of the mock services. You'll get the same enterprise-grade observability (Jaeger, Prometheus, Grafana) for your production systems.

---

## 🚀 Quick Start (3 Steps)

### Step 1: Add Your Services to Docker Compose

Edit `docker-compose.yml`:

```yaml
services:
  # Keep the Status App
  app:
    build:
      context: ./status_app
    ports:
      - "9000:9000"
    environment:
      - DATABASE_URL=postgresql+asyncpg://postgres:postgres@db:5432/status_app
      - SECRET_KEY=your-secret-key
      - SERVICES_CONFIG={ "User API": "http://user-api:8080", "Payment Service": "http://payment-svc:3000", "Order Service": "http://order-svc:5000" }
      - OTEL_EXPORTER_OTLP_ENDPOINT=http://jaeger:4317
    depends_on:
      - db
      - jaeger
      - user-api
      - payment-svc
      - order-svc

  # Keep observability stack (db, jaeger, prometheus, grafana)
  db:
    image: postgres:17-alpine
    # ... existing config ...

  jaeger:
    image: jaegertracing/all-in-one:1.62
    # ... existing config ...

  prometheus:
    image: prom/prometheus:v3.1.0
    # ... existing config ...

  grafana:
    image: grafana/grafana:11.4.0
    # ... existing config ...

  # ADD YOUR REAL SERVICES HERE
  user-api:
    image: your-company/user-api:latest
    # OR build from local code:
    # build: ../user-api
    ports:
      - "8080:8080"
    environment:
      - DATABASE_URL=postgresql://postgres:postgres@db:5432/users
      - OTEL_EXPORTER_OTLP_ENDPOINT=http://jaeger:4317
    depends_on:
      - db
      - jaeger

  payment-svc:
    image: your-company/payment-service:latest
    ports:
      - "3000:3000"
    environment:
      - STRIPE_API_KEY=${STRIPE_API_KEY}
      - OTEL_EXPORTER_OTLP_ENDPOINT=http://jaeger:4317

  order-svc:
    image: your-company/order-service:latest
    ports:
      - "5000:5000"
    environment:
      - OTEL_EXPORTER_OTLP_ENDPOINT=http://jaeger:4317
```

### Step 2: Update Prometheus Scrape Config

Edit `prometheus.yml`:

```yaml
scrape_configs:
  - job_name: 'status-app'
    scrape_interval: 5s
    static_configs:
      - targets: ['app:9000']

  # ADD YOUR SERVICES
  - job_name: 'user-api'
    scrape_interval: 5s
    static_configs:
      - targets: ['user-api:8080']
    metrics_path: /metrics  # Adjust if different

  - job_name: 'payment-service'
    scrape_interval: 5s
    static_configs:
      - targets: ['payment-svc:3000']
    metrics_path: /metrics

  - job_name: 'order-service'
    scrape_interval: 5s
    static_configs:
      - targets: ['order-svc:5000']
    metrics_path: /metrics
```

### Step 3: Start Monitoring

```bash
docker-compose up -d
```

**That's it!** Your services are now monitored. Access:
- **Status Dashboard**: http://localhost:9000
- **Jaeger Traces**: http://localhost:16686
- **Prometheus**: http://localhost:9090
- **Grafana**: http://localhost:3000

---

## 📊 Instrumenting Your Services

For full observability, your services need to export metrics and traces.

### Option 1: Services Already Have /metrics Endpoint

**If your services already expose Prometheus metrics:**

✅ Just add them to `prometheus.yml` (Step 2 above)
✅ They'll appear in Grafana automatically

### Option 2: Add OpenTelemetry to Your Services

**For Python/FastAPI services:**

```python
# In your service's main.py
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentation
from opentelemetry.sdk.resources import Resource

# Configure OpenTelemetry
resource = Resource(attributes={"service.name": "user-api"})
tracer_provider = TracerProvider(resource=resource)
otlp_exporter = OTLPSpanExporter(endpoint="http://jaeger:4317", insecure=True)
tracer_provider.add_span_processor(BatchSpanProcessor(otlp_exporter))
trace.set_tracer_provider(tracer_provider)

# Instrument FastAPI
app = FastAPI()
FastAPIInstrumentation().instrument_app(app)

# Add Prometheus metrics endpoint
from prometheus_client import make_asgi_app

metrics_app = make_asgi_app()
app.mount("/metrics", metrics_app)
```

**For Node.js/Express services:**

```javascript
// In your service's index.js
const { NodeTracerProvider } = require('@opentelemetry/sdk-trace-node');
const { OTLPTraceExporter } = require('@opentelemetry/exporter-trace-otlp-grpc');
const { BatchSpanProcessor } = require('@opentelemetry/sdk-trace-base');
const { registerInstrumentations } = require('@opentelemetry/instrumentation');
const { HttpInstrumentation } = require('@opentelemetry/instrumentation-http');
const { ExpressInstrumentation } = require('@opentelemetry/instrumentation-express');
const promClient = require('prom-client');

// Configure OpenTelemetry
const provider = new NodeTracerProvider({
  resource: { attributes: { 'service.name': 'payment-service' } }
});

const exporter = new OTLPTraceExporter({
  url: 'http://jaeger:4317'
});

provider.addSpanProcessor(new BatchSpanProcessor(exporter));
provider.register();

registerInstrumentations({
  instrumentations: [
    new HttpInstrumentation(),
    new ExpressInstrumentation(),
  ],
});

// Add Prometheus metrics
const register = new promClient.Registry();
promClient.collectDefaultMetrics({ register });

app.get('/metrics', async (req, res) => {
  res.set('Content-Type', register.contentType);
  res.end(await register.metrics());
});
```

**For Go services:**

```go
// In your service's main.go
import (
    "go.opentelemetry.io/otel"
    "go.opentelemetry.io/otel/exporters/otlp/otlptrace/otlptracegrpc"
    "go.opentelemetry.io/otel/sdk/trace"
    "github.com/prometheus/client_golang/prometheus/promhttp"
)

func main() {
    // Configure OpenTelemetry
    exporter, _ := otlptracegrpc.New(
        context.Background(),
        otlptracegrpc.WithEndpoint("jaeger:4317"),
        otlptracegrpc.WithInsecure(),
    )
    
    tp := trace.NewTracerProvider(
        trace.WithBatcher(exporter),
    )
    otel.SetTracerProvider(tp)
    
    // Add Prometheus metrics
    http.Handle("/metrics", promhttp.Handler())
    
    // Your service code...
}
```

### Option 3: Use Service Mesh (Advanced)

**If you use Istio/Linkerd:**

```yaml
# Services automatically get:
# - Distributed tracing
# - Metrics collection
# - Service mesh observability

# Just configure Istio to export to Jaeger
apiVersion: install.istio.io/v1alpha1
kind: IstioOperator
spec:
  meshConfig:
    defaultConfig:
      tracing:
        zipkin:
          address: jaeger:9411
```

---

## 🔧 Configuration Examples

### Example 1: E-Commerce Platform

```yaml
# docker-compose.yml
services:
  app:
    environment:
      - SERVICES_CONFIG={ "Frontend": "http://web:3000", "Product API": "http://product-api:8080", "Cart Service": "http://cart-svc:8081", "Payment Gateway": "http://payment:8082", "Inventory": "http://inventory:8083" }

  web:
    image: your-company/frontend:latest
    ports: ["3000:3000"]

  product-api:
    image: your-company/product-api:latest
    ports: ["8080:8080"]

  cart-svc:
    image: your-company/cart-service:latest
    ports: ["8081:8081"]

  payment:
    image: your-company/payment-gateway:latest
    ports: ["8082:8082"]

  inventory:
    image: your-company/inventory-service:latest
    ports: ["8083:8083"]
```

### Example 2: SaaS Platform

```yaml
# docker-compose.yml
services:
  app:
    environment:
      - SERVICES_CONFIG={ "Auth Service": "http://auth:8000", "User Service": "http://users:8001", "Billing Service": "http://billing:8002", "Analytics": "http://analytics:8003" }

  auth:
    image: your-company/auth-service:latest
    environment:
      - JWT_SECRET=${JWT_SECRET}
      - OTEL_EXPORTER_OTLP_ENDPOINT=http://jaeger:4317

  users:
    image: your-company/user-service:latest
    environment:
      - DATABASE_URL=postgresql://postgres:postgres@db:5432/users
      - OTEL_EXPORTER_OTLP_ENDPOINT=http://jaeger:4317

  billing:
    image: your-company/billing-service:latest
    environment:
      - STRIPE_KEY=${STRIPE_KEY}
      - OTEL_EXPORTER_OTLP_ENDPOINT=http://jaeger:4317

  analytics:
    image: your-company/analytics-service:latest
    environment:
      - CLICKHOUSE_URL=http://clickhouse:8123
      - OTEL_EXPORTER_OTLP_ENDPOINT=http://jaeger:4317
```

### Example 3: Microservices with External Dependencies

```yaml
# docker-compose.yml
services:
  app:
    environment:
      - SERVICES_CONFIG={ "API Gateway": "http://gateway:8080", "Redis": "http://redis:6379", "RabbitMQ": "http://rabbitmq:15672", "Elasticsearch": "http://elasticsearch:9200" }

  gateway:
    image: your-company/api-gateway:latest

  redis:
    image: redis:7-alpine
    ports: ["6379:6379"]

  rabbitmq:
    image: rabbitmq:3-management
    ports: ["5672:5672", "15672:15672"]

  elasticsearch:
    image: elasticsearch:8.11.0
    ports: ["9200:9200"]
```

---

## 📈 Custom Dashboards for Your Services

### Create Service-Specific Dashboard

1. **Open Grafana**: http://localhost:3000
2. **Create New Dashboard**
3. **Add Panels** with these queries:

**Request Rate:**
```promql
rate(http_requests_total{job="your-service"}[5m])
```

**Error Rate:**
```promql
rate(http_requests_total{job="your-service",status=~"5.."}[5m])
```

**Latency (p95):**
```promql
histogram_quantile(0.95, rate(http_request_duration_seconds_bucket{job="your-service"}[5m]))
```

**Active Connections:**
```promql
your_service_active_connections
```

**Database Query Time:**
```promql
rate(database_query_duration_seconds_sum{job="your-service"}[5m]) / rate(database_query_duration_seconds_count{job="your-service"}[5m])
```

---

## 🚨 Setting Up Alerts

### Create Alert Rules

Create `prometheus/alerts.yml`:

```yaml
groups:
  - name: your_service_alerts
    interval: 30s
    rules:
      # High error rate
      - alert: HighErrorRate
        expr: rate(http_requests_total{status=~"5..",job="user-api"}[5m]) > 0.05
        for: 5m
        labels:
          severity: critical
          service: user-api
        annotations:
          summary: "High error rate on {{ $labels.job }}"
          description: "Error rate is {{ $value }} errors/sec"

      # High latency
      - alert: HighLatency
        expr: histogram_quantile(0.95, rate(http_request_duration_seconds_bucket{job="payment-svc"}[5m])) > 1
        for: 5m
        labels:
          severity: warning
          service: payment-svc
        annotations:
          summary: "High latency on {{ $labels.job }}"
          description: "P95 latency is {{ $value }}s"

      # Service down
      - alert: ServiceDown
        expr: up{job="order-svc"} == 0
        for: 2m
        labels:
          severity: critical
          service: order-svc
        annotations:
          summary: "{{ $labels.job }} is down"
          description: "Service has been down for 2 minutes"

      # Database connection issues
      - alert: DatabaseConnectionPoolExhausted
        expr: database_connections_active / database_connections_max > 0.9
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "Database connection pool nearly exhausted"
          description: "{{ $value }}% of connections in use"
```

Update `prometheus.yml`:

```yaml
global:
  evaluation_interval: 30s

rule_files:
  - /etc/prometheus/alerts.yml

alerting:
  alertmanagers:
    - static_configs:
        - targets: ['alertmanager:9093']
```

---

## 🔍 Debugging Production Issues

### Scenario 1: Slow API Endpoint

**Problem:** Users report slow checkout

**Steps:**
1. **Grafana**: Check latency dashboard
2. **Prometheus**: Query `histogram_quantile(0.95, rate(http_request_duration_seconds_bucket{handler="/checkout"}[5m]))`
3. **Jaeger**: Search for `/checkout` traces
4. **Identify**: Slow database query in payment service
5. **Fix**: Add database index

### Scenario 2: Intermittent Errors

**Problem:** Random 500 errors

**Steps:**
1. **Prometheus**: Query `rate(http_requests_total{status="500"}[5m])`
2. **Identify**: Errors spike every 5 minutes
3. **Jaeger**: Find failing traces
4. **Root Cause**: Cron job causing database locks
5. **Fix**: Adjust cron schedule

### Scenario 3: Service Dependency Issue

**Problem:** Order service failing

**Steps:**
1. **Jaeger**: View service dependency graph
2. **Identify**: Payment service timing out
3. **Prometheus**: Check payment service metrics
4. **Root Cause**: External API (Stripe) slow
5. **Fix**: Add timeout and retry logic

---

## 🌐 Production Deployment

### Deploy to Cloud

**AWS:**
```bash
# Use ECS or EKS
# Export to CloudWatch
docker-compose -f docker-compose.yml -f docker-compose.aws.yml up
```

**GCP:**
```bash
# Use Cloud Run or GKE
# Export to Cloud Trace
docker-compose -f docker-compose.yml -f docker-compose.gcp.yml up
```

**Azure:**
```bash
# Use Container Instances or AKS
# Export to Application Insights
docker-compose -f docker-compose.yml -f docker-compose.azure.yml up
```

### Kubernetes Deployment

```yaml
# k8s/deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: status-app
spec:
  replicas: 3
  template:
    spec:
      containers:
      - name: status-app
        image: your-registry/status-app:latest
        env:
        - name: SERVICES_CONFIG
          valueFrom:
            configMapKeyRef:
              name: services-config
              key: services.json
        - name: OTEL_EXPORTER_OTLP_ENDPOINT
          value: "http://jaeger-collector:4317"
```

---

## ✅ Checklist

### Before Going Live

- [ ] All services added to `docker-compose.yml`
- [ ] Services export metrics to `/metrics`
- [ ] OpenTelemetry configured for tracing
- [ ] Prometheus scraping all services
- [ ] Grafana dashboards created
- [ ] Alert rules defined
- [ ] Tested incident creation
- [ ] Verified trace collection
- [ ] Documented runbooks
- [ ] Team trained on dashboards

### Ongoing Maintenance

- [ ] Review dashboards weekly
- [ ] Update alert thresholds
- [ ] Add new services as needed
- [ ] Optimize slow queries
- [ ] Archive old metrics
- [ ] Update documentation

---

## 🎯 Success Metrics

After 1 week:
- ✅ All services monitored
- ✅ Dashboards showing data
- ✅ Alerts configured
- ✅ Team using dashboards

After 1 month:
- ✅ MTTR reduced by 50%
- ✅ Proactive issue detection
- ✅ Performance improvements identified
- ✅ Incident postmortems data-driven

---

## 📚 Resources

- **OpenTelemetry Docs**: https://opentelemetry.io/docs/
- **Prometheus Best Practices**: https://prometheus.io/docs/practices/
- **Grafana Tutorials**: https://grafana.com/tutorials/
- **Jaeger Documentation**: https://www.jaegertracing.io/docs/

---

**You now have enterprise-grade observability for your company's microservices! 🚀**
