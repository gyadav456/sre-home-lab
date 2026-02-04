# SRE Lab - Status & Incident Management System

## 🎯 What Is This?

A **complete, production-grade Status Dashboard and Incident Management System** designed for learning and practicing SRE (Site Reliability Engineering) concepts. This is not a toy project—it's a fully functional operational system you can deploy and use.

## ✨ What Can You Do With This?

### 1. **Learn SRE Practices**
- **Incident Management**: Create, track, and resolve incidents with proper severity levels (P0-P4)
- **Service Monitoring**: Monitor multiple microservices in real-time
- **Observability**: Structured JSON logging with correlation IDs for distributed tracing
- **Metrics & Alerting**: Track latency, error rates, and resource usage

### 2. **Practice DevOps Skills**
- **Docker & Containerization**: Multi-container orchestration with docker-compose
- **Database Management**: PostgreSQL for production, SQLite for local dev
- **Authentication**: JWT-based security implementation
- **API Development**: RESTful APIs with FastAPI
- **Real-time Communication**: WebSocket implementation

### 3. **Build Your Portfolio**
- Demonstrate modern tech stack knowledge (Python 3.13, FastAPI, PostgreSQL 17)
- Show production-ready code with proper logging, error handling, and security
- Prove understanding of microservices architecture
- Display full-stack capabilities (Backend + Frontend + Infrastructure)

### 4. **Simulate Real-World Scenarios**
- **Chaos Engineering**: Intentionally break services and observe incident creation
- **On-Call Practice**: Respond to auto-generated incidents
- **Postmortem Analysis**: Review incident timelines and resolution patterns
- **Performance Testing**: Monitor service degradation and recovery

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     Status Dashboard (Web UI)                │
│              http://localhost:9000                           │
└───────────────────────┬─────────────────────────────────────┘
                        │
                        │ WebSocket + REST API
                        │
┌───────────────────────▼─────────────────────────────────────┐
│                   Status App (FastAPI)                       │
│  - JWT Authentication                                        │
│  - Incident Management API                                   │
│  - Service Health Monitoring                                 │
│  - Real-time WebSocket Broadcasting                          │
│  - Structured JSON Logging                                   │
└─────┬──────────────────────────────┬────────────────────────┘
      │                              │
      │                              │
┌─────▼──────────┐          ┌────────▼────────────────────────┐
│  PostgreSQL 17 │          │   Mock Services (A, B, C, D)    │
│  (Incidents DB)│          │   - Configurable failure rates  │
└────────────────┘          │   - Simulated latency           │
                            └─────────────────────────────────┘
```

## 🚀 Quick Start

### Prerequisites
- Docker Desktop installed
- 8GB RAM minimum
- Ports 9000 available

### Launch the Complete Stack

```bash
cd /Users/gaurav/Desktop/sre-lab/sre-home-lab
docker-compose up --build
```

This starts:
- **Status App** on port 9000
- **PostgreSQL** database
- **4 Mock Services** (A, B, C, D) with different failure characteristics

### Access the Dashboard

Open http://localhost:9000

**Default Credentials:**
- Username: `admin`
- Password: `admin`

## 📚 Key Features

### 1. Service Monitoring
- **Real-time health checks** every 5 seconds
- **Auto-incident creation** after 3 consecutive failures
- **Auto-resolution** when services recover
- **Latency tracking** with p50/p95/p99 percentiles

### 2. Incident Management
- **Create incidents** manually or automatically
- **Severity levels**: P0 (Critical) → P4 (Low)
- **Status workflow**: Open → Acknowledged → Investigating → Resolved
- **Full audit trail** with timestamps
- **Resolution notes** for postmortems

### 3. Metrics & Visualization
- **Interactive charts** with zoom/pan capabilities
- **Time range filters**: 1h, 6h, 24h
- **Resource monitoring**: CPU, Memory usage
- **Error rate tracking**
- **Historical data** stored in PostgreSQL

### 4. Authentication & Security
- **JWT-based authentication**
- **Protected write operations**
- **Token expiration** (30 minutes)
- **Password hashing** with bcrypt

### 5. Observability
- **Structured JSON logs** for easy parsing
- **Correlation IDs** for request tracing
- **Log aggregation ready** (compatible with ELK, Datadog, etc.)

## 🎓 Learning Exercises

### Beginner
1. **Create an incident** and walk through the resolution workflow
2. **Stop a service** (`docker stop service-a`) and observe auto-incident creation
3. **View logs** (`docker logs status-app`) to see structured JSON output
4. **Modify failure rates** in `docker-compose.yml` and restart

### Intermediate
5. **Add a new service** to monitor
6. **Implement email notifications** for P0/P1 incidents
7. **Add Prometheus metrics** endpoint
8. **Create custom dashboards** with Grafana

### Advanced
9. **Implement SLO tracking** (99.9% uptime)
10. **Add distributed tracing** with OpenTelemetry
11. **Deploy to Kubernetes** with Helm charts
12. **Integrate with PagerDuty** for on-call rotation

## 🛠️ Technology Stack

### Backend
- **Python 3.13** - Latest stable runtime
- **FastAPI 0.128** - Modern async web framework
- **SQLModel 0.0.32** - Type-safe ORM
- **Pydantic 2.12** - Data validation
- **Structlog 25.5** - Structured logging

### Database
- **PostgreSQL 17** - Production database
- **AsyncPG** - Async database driver

### Frontend
- **Vanilla JavaScript** - No framework overhead
- **Chart.js** - Interactive visualizations
- **WebSocket API** - Real-time updates

### Infrastructure
- **Docker** - Containerization
- **Docker Compose** - Multi-container orchestration

## 📁 Project Structure

```
sre-home-lab/
├── status_app/
│   ├── main.py              # FastAPI application
│   ├── database.py          # SQLModel ORM
│   ├── monitor.py           # Service health checks
│   ├── models.py            # Pydantic models
│   ├── auth.py              # JWT authentication
│   ├── config.py            # Configuration
│   ├── logging_config.py    # Structured logging
│   ├── Dockerfile           # Container image
│   ├── static/
│   │   ├── index.html       # Dashboard UI
│   │   ├── app.js           # Frontend logic
│   │   └── styles.css       # Dark mode design
│   └── mock_service_container.py  # Generic mock service
├── docker-compose.yml       # Full stack orchestration
├── requirements.txt         # Python dependencies
├── TECH_STACK.md           # Version reference
└── README.md               # This file
```

## 🔧 Configuration

### Environment Variables

**Status App:**
- `DATABASE_URL` - PostgreSQL connection string
- `SECRET_KEY` - JWT signing key
- `SERVICES_CONFIG` - JSON of services to monitor

**Mock Services:**
- `SERVICE_NAME` - Display name
- `FAILURE_RATE` - Probability of failure (0.0-1.0)
- `LATENCY_MIN/MAX` - Response time range

### Customization

Edit `docker-compose.yml` to:
- Change service failure rates
- Add more mock services
- Adjust database credentials
- Configure resource limits

## 📊 Monitoring & Logs

### View Real-time Logs
```bash
# All services
docker-compose logs -f

# Specific service
docker logs -f status-app
docker logs -f service-a
```

### Database Access
```bash
docker exec -it sre-home-lab-db-1 psql -U postgres -d status_app
```

### Useful Queries
```sql
-- View all incidents
SELECT id, title, severity, status, created_at FROM incidents;

-- Count by severity
SELECT severity, COUNT(*) FROM incidents GROUP BY severity;

-- Average resolution time
SELECT AVG(EXTRACT(EPOCH FROM (resolved_at - created_at))) 
FROM incidents WHERE resolved_at IS NOT NULL;
```

## 🎯 Use Cases

### For Learning
- **SRE Fundamentals**: Incident management, monitoring, alerting
- **DevOps Practices**: CI/CD, containerization, infrastructure as code
- **System Design**: Microservices, async programming, real-time systems

### For Interviews
- **Demonstrate Skills**: Show working code during technical interviews
- **Explain Architecture**: Walk through design decisions
- **Live Debugging**: Fix issues in real-time

### For Production
- **Internal Tools**: Monitor internal services
- **Status Pages**: Public-facing status dashboard
- **Incident Response**: Centralized incident tracking

## 🚧 Next Steps

### Immediate Enhancements
- [ ] Add email/Slack notifications
- [ ] Implement SLO tracking
- [ ] Create incident templates
- [ ] Add service dependency graph

### Production Hardening
- [ ] HTTPS/TLS configuration
- [ ] Rate limiting
- [ ] Input validation hardening
- [ ] Backup automation

### Advanced Features
- [ ] Kubernetes deployment
- [ ] Prometheus integration
- [ ] Grafana dashboards
- [ ] PagerDuty integration

## 📖 Documentation

- **Walkthrough**: See `walkthrough.md` for detailed feature tour
- **Task List**: See `task.md` for development roadmap
- **Tech Stack**: See `TECH_STACK.md` for version details

## 🤝 Contributing

This is a learning project. Feel free to:
- Add new features
- Improve documentation
- Fix bugs
- Share feedback

## 📝 License

This project is for educational purposes.

---

**Built with ❤️ for learning SRE practices**
