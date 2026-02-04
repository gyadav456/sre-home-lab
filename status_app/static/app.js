// ============================================================================
// STATE MANAGEMENT
// ============================================================================

const state = {
    ws: null,
    reconnectAttempts: 0,
    maxReconnectAttempts: 10,
    reconnectDelay: 1000,
    services: {},
    activeIncidents: [],
    allIncidents: [],
    charts: {
        latency: null,
        resources: null,
        error: null
    },
    chartRange: '1h',
    chartUpdateInterval: null,
    token: localStorage.getItem('token')
};

// ============================================================================
// WEBSOCKET CONNECTION
// ============================================================================

function connectWebSocket() {
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const wsUrl = `${protocol}//${window.location.host}/ws`;

    console.log(`Connecting to WebSocket: ${wsUrl}`);
    state.ws = new WebSocket(wsUrl);

    state.ws.onopen = () => {
        console.log('WebSocket connected');
        state.reconnectAttempts = 0;
        updateConnectionStatus('connected');
        showToast('Connected to server', 'success');

        // Send ping every 30 seconds to keep connection alive
        setInterval(() => {
            if (state.ws.readyState === WebSocket.OPEN) {
                state.ws.send('ping');
            }
        }, 30000);
    };

    state.ws.onmessage = (event) => {
        const message = JSON.parse(event.data);
        handleWebSocketMessage(message);
    };

    state.ws.onerror = (error) => {
        console.error('WebSocket error:', error);
        updateConnectionStatus('disconnected');
    };

    state.ws.onclose = () => {
        console.log('WebSocket closed');
        updateConnectionStatus('disconnected');
        attemptReconnect();
    };
}

function attemptReconnect() {
    if (state.reconnectAttempts < state.maxReconnectAttempts) {
        state.reconnectAttempts++;
        const delay = state.reconnectDelay * Math.pow(2, state.reconnectAttempts - 1);

        console.log(`Reconnecting in ${delay}ms (attempt ${state.reconnectAttempts})`);
        updateConnectionStatus('reconnecting');

        setTimeout(() => {
            connectWebSocket();
        }, delay);
    } else {
        showToast('Failed to reconnect. Please refresh the page.', 'error');
    }
}

function updateConnectionStatus(status) {
    const statusEl = document.getElementById('connectionStatus');
    const textEl = statusEl.querySelector('.status-text');

    statusEl.className = `connection-status ${status}`;

    switch (status) {
        case 'connected':
            textEl.textContent = 'Connected';
            break;
        case 'disconnected':
            textEl.textContent = 'Disconnected';
            break;
        case 'reconnecting':
            textEl.textContent = 'Reconnecting...';
            break;
        default:
            textEl.textContent = 'Connecting...';
    }
}

// ============================================================================
// WEBSOCKET MESSAGE HANDLERS
// ============================================================================

function handleWebSocketMessage(message) {
    try {
        switch (message.type) {
            case 'initial_data':
                handleInitialData(message.data);
                break;
            case 'service_status_update':
                handleServiceStatusUpdate(message.data);
                break;
            case 'incident_created':
                handleIncidentCreated(message.data);
                break;
            case 'incident_updated':
                handleIncidentUpdated(message.data);
                break;
            case 'metrics_update':
                handleMetricsUpdate(message.data);
                break;
        }
    } catch (e) {
        console.error(`Error handling message ${message.type}:`, e);
    }
}

function handleInitialData(data) {
    if (data.services) {
        data.services.forEach(service => {
            state.services[service.name] = service;
        });
        renderServiceGrid();
        updateHealthSummary();
        initializeChartsWithHistory(); // Load history on startup
    }

    if (data.active_incidents) {
        state.activeIncidents = data.active_incidents;
        renderActiveIncidents();
    }
}

function handleServiceStatusUpdate(data) {
    if (data.services) {
        data.services.forEach(service => {
            state.services[service.name] = service;
        });
        renderServiceGrid();
        updateHealthSummary();
        pushChartData(data.services);
    }
}

function handleIncidentCreated(data) {
    state.activeIncidents.unshift(data.incident);
    renderActiveIncidents();
    loadIncidentTimeline();
    showToast(`New incident: ${data.incident.title}`, 'warning');

    if (['P0', 'P1'].includes(data.incident.severity)) {
        showBrowserNotification(data.incident);
    }
}

function handleIncidentUpdated(data) {
    const index = state.activeIncidents.findIndex(i => i.id === data.incident.id);
    if (index !== -1) {
        if (data.incident.status === 'resolved') {
            state.activeIncidents.splice(index, 1);
        } else {
            state.activeIncidents[index] = data.incident;
        }
    }

    renderActiveIncidents();
    loadIncidentTimeline();
}

function handleMetricsUpdate(data) {
    // Handled via ServiceStatusUpdate
}

// ============================================================================
// UI RENDERING
// ============================================================================

function renderServiceGrid() {
    const grid = document.getElementById('serviceGrid');
    grid.innerHTML = '';

    Object.values(state.services).forEach(service => {
        const card = createServiceCard(service);
        grid.appendChild(card);
    });
}

function createServiceCard(service) {
    const card = document.createElement('div');
    card.className = `service-card ${service.health}`;

    const latency = service.latency_ms ? `${service.latency_ms.toFixed(1)}ms` : 'N/A';
    const p99 = service.p99_latency_ms ? `(P99: ${service.p99_latency_ms.toFixed(1)}ms)` : '';
    const errorRate = service.error_rate !== null ? `${service.error_rate.toFixed(1)}%` : 'N/A';
    const cpu = service.cpu_usage ? `${service.cpu_usage.toFixed(0)}%` : '-';

    // Using relative time layout
    card.innerHTML = `
        <div class="service-header">
            <h3 class="service-name">${service.name}</h3>
            <span class="service-status-badge ${service.health}">${service.health}</span>
        </div>
        <div class="service-metrics">
            <div class="metric">
                <span class="metric-label">Latency</span>
                <span class="metric-value">${latency} <small style="font-size: 0.7em; color: var(--text-tertiary);">${p99}</small></span>
            </div>
            <div class="metric">
                <span class="metric-label">Error Rate</span>
                <span class="metric-value">${errorRate}</span>
            </div>
            <div class="metric">
                <span class="metric-label">CPU</span>
                <span class="metric-value">${cpu}</span>
            </div>
        </div>
        ${service.message ? `<div class="service-message" style="margin-top: 1rem; padding: 0.5rem; background: rgba(239, 68, 68, 0.1); border-radius: 0.375rem; font-size: 0.875rem; color: var(--status-down);">${service.message}</div>` : ''}
    `;

    return card;
}

function renderActiveIncidents() {
    const list = document.getElementById('activeIncidentsList');
    const countBadge = document.getElementById('activeIncidentCount');

    countBadge.textContent = state.activeIncidents.length;

    if (state.activeIncidents.length === 0) {
        list.innerHTML = `
            <div class="empty-state">
                <div class="empty-icon">✓</div>
                <p>No active incidents</p>
                <p class="empty-subtitle">All systems operational</p>
            </div>
        `;
        return;
    }

    list.innerHTML = '';
    state.activeIncidents.forEach(incident => {
        const card = createIncidentCard(incident);
        list.appendChild(card);
    });
}

function createIncidentCard(incident, showActions = true) {
    const card = document.createElement('div');
    card.className = `incident-card ${incident.severity.toLowerCase()}`;

    const timeAgo = formatRelativeTime(incident.created_at);
    const services = incident.affected_services.map(s =>
        `<span class="service-tag">${s}</span>`
    ).join('');

    const actions = showActions ? `
        <div class="incident-actions">
            ${incident.status === 'open' ? `<button class="btn btn-small btn-secondary" onclick="updateIncidentStatus(${incident.id}, 'acknowledged')">Acknowledge</button>` : ''}
            ${incident.status === 'acknowledged' ? `<button class="btn btn-small btn-secondary" onclick="updateIncidentStatus(${incident.id}, 'investigating')">Investigate</button>` : ''}
            ${incident.status !== 'resolved' ? `<button class="btn btn-small btn-primary" onclick="resolveIncident(${incident.id})">Resolve</button>` : ''}
            <button class="btn btn-small btn-secondary" onclick="showIncidentDetails(${incident.id})">Details</button>
        </div>
    ` : '';

    card.innerHTML = `
        <div class="incident-header">
            <h3 class="incident-title">${incident.title}</h3>
            <div class="incident-badges">
                <span class="badge severity ${incident.severity.toLowerCase()}">${incident.severity}</span>
                <span class="badge status">${incident.status}</span>
            </div>
        </div>
        <div class="incident-meta">${timeAgo}${incident.auto_created ? ' • Auto-created' : ''}</div>
        ${incident.affected_services.length > 0 ? `<div class="incident-services">${services}</div>` : ''}
        ${actions}
    `;

    return card;
}

// ============================================================================
// CHARTS & HISTORICAL DATA
// ============================================================================

function initializeCharts() {
    const commonOptions = {
        responsive: true,
        maintainAspectRatio: false,
        animation: { duration: 0 },
        interaction: { mode: 'nearest', axis: 'x', intersect: false },
        plugins: {
            zoom: {
                zoom: {
                    wheel: { enabled: true },
                    pinch: { enabled: true },
                    mode: 'x',
                },
                pan: { enabled: true, mode: 'x' }
            },
            legend: { labels: { color: '#cbd5e1' } }
        },
        scales: {
            x: {
                ticks: { color: '#94a3b8', maxTicksLimit: 10 },
                grid: { color: '#334155' }
            },
            y: {
                ticks: { color: '#94a3b8' },
                grid: { color: '#334155' },
                beginAtZero: true
            }
        }
    };

    // Latency Chart
    const latCtx = document.getElementById('latencyChart');
    if (latCtx) {
        state.charts.latency = new Chart(latCtx, {
            type: 'line',
            data: { labels: [], datasets: [] },
            options: commonOptions
        });
    }

    // Resource Chart
    const resCtx = document.getElementById('resourceChart');
    if (resCtx) {
        state.charts.resources = new Chart(resCtx, {
            type: 'line',
            data: { labels: [], datasets: [] },
            options: {
                ...commonOptions,
                scales: {
                    ...commonOptions.scales,
                    y: { ...commonOptions.scales.y, max: 100 } // CPU %
                }
            }
        });
    }

    // Error Rate Chart
    const errCtx = document.getElementById('errorChart');
    if (errCtx) {
        state.charts.error = new Chart(errCtx, {
            type: 'line',
            data: { labels: [], datasets: [] },
            options: {
                ...commonOptions,
                scales: {
                    ...commonOptions.scales,
                    y: { ...commonOptions.scales.y, max: 100 }
                }
            }
        });
    }
}

async function initializeChartsWithHistory() {
    initializeCharts();
    await loadHistoricalData(state.chartRange);
}

function setupFilters() {
    const buttons = document.querySelectorAll('.filter-btn');
    buttons.forEach(btn => {
        btn.addEventListener('click', async () => {
            // Update active state
            buttons.forEach(b => b.classList.remove('active'));
            btn.classList.add('active');

            // Load history
            const range = btn.dataset.range;
            state.chartRange = range;
            await loadHistoricalData(range);
        });
    });

    // Other filters...
    const severityFilter = document.getElementById('severityFilter');
    if (severityFilter) severityFilter.addEventListener('change', loadIncidentTimeline);

    const statusFilter = document.getElementById('statusFilter');
    if (statusFilter) statusFilter.addEventListener('change', loadIncidentTimeline);
}

async function loadHistoricalData(range) {
    const services = Object.keys(state.services);
    if (services.length === 0) return;

    try {
        // Collect data from all services
        const requests = services.map(name =>
            fetch(`/api/metrics/${name}?range=${range}&limit=500`).then(r => r.json())
        );
        const results = await Promise.all(requests);

        // Process unique sorted timestamps
        const timestampSet = new Set();
        const serviceDataMap = {}; // service -> { timestamp -> metric }

        results.forEach((metrics, i) => {
            const serviceName = services[i];
            serviceDataMap[serviceName] = {};
            metrics.forEach(m => {
                const ts = new Date(m.timestamp).toLocaleTimeString();
                timestampSet.add(ts);
                serviceDataMap[serviceName][ts] = m;
            });
        });

        const labels = Array.from(timestampSet).sort((a, b) => new Date('1970/01/01 ' + a) - new Date('1970/01/01 ' + b));

        // Update Charts
        updateChartDatasets(state.charts.latency, labels, serviceDataMap, services, 'latency_ms');
        updateChartDatasets(state.charts.resources, labels, serviceDataMap, services, 'cpu_usage');
        updateChartDatasets(state.charts.error, labels, serviceDataMap, services, 'error_rate');

    } catch (e) {
        console.error('Failed to load history:', e);
    }
}

function updateChartDatasets(chart, labels, dataMap, services, metricKey) {
    if (!chart) return;

    chart.data.labels = labels;
    chart.data.datasets = services.map((name, i) => {
        const data = labels.map(ts => {
            const m = dataMap[name][ts];
            return m ? m[metricKey] : null;
        });

        return {
            label: name,
            data: data,
            borderColor: getChartColor(i),
            backgroundColor: getChartColor(i, 0.1),
            tension: 0.2,
            spanGaps: true,
            pointRadius: 0
        };
    });

    chart.resetZoom();
    chart.update();
}

function pushChartData(updatedServices) {
    const timestamp = new Date().toLocaleTimeString();

    [
        { chart: state.charts.latency, key: 'latency_ms' },
        { chart: state.charts.resources, key: 'cpu_usage' },
        { chart: state.charts.error, key: 'error_rate' }
    ].forEach(({ chart, key }) => {
        if (!chart) return;

        // Add label if not exists
        if (chart.data.labels[chart.data.labels.length - 1] !== timestamp) {
            chart.data.labels.push(timestamp);

            // Limit points (sliding window)
            const limit = 500;
            if (chart.data.labels.length > limit) {
                chart.data.labels.shift();
            }
        }

        updatedServices.forEach((service) => {
            let dataset = chart.data.datasets.find(d => d.label === service.name);
            // If dataset missing (new service), re-init history
            if (!dataset) return; // Wait for full reload, or add dynamically? Simplest to wait.

            if (chart.data.labels.length > dataset.data.length) {
                dataset.data.push(service[key] || 0);
                if (dataset.data.length > 500) dataset.data.shift();
            }
        });

        chart.update('none');
    });
}



// ============================================================================
// AUTHENTICATION
// ============================================================================

function checkLoginStatus() {
    state.token = localStorage.getItem('token');
    if (state.token) {
        document.getElementById('loginBtn').style.display = 'none';
        document.getElementById('logoutBtn').style.display = 'inline-block';
        document.body.classList.add('authenticated');
    } else {
        document.getElementById('loginBtn').style.display = 'inline-block';
        document.getElementById('logoutBtn').style.display = 'none';
        document.body.classList.remove('authenticated');
    }
}

async function handleLogin(e) {
    e.preventDefault();
    const form = e.target;
    const formData = new FormData(form);

    try {
        const response = await fetch('/token', {
            method: 'POST',
            body: formData // URL encoded form data automatically handled
        });

        if (!response.ok) throw new Error('Login failed');

        const data = await response.json();
        localStorage.setItem('token', data.access_token);
        state.token = data.access_token;

        checkLoginStatus();
        document.getElementById('loginModal').classList.remove('active');
        showToast('Login successful', 'success');
        form.reset();
    } catch (error) {
        showToast('Invalid username or password', 'error');
    }
}

function handleLogout() {
    localStorage.removeItem('token');
    state.token = null;
    checkLoginStatus();
    showToast('Logged out', 'info');
}

function getAuthHeaders() {
    const headers = { 'Content-Type': 'application/json' };
    if (state.token) {
        headers['Authorization'] = `Bearer ${state.token}`;
    }
    return headers;
}

// ============================================================================
// INCIDENT ACTIONS
// ============================================================================

async function createIncident() {
    const title = document.getElementById('incidentTitle').value;
    const desc = document.getElementById('incidentDescription').value;
    const severity = document.getElementById('incidentSeverity').value;

    // Get selected services from multi-select
    const servicesSelect = document.getElementById('affectedServices');
    const services = Array.from(servicesSelect.selectedOptions).map(opt => opt.value);

    try {
        const response = await fetch('/api/incidents', {
            method: 'POST',
            headers: getAuthHeaders(),
            body: JSON.stringify({
                title,
                description: desc,
                severity,
                affected_services: services
            })
        });

        if (response.status === 401) {
            showToast('Please login to create incidents', 'error');
            return;
        }

        if (!response.ok) throw new Error('Failed to create incident');

        document.getElementById('createIncidentModal').classList.remove('active');
        document.getElementById('createIncidentForm').reset();
        showToast('Incident created', 'success');
    } catch (error) {
        showToast(error.message, 'error');
    }
}

// ============================================================================
// INCIDENT TIMELINE & ACTIONS (Existing code reused)
// ============================================================================

async function loadIncidentTimeline() {
    const severityFilter = document.getElementById('severityFilter').value;
    const statusFilter = document.getElementById('statusFilter').value;

    let url = '/api/incidents?limit=50';
    if (severityFilter) url += `&severity=${severityFilter}`;
    if (statusFilter) url += `&status=${statusFilter}`;

    try {
        const response = await fetch(url);
        const incidents = await response.json();
        state.allIncidents = incidents;
        renderIncidentTimeline();
    } catch (error) {
        console.error('Failed to load incidents:', error);
        showToast('Failed to load incident timeline', 'error');
    }
}

function renderIncidentTimeline() {
    const timeline = document.getElementById('incidentTimeline');

    if (state.allIncidents.length === 0) {
        timeline.innerHTML = '<div class="empty-state"><p>No incidents found</p></div>';
        return;
    }

    timeline.innerHTML = '';
    state.allIncidents.forEach(incident => {
        const item = document.createElement('div');
        item.className = `timeline-item ${incident.severity.toLowerCase()}`;
        const card = createIncidentCard(incident, false);
        item.appendChild(card);
        timeline.appendChild(item);
    });
}

// ... updateIncidentStatus, resolveIncident, showIncidentDetails same as before ...
// I will just include them concisely or implement fully.
// Implementing fully to ensure no missing functions.

async function updateIncidentStatus(incidentId, status) {
    try {
        const response = await fetch(`/api/incidents/${incidentId}`, {
            method: 'PATCH',
            headers: getAuthHeaders(),
            body: JSON.stringify({ status })
        });

        if (response.status === 401) throw new Error('Login required');
        if (!response.ok) throw new Error('Update failed');

        showToast(`Incident ${status}`, 'success');
    } catch (error) {
        showToast(error.message, 'error');
    }
}

async function resolveIncident(incidentId) {
    const notes = prompt('Resolution notes:');
    if (notes === null) return; // Cancelled

    try {
        const response = await fetch(`/api/incidents/${incidentId}`, {
            method: 'PATCH',
            headers: getAuthHeaders(),
            body: JSON.stringify({
                status: 'resolved',
                resolution_notes: notes || 'Resolved'
            })
        });

        if (response.status === 401) throw new Error('Login required');
        if (!response.ok) throw new Error('Resolution failed');

        showToast('Incident resolved', 'success');
    } catch (error) {
        showToast(error.message, 'error');
    }
}

async function showIncidentDetails(incidentId) {
    try {
        const response = await fetch(`/api/incidents/${incidentId}`);
        const incident = await response.json();
        const modal = document.getElementById('incidentDetailsModal');
        const content = document.getElementById('incidentDetailsContent');

        content.innerHTML = `
            <div style="padding: 1.5rem;">
                <h3>${incident.title}</h3>
                <p>${incident.description}</p>
                <div style="margin-top: 1rem;"><span class="badge ${incident.severity.toLowerCase()}">${incident.severity}</span></div>
            </div>
        `;
        modal.classList.add('active');
    } catch (e) {
        console.error(e);
    }
}


function updateHealthSummary() {
    const summary = document.getElementById('healthSummary');
    const counts = { healthy: 0, degraded: 0, down: 0, unknown: 0 };

    Object.values(state.services).forEach(service => counts[service.health]++);

    summary.innerHTML = `
        <div class="health-stat"><div class="health-stat-value" style="color: var(--status-healthy);">${counts.healthy}</div>Label: Healthy</div>
        <div class="health-stat"><div class="health-stat-value" style="color: var(--status-down);">${counts.down}</div>Label: Down</div>
    `;
}

function getChartColor(index, alpha = 1) {
    const colors = [
        `rgba(59, 130, 246, ${alpha})`, `rgba(16, 185, 129, ${alpha})`,
        `rgba(245, 158, 11, ${alpha})`, `rgba(139, 92, 246, ${alpha})`
    ];
    return colors[index % colors.length];
}

function setupModals() {
    // Login Modal
    const loginBtn = document.getElementById('loginBtn');
    const loginModal = document.getElementById('loginModal');
    const closeLoginBtn = document.getElementById('closeLoginModalBtn');
    const cancelLoginBtn = document.getElementById('cancelLoginBtn');
    const loginForm = document.getElementById('loginForm');
    const logoutBtn = document.getElementById('logoutBtn');

    if (loginBtn) loginBtn.addEventListener('click', () => loginModal.classList.add('active'));
    if (closeLoginBtn) closeLoginBtn.addEventListener('click', () => loginModal.classList.remove('active'));
    if (cancelLoginBtn) cancelLoginBtn.addEventListener('click', () => loginModal.classList.remove('active'));
    if (loginForm) loginForm.addEventListener('submit', handleLogin);
    if (logoutBtn) logoutBtn.addEventListener('click', handleLogout);

    // Create Incident Modal
    const createModal = document.getElementById('createIncidentModal');
    const createBtn = document.getElementById('createIncidentBtn');
    const closeBtn = document.getElementById('closeModalBtn');
    const cancelBtn = document.getElementById('cancelModalBtn');
    const form = document.getElementById('createIncidentForm');

    if (createBtn) createBtn.addEventListener('click', () => createModal.classList.add('active'));
    if (closeBtn) closeBtn.addEventListener('click', () => createModal.classList.remove('active'));
    if (cancelBtn) cancelBtn.addEventListener('click', () => createModal.classList.remove('active'));

    const detailsModal = document.getElementById('incidentDetailsModal');
    const closeDetailsBtn = document.getElementById('closeDetailsModalBtn');
    if (closeDetailsBtn) closeDetailsBtn.addEventListener('click', () => detailsModal.classList.remove('active'));

    if (form) form.addEventListener('submit', async (e) => {
        e.preventDefault();
        await createIncident();
    });
}

// ... utilities ...
function formatRelativeTime(ts) { return new Date(ts).toLocaleString(); }

// ============================================================================
// INITIALIZATION
// ============================================================================

document.addEventListener('DOMContentLoaded', () => {
    try {
        checkLoginStatus();
        setupModals();
        setupFilters();
        requestNotificationPermission();
        connectWebSocket();
        loadIncidentTimeline();
    } catch (e) {
        console.error('Initialization error:', e);
    }
});
