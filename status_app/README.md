# Status App - Local Status + Incident Management

A production-grade web application for monitoring service health, tracking incidents, and managing SRE operations in real-time.

## 🎯 Purpose

This is **NOT a demo**. This is an operational system you'll open 10+ times a day to:
- Monitor real-time health of all services
- Track and manage incidents from detection to resolution
- Visualize system metrics (latency, error rates, throughput)
- View structured logs and trace request flows
- Understand service dependencies and blast radius

## 🚀 Quick Start

### 1. Install Dependencies

```bash
cd status_app
source ../venv/bin/activate
pip install -r requirements.txt
```

### 2. Start the Status App

```bash
python main.py
```

The app will start on **http://localhost:9000**

### 3. Start Services to Monitor

The status app monitors services on these ports:
- **Service A**: http://localhost:8000
- **Service B**: http://localhost:8001
- **Service C**: http://localhost:8002
- **Service D**: http://localhost:8003

#### Option A: Start Mock Services (for testing)

```bash
# Terminal 1: Service C
python mock_service_c.py

# Terminal 2: Service D
python mock_service_d.py
```

#### Option B: Start Real Services

```bash
# Terminal 1: Service B (requires PostgreSQL)
cd ..
uvicorn service_b.main:app --port 8001

# Terminal 2: Service A
uvicorn service_a.main:app --port 8000
```

### 4. Open the Dashboard

Navigate to **http://localhost:9000** in your browser.

## 📊 Features

### Real-Time Service Monitoring
- Polls all services every 5 seconds
- Detects health status changes instantly
- Shows circuit breaker states
- Displays current latency and error rates
- Auto-creates incidents when services fail

### Incident Management
- **Create**: Manual or auto-created on service failures
- **Severity Levels**: P0 (Critical) to P4 (Low)
- **Status Tracking**: Open → Acknowledged → Investigating → Resolved
- **Affected Services**: Tag which services are impacted
- **Timeline**: Full history with timestamps
- **Resolution Notes**: Document root cause and fix

### Metrics Visualization
- **Latency**: Real-time p95 latency tracking
- **Error Rate**: Percentage of failed requests
- **Health Summary**: Count of healthy/degraded/down services
- **Historical Trends**: Live updating charts

### Real-Time Updates
- **WebSocket**: Live updates without page refresh
- **Auto-Reconnect**: Exponential backoff on connection loss
- **Browser Notifications**: Alert on new P0/P1 incidents

## 🎨 UI Features

- **Dark Mode**: Easy on eyes during on-call shifts
- **Mobile Responsive**: Check status from phone
- **Smooth Animations**: Premium feel with micro-interactions
- **Glassmorphism**: Modern design aesthetic
- **Color-Coded Status**: Green (healthy), Yellow (degraded), Red (down)

## 📁 Project Structure

```
status_app/
├── main.py              # FastAPI application with WebSocket
├── models.py            # Pydantic data models
├── database.py          # SQLite incident storage
├── monitor.py           # Service health monitoring engine
├── config.py            # Configuration settings
├── requirements.txt     # Python dependencies
├── static/
│   ├── index.html       # Main UI
│   ├── styles.css       # Dark mode styling
│   └── app.js           # Frontend logic with WebSocket
├── mock_service_c.py    # Mock service for testing
└── mock_service_d.py    # Mock service for testing
```

## 🔧 Configuration

Edit `config.py` to customize:

```python
# Service endpoints to monitor
SERVICES = {
    "Service A": "http://localhost:8000",
    "Service B": "http://localhost:8001",
    "Service C": "http://localhost:8002",
    "Service D": "http://localhost:8003"
}

# Monitoring configuration
POLL_INTERVAL_SECONDS = 5
HEALTH_CHECK_TIMEOUT = 2.0

# Server
PORT = 9000
HOST = "0.0.0.0"
```

## 🧪 Testing the App

### 1. Verify Service Monitoring

1. Start the status app
2. Start Service C and D (mock services)
3. Open http://localhost:9000
4. You should see:
   - Service C: **HEALTHY** (green)
   - Service D: **HEALTHY** (green)
   - Service A: **DOWN** (red)
   - Service B: **DOWN** (red)

### 2. Test Auto-Incident Creation

1. Wait for 3 consecutive health check failures (~15 seconds)
2. Check "Active Incidents" section
3. You should see auto-created P1 incidents for Service A and B

### 3. Test Incident Workflow

1. Click "Create Incident" button
2. Fill in:
   - Title: "Test incident"
   - Description: "Testing the incident workflow"
   - Severity: P2
   - Affected Services: Service C
3. Click "Create Incident"
4. Verify it appears in "Active Incidents"
5. Click "Acknowledge" → status changes to "acknowledged"
6. Click "Investigate" → status changes to "investigating"
7. Click "Resolve" → enter resolution notes → incident moves to timeline

### 4. Test Real-Time Updates

1. Open the dashboard in two browser windows
2. Create an incident in one window
3. Verify it appears instantly in the other window (via WebSocket)

### 5. Test Service Recovery

1. Start Service A or B
2. Wait ~5 seconds
3. Verify:
   - Service status changes to HEALTHY
   - Auto-created incident is auto-resolved

## 📱 Mobile Testing

1. Open http://localhost:9000 on your phone (same network)
2. Verify responsive layout:
   - Service grid stacks vertically
   - Incident cards are full-width
   - Filters stack vertically
   - All buttons are touch-friendly

## 🔍 Troubleshooting

### Services not showing as healthy

1. Check service is actually running: `curl http://localhost:8002/health`
2. Check status app logs for connection errors
3. Verify ports match in `config.py`

### WebSocket not connecting

1. Check browser console for errors
2. Verify status app is running on port 9000
3. Try refreshing the page

### Incidents not appearing

1. Check browser console for API errors
2. Verify `incidents.db` file is created
3. Check status app logs for database errors

## 🎯 Production Deployment

For production use:

1. **Use a real database**: Replace SQLite with PostgreSQL
2. **Add authentication**: Protect the dashboard with auth
3. **Configure HTTPS**: Use TLS for WebSocket security
4. **Add alerting**: Integrate with PagerDuty/Slack
5. **Scale monitoring**: Use distributed health checks
6. **Add metrics backend**: Store metrics in Prometheus/InfluxDB

## 📚 API Documentation

Once running, visit:
- **API Docs**: http://localhost:9000/docs
- **ReDoc**: http://localhost:9000/redoc

### Key Endpoints

- `GET /api/services` - Get all service statuses
- `GET /api/incidents` - List incidents (with filters)
- `POST /api/incidents` - Create incident
- `PATCH /api/incidents/{id}` - Update incident
- `WS /ws` - WebSocket for real-time updates

## 🏆 What Makes This Production-Grade

✅ **Real-time monitoring** - WebSocket updates, no polling  
✅ **Auto-incident creation** - Detects failures automatically  
✅ **Persistent storage** - SQLite database for incidents  
✅ **Structured logging** - JSON logs for observability  
✅ **Error handling** - Graceful degradation on failures  
✅ **Responsive design** - Works on desktop and mobile  
✅ **Premium UX** - Dark mode, smooth animations, intuitive workflow  
✅ **Operational focus** - Built for daily SRE use, not demos  

---

**Built with**: FastAPI, WebSocket, SQLite, Chart.js, Vanilla JS  
**Design**: Dark mode, glassmorphism, micro-animations  
**Purpose**: Daily operational tool for SRE teams
