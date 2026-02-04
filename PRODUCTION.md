# Production Readiness Checklist

## ✅ Implemented

### Docker Optimization
- [x] **Multi-stage Dockerfile** - Reduced image size by separating build and runtime
- [x] **.dockerignore** - Excluded 2300+ unnecessary files (venv, logs, databases)
- [x] **Non-root user** - Container runs as `appuser` for security
- [x] **Health checks** - Built-in container health monitoring
- [x] **Minimal runtime** - Only essential packages in final image
- [x] **Layer caching** - Optimized layer order for faster builds

### Security
- [x] **JWT Authentication** - Secure API access with token expiration
- [x] **Password hashing** - bcrypt for secure password storage
- [x] **Non-root container** - Runs as unprivileged user
- [x] **Environment variables** - Secrets via env vars, not hardcoded
- [x] **CORS configuration** - Controlled cross-origin access
- [x] **Input validation** - Pydantic models for request validation

### Observability
- [x] **Structured logging** - JSON logs with correlation IDs
- [x] **Distributed tracing** - OpenTelemetry + Jaeger
- [x] **Metrics collection** - Prometheus with custom metrics
- [x] **Dashboards** - Pre-built Grafana dashboards
- [x] **Health endpoints** - `/health` for monitoring

### Database
- [x] **PostgreSQL** - Production-grade database
- [x] **Connection pooling** - Async SQLAlchemy with asyncpg
- [x] **Migrations ready** - SQLModel schema management
- [x] **Data persistence** - Docker volumes for data

### Infrastructure
- [x] **Docker Compose** - Multi-container orchestration
- [x] **Resource limits** - CPU/memory constraints (prod override)
- [x] **Log rotation** - 10MB max, 3 files retention
- [x] **Restart policies** - Auto-restart on failure
- [x] **Network isolation** - Internal docker network

## 🔧 Production Deployment

### Quick Start

**Development:**
```bash
docker-compose up --build
```

**Production:**
```bash
docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d
```

### Environment Variables

Create `.env` file (DO NOT commit to git):
```bash
# Application
SECRET_KEY=your-super-secret-key-here-change-this
ENVIRONMENT=production

# Database
DATABASE_URL=postgresql+asyncpg://postgres:secure_password@db:5432/status_app
POSTGRES_PASSWORD=secure_password

# Observability
OTEL_EXPORTER_OTLP_ENDPOINT=http://jaeger:4317

# Grafana
GF_SECURITY_ADMIN_PASSWORD=secure_grafana_password
```

Load in docker-compose:
```yaml
services:
  app:
    env_file:
      - .env
```

### SSL/TLS (HTTPS)

**Option 1: Reverse Proxy (Recommended)**
```yaml
# docker-compose.yml
services:
  nginx:
    image: nginx:alpine
    ports:
      - "443:443"
      - "80:80"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf
      - ./certs:/etc/nginx/certs
    depends_on:
      - app
```

**Option 2: Let's Encrypt with Traefik**
```yaml
services:
  traefik:
    image: traefik:v2.10
    command:
      - "--providers.docker=true"
      - "--entrypoints.web.address=:80"
      - "--entrypoints.websecure.address=:443"
      - "--certificatesresolvers.letsencrypt.acme.email=your@email.com"
    ports:
      - "80:80"
      - "443:443"
```

### Secrets Management

**Docker Secrets (Swarm mode):**
```yaml
services:
  app:
    secrets:
      - db_password
      - jwt_secret

secrets:
  db_password:
    external: true
  jwt_secret:
    external: true
```

**Vault Integration:**
```python
# In config.py
import hvac

client = hvac.Client(url='http://vault:8200')
SECRET_KEY = client.secrets.kv.v2.read_secret_version(path='app/secret_key')
```

## 🛡️ Security Hardening

### 1. Update Default Credentials

**Change admin password:**
```python
# In main.py lifespan
admin = await db.get_user("admin")
if admin:
    # Force password change on first login
    admin.must_change_password = True
```

### 2. Rate Limiting

```python
# Add to requirements.txt
slowapi>=0.1.9

# In main.py
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

@app.post("/api/incidents")
@limiter.limit("10/minute")
async def create_incident(...):
    ...
```

### 3. Security Headers

```python
# Add middleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.middleware.httpsredirect import HTTPSRedirectMiddleware

app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "*.yourdomain.com"])
app.add_middleware(HTTPSRedirectMiddleware)  # Redirect HTTP to HTTPS

@app.middleware("http")
async def add_security_headers(request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    return response
```

### 4. Input Sanitization

```python
# Already using Pydantic, but add extra validation
from pydantic import validator, constr

class IncidentCreate(BaseModel):
    title: constr(min_length=1, max_length=200, strip_whitespace=True)
    description: constr(max_length=5000)
    
    @validator('title', 'description')
    def sanitize_html(cls, v):
        import bleach
        return bleach.clean(v, tags=[], strip=True)
```

### 5. Database Security

```python
# Use parameterized queries (SQLModel does this automatically)
# Enable SSL for database connection
DATABASE_URL = "postgresql+asyncpg://user:pass@db:5432/status_app?ssl=require"

# In docker-compose.yml for PostgreSQL
environment:
  - POSTGRES_INITDB_ARGS=--auth-host=scram-sha-256
```

## 📊 Monitoring & Alerting

### Prometheus Alerts

Create `prometheus/alerts.yml`:
```yaml
groups:
  - name: status_app
    interval: 30s
    rules:
      - alert: HighErrorRate
        expr: rate(http_requests_total{status=~"5.."}[5m]) > 0.05
        for: 5m
        labels:
          severity: critical
        annotations:
          summary: "High error rate detected"
          
      - alert: HighIncidentRate
        expr: rate(incidents_created_total[10m]) > 10
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "Unusual incident creation rate"
          
      - alert: ServiceDown
        expr: service_health_status == 0
        for: 2m
        labels:
          severity: critical
        annotations:
          summary: "Service {{ $labels.service_name }} is down"
```

### Log Aggregation

**Option 1: ELK Stack**
```yaml
services:
  elasticsearch:
    image: elasticsearch:8.11.0
  
  logstash:
    image: logstash:8.11.0
    volumes:
      - ./logstash.conf:/usr/share/logstash/pipeline/logstash.conf
  
  kibana:
    image: kibana:8.11.0
    ports:
      - "5601:5601"
```

**Option 2: Loki + Grafana**
```yaml
services:
  loki:
    image: grafana/loki:2.9.0
    ports:
      - "3100:3100"
    
  promtail:
    image: grafana/promtail:2.9.0
    volumes:
      - /var/log:/var/log
```

## 🔄 Backup & Recovery

### Database Backups

```bash
# Automated backup script
#!/bin/bash
docker exec sre-home-lab-db-1 pg_dump -U postgres status_app | \
  gzip > backup_$(date +%Y%m%d_%H%M%S).sql.gz

# Keep last 7 days
find . -name "backup_*.sql.gz" -mtime +7 -delete
```

**Add to crontab:**
```bash
0 2 * * * /path/to/backup.sh
```

### Restore

```bash
gunzip < backup_20260203_020000.sql.gz | \
  docker exec -i sre-home-lab-db-1 psql -U postgres status_app
```

## 🚀 Performance Optimization

### 1. Database Indexing

```python
# In models.py
class Incident(SQLModel, table=True):
    __tablename__ = "incidents"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    created_at: datetime = Field(default_factory=datetime.utcnow, index=True)
    severity: IncidentSeverity = Field(index=True)
    status: IncidentStatus = Field(index=True)
```

### 2. Caching

```python
# Add Redis
from redis import asyncio as aioredis

redis = await aioredis.from_url("redis://redis:6379")

@app.get("/api/incidents")
async def get_incidents():
    # Check cache first
    cached = await redis.get("incidents:all")
    if cached:
        return json.loads(cached)
    
    # Fetch from DB
    incidents = await db.get_all_incidents()
    
    # Cache for 60 seconds
    await redis.setex("incidents:all", 60, json.dumps(incidents))
    return incidents
```

### 3. Connection Pooling

```python
# In database.py
engine = create_async_engine(
    DATABASE_URL,
    echo=False,
    pool_size=20,
    max_overflow=10,
    pool_pre_ping=True,
    pool_recycle=3600
)
```

## 📈 Scaling

### Horizontal Scaling

```yaml
# docker-compose.yml
services:
  app:
    deploy:
      replicas: 3
    
  nginx:
    image: nginx:alpine
    volumes:
      - ./nginx-lb.conf:/etc/nginx/nginx.conf
```

**nginx-lb.conf:**
```nginx
upstream app_servers {
    least_conn;
    server app_1:9000;
    server app_2:9000;
    server app_3:9000;
}

server {
    listen 80;
    location / {
        proxy_pass http://app_servers;
    }
}
```

### Kubernetes Deployment

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: status-app
spec:
  replicas: 3
  selector:
    matchLabels:
      app: status-app
  template:
    metadata:
      labels:
        app: status-app
    spec:
      containers:
      - name: status-app
        image: status-app:latest
        resources:
          requests:
            memory: "512Mi"
            cpu: "500m"
          limits:
            memory: "2Gi"
            cpu: "2000m"
```

## ✅ Pre-Deployment Checklist

- [ ] Change all default passwords
- [ ] Set strong SECRET_KEY
- [ ] Enable HTTPS/TLS
- [ ] Configure firewall rules
- [ ] Set up automated backups
- [ ] Configure log rotation
- [ ] Enable monitoring alerts
- [ ] Test disaster recovery
- [ ] Review security headers
- [ ] Enable rate limiting
- [ ] Configure CORS properly
- [ ] Set resource limits
- [ ] Test under load
- [ ] Document runbooks
- [ ] Set up on-call rotation

## 📚 Additional Resources

- [OWASP Top 10](https://owasp.org/www-project-top-ten/)
- [Docker Security Best Practices](https://docs.docker.com/engine/security/)
- [FastAPI Security](https://fastapi.tiangolo.com/tutorial/security/)
- [PostgreSQL Security](https://www.postgresql.org/docs/current/security.html)
