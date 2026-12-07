/**
 * CalmGuard — Guardian Dashboard JavaScript
 * Handles page routing, data polling, canvas charts, alerts, and settings.
 * No frameworks. Vanilla JS only.
 */

// ============================================================
// Init + Auth Guard
// ============================================================
document.addEventListener('DOMContentLoaded', function () {
    requireAuth();
    initSidebar();
    initChildSelector();
    initLogout();
    initSettings();
    startPolling();
});

// ============================================================
// State
// ============================================================
let currentChildId = null;
let pollingInterval = null;
const POLL_MS = 3000; // 3 second polling interval

// Chart data buffers (rolling window of 30 points)
const MAX_POINTS = 30;
const chartData = {
    hr: [],
    hrv: [],
    noise: [],
    labels: []
};

// Event log buffer
const eventLog = [];
const MAX_EVENTS = 50;

// ============================================================
// Sidebar Page Navigation
// ============================================================
function initSidebar() {
    const links = document.querySelectorAll('.sidebar-link');
    links.forEach(link => {
        link.addEventListener('click', function (e) {
            e.preventDefault();
            const page = this.dataset.page;
            switchPage(page);
        });
    });
}

function switchPage(pageName) {
    // Update sidebar active state
    document.querySelectorAll('.sidebar-link').forEach(l => l.classList.remove('active'));
    const activeLink = document.querySelector(`[data-page="${pageName}"]`);
    if (activeLink) activeLink.classList.add('active');

    // Show/hide pages
    document.querySelectorAll('.dash-page').forEach(p => p.classList.remove('active'));
    const page = document.getElementById('page-' + pageName);
    if (page) page.classList.add('active');

    // Load page-specific data
    if (pageName === 'alerts') loadAlerts();
    if (pageName === 'location') loadLocation();
    if (pageName === 'settings') loadSettings();
}

// ============================================================
// Child Selector
// ============================================================
function initChildSelector() {
    const select = document.getElementById('child-select');
    loadChildren(select);

    select.addEventListener('change', function () {
        currentChildId = parseInt(this.value) || null;
        if (currentChildId) {
            resetCharts();
            refreshDashboard();
        }
    });
}

async function loadChildren(select) {
    try {
        const res = await api('/api/guardian/dashboard');
        if (!res.ok) return;
        const data = await res.json();

        select.innerHTML = '';
        if (data.children && data.children.length > 0) {
            data.children.forEach(entry => {
                const opt = document.createElement('option');
                opt.value = entry.child.id;
                opt.textContent = entry.child.name;
                select.appendChild(opt);
            });
            currentChildId = data.children[0].child.id;
            updateDashboardFromData(data.children[0]);
        } else {
            select.innerHTML = '<option value="">No children added</option>';
        }
    } catch (err) {
        console.error('Failed to load children:', err);
    }
}

// ============================================================
// Logout
// ============================================================
function initLogout() {
    document.getElementById('logout-btn').addEventListener('click', logout);
}

// ============================================================
// Polling
// ============================================================
function startPolling() {
    if (pollingInterval) clearInterval(pollingInterval);
    pollingInterval = setInterval(refreshDashboard, POLL_MS);
}

async function refreshDashboard() {
    if (!currentChildId) return;

    try {
        const res = await api('/api/child/status?child_id=' + currentChildId);
        if (!res.ok) return;
        const data = await res.json();
        updateDashboardFromStatus(data);
    } catch (err) {
        console.error('Polling error:', err);
    }
}

// ============================================================
// Dashboard Data Update
// ============================================================
function updateDashboardFromData(entry) {
    const child = entry.child;
    updateTopNav(child);
    updateOverview(child, entry.system_mode, entry.recent_alerts);
    pushChartPoint(child);
    updateMonitoring(child);
}

function updateDashboardFromStatus(data) {
    const child = data.child;
    updateTopNav(child);
    updateOverview(child, data.system_mode);
    pushChartPoint(child);
    updateMonitoring(child);
}

function updateTopNav(child) {
    // Status dot
    const dot = document.getElementById('status-dot');
    const label = document.getElementById('status-label');
    const state = (child.current_stress_state || 'GREEN').toLowerCase();

    dot.className = 'status-dot ' + state;
    label.textContent = stressLabel(child.current_stress_state || 'GREEN');

    // Battery
    const batteryEl = document.getElementById('battery-level');
    batteryEl.textContent = Math.round(child.current_battery || 0) + '%';
}

function updateOverview(child, mode, recentAlerts) {
    document.getElementById('ov-hr').textContent = child.current_hr ? child.current_hr.toFixed(0) : '—';
    document.getElementById('ov-hrv').textContent = child.current_hrv ? child.current_hrv.toFixed(1) : '—';
    document.getElementById('ov-noise').textContent = child.current_noise ? child.current_noise.toFixed(0) : '—';

    const stressBlock = document.getElementById('ov-stress-block');
    const stressLbl = document.getElementById('ov-stress-label');
    const state = (child.current_stress_state || 'GREEN').toLowerCase();
    stressBlock.className = 'stress-block ' + state;
    stressLbl.textContent = stressLabel(child.current_stress_state || 'GREEN');

    document.getElementById('ov-mode').textContent = mode === 'calming' ? 'Calming Active' : 'Monitoring';
    document.getElementById('ov-last-alert').textContent = child.last_alert_at ? formatDate(child.last_alert_at) : 'None';
}

// ============================================================
// Canvas Charts (Lightweight, no library)
// ============================================================
function pushChartPoint(child) {
    const now = new Date();
    const timeLabel = now.getHours().toString().padStart(2, '0') + ':' +
        now.getMinutes().toString().padStart(2, '0') + ':' +
        now.getSeconds().toString().padStart(2, '0');

    chartData.labels.push(timeLabel);
    chartData.hr.push(child.current_hr || 0);
    chartData.hrv.push(child.current_hrv || 0);
    chartData.noise.push(child.current_noise || 0);

    // Trim to max points
    if (chartData.labels.length > MAX_POINTS) {
        chartData.labels.shift();
        chartData.hr.shift();
        chartData.hrv.shift();
        chartData.noise.shift();
    }

    // Add event log entry if stress is elevated
    const state = child.current_stress_state || 'GREEN';
    if (state !== 'GREEN') {
        addEvent(state, `${stressLabel(state)} — HR: ${(child.current_hr || 0).toFixed(0)} bpm, Noise: ${(child.current_noise || 0).toFixed(0)} dB`);
    }

    drawAllCharts();
}

function resetCharts() {
    chartData.labels.length = 0;
    chartData.hr.length = 0;
    chartData.hrv.length = 0;
    chartData.noise.length = 0;
}

function drawAllCharts() {
    drawChart('chart-hr', chartData.hr, chartData.labels, {
        color: '#c0504d',
        fillColor: 'rgba(192, 80, 77, 0.1)',
        minY: 40, maxY: 180,
        unit: 'bpm'
    });
    drawChart('chart-hrv', chartData.hrv, chartData.labels, {
        color: '#3d8b84',
        fillColor: 'rgba(61, 139, 132, 0.1)',
        minY: 0, maxY: 100,
        unit: 'ms'
    });
    drawChart('chart-noise', chartData.noise, chartData.labels, {
        color: '#c4973b',
        fillColor: 'rgba(196, 151, 59, 0.1)',
        minY: 0, maxY: 120,
        unit: 'dB'
    });
}

/**
 * Draw a simple line chart on a canvas element.
 * Lightweight, no external libraries.
 */
function drawChart(canvasId, data, labels, opts) {
    const canvas = document.getElementById(canvasId);
    if (!canvas) return;

    const ctx = canvas.getContext('2d');
    const dpr = window.devicePixelRatio || 1;
    const rect = canvas.parentElement.getBoundingClientRect();
    const w = rect.width;
    const h = rect.height;

    canvas.width = w * dpr;
    canvas.height = h * dpr;
    canvas.style.width = w + 'px';
    canvas.style.height = h + 'px';
    ctx.scale(dpr, dpr);

    // Clear
    ctx.clearRect(0, 0, w, h);

    if (data.length < 2) {
        ctx.fillStyle = '#9a9288';
        ctx.font = '13px Inter, sans-serif';
        ctx.textAlign = 'center';
        ctx.fillText('Waiting for data...', w / 2, h / 2);
        return;
    }

    const pad = { top: 20, right: 16, bottom: 30, left: 44 };
    const plotW = w - pad.left - pad.right;
    const plotH = h - pad.top - pad.bottom;

    const minY = opts.minY;
    const maxY = opts.maxY;
    const rangeY = maxY - minY || 1;

    function xPos(i) { return pad.left + (i / (data.length - 1)) * plotW; }
    function yPos(v) { return pad.top + plotH - ((v - minY) / rangeY) * plotH; }

    // --- Grid lines ---
    ctx.strokeStyle = '#e8e4df';
    ctx.lineWidth = 1;
    const gridLines = 4;
    for (let i = 0; i <= gridLines; i++) {
        const y = pad.top + (plotH / gridLines) * i;
        ctx.beginPath();
        ctx.moveTo(pad.left, y);
        ctx.lineTo(w - pad.right, y);
        ctx.stroke();

        // Y-axis labels
        const val = maxY - (rangeY / gridLines) * i;
        ctx.fillStyle = '#9a9288';
        ctx.font = '11px Inter, sans-serif';
        ctx.textAlign = 'right';
        ctx.fillText(val.toFixed(0), pad.left - 6, y + 4);
    }

    // --- X-axis labels ---
    ctx.textAlign = 'center';
    const labelStep = Math.ceil(data.length / 5);
    for (let i = 0; i < data.length; i += labelStep) {
        ctx.fillStyle = '#9a9288';
        ctx.font = '10px Inter, sans-serif';
        ctx.fillText(labels[i], xPos(i), h - 6);
    }

    // --- Fill area ---
    ctx.beginPath();
    ctx.moveTo(xPos(0), yPos(data[0]));
    for (let i = 1; i < data.length; i++) {
        ctx.lineTo(xPos(i), yPos(data[i]));
    }
    ctx.lineTo(xPos(data.length - 1), pad.top + plotH);
    ctx.lineTo(xPos(0), pad.top + plotH);
    ctx.closePath();
    ctx.fillStyle = opts.fillColor;
    ctx.fill();

    // --- Line ---
    ctx.beginPath();
    ctx.moveTo(xPos(0), yPos(data[0]));
    for (let i = 1; i < data.length; i++) {
        // Smooth curve
        const prevX = xPos(i - 1);
        const prevY = yPos(data[i - 1]);
        const currX = xPos(i);
        const currY = yPos(data[i]);
        const cpx = (prevX + currX) / 2;
        ctx.bezierCurveTo(cpx, prevY, cpx, currY, currX, currY);
    }
    ctx.strokeStyle = opts.color;
    ctx.lineWidth = 2;
    ctx.stroke();

    // --- Latest value dot ---
    const lastIdx = data.length - 1;
    ctx.beginPath();
    ctx.arc(xPos(lastIdx), yPos(data[lastIdx]), 4, 0, Math.PI * 2);
    ctx.fillStyle = opts.color;
    ctx.fill();

    // --- Latest value label ---
    ctx.fillStyle = opts.color;
    ctx.font = 'bold 12px Inter, sans-serif';
    ctx.textAlign = 'left';
    ctx.fillText(data[lastIdx].toFixed(0) + ' ' + opts.unit, xPos(lastIdx) + 8, yPos(data[lastIdx]) + 4);
}

function updateMonitoring(child) {
    const state = (child.current_stress_state || 'GREEN').toLowerCase();
    const bar = document.getElementById('mon-stress-bar');
    const text = document.getElementById('mon-stress-text');

    bar.className = 'stress-bar-fill ' + state;
    text.textContent = stressLabel(child.current_stress_state || 'GREEN');
    text.style.color = state === 'green' ? 'var(--color-green)' :
        state === 'yellow' ? 'var(--color-yellow)' : 'var(--color-red)';
}

// ============================================================
// Event Log
// ============================================================
function addEvent(state, message) {
    const now = new Date();
    const time = now.getHours().toString().padStart(2, '0') + ':' +
        now.getMinutes().toString().padStart(2, '0');

    eventLog.unshift({ time, state: state.toLowerCase(), message });
    if (eventLog.length > MAX_EVENTS) eventLog.pop();
    renderEventLog();
}

function renderEventLog() {
    const container = document.getElementById('event-log');
    if (eventLog.length === 0) {
        container.innerHTML = '<p class="text-muted">Waiting for events...</p>';
        return;
    }

    container.innerHTML = eventLog.map(e => `
    <div class="event-entry">
      <span class="event-time">${e.time}</span>
      <span class="event-dot ${e.state}"></span>
      <span>${e.message}</span>
    </div>
  `).join('');
}

// ============================================================
// Alerts Page
// ============================================================
async function loadAlerts() {
    if (!currentChildId) return;
    const container = document.getElementById('alert-list');

    try {
        const res = await api('/api/guardian/dashboard');
        if (!res.ok) return;
        const data = await res.json();

        const childData = data.children.find(c => c.child.id === currentChildId);
        if (!childData || !childData.recent_alerts || childData.recent_alerts.length === 0) {
            container.innerHTML = '<p class="text-muted" style="padding: var(--space-lg); text-align: center;">No alerts yet. That\'s great news!</p>';
            return;
        }

        container.innerHTML = childData.recent_alerts.map(alert => {
            const typeClass = alert.alert_type === 'CRITICAL' ? 'critical' : alert.alert_type.toLowerCase();
            const locStr = (alert.latitude && alert.longitude)
                ? `${alert.latitude.toFixed(4)}, ${alert.longitude.toFixed(4)}`
                : 'Unknown';

            return `
        <div class="alert-item" data-alert-id="${alert.id}">
          <div class="alert-item-left">
            <span class="alert-type-badge ${typeClass}">${alert.alert_type}</span>
            <div class="alert-details">
              <div class="alert-ts">${formatDate(alert.timestamp)}</div>
              <div class="alert-loc">Location: ${locStr}</div>
            </div>
          </div>
          <div class="alert-item-right">
            ${alert.acknowledged
                    ? '<span class="ack-badge">Acknowledged</span>'
                    : `<button class="btn btn-sm btn-primary ack-btn" data-id="${alert.id}">Acknowledge</button>`
                }
          </div>
        </div>
      `;
        }).join('');

        // Bind acknowledge buttons
        container.querySelectorAll('.ack-btn').forEach(btn => {
            btn.addEventListener('click', async function () {
                const alertId = parseInt(this.dataset.id);
                await acknowledgeAlert(alertId);
            });
        });
    } catch (err) {
        container.innerHTML = '<p class="text-muted">Failed to load alerts.</p>';
    }
}

async function acknowledgeAlert(alertId) {
    try {
        const res = await api('/api/alert/acknowledge', {
            method: 'POST',
            body: JSON.stringify({ alert_id: alertId })
        });
        if (res.ok) {
            loadAlerts(); // Refresh
        }
    } catch (err) {
        console.error('Failed to acknowledge alert:', err);
    }
}

// ============================================================
// Location Page
// ============================================================
async function loadLocation() {
    if (!currentChildId) return;

    try {
        const res = await api('/api/location/live?child_id=' + currentChildId);
        if (!res.ok) return;
        const data = await res.json();

        if (data.current_location) {
            const loc = data.current_location;
            document.getElementById('loc-lat').textContent = loc.latitude.toFixed(6);
            document.getElementById('loc-lng').textContent = loc.longitude.toFixed(6);
            document.getElementById('loc-time').textContent = formatDate(loc.timestamp);
            document.getElementById('map-coords').innerHTML =
                `<strong>${loc.latitude.toFixed(4)}, ${loc.longitude.toFixed(4)}</strong><br>
         <span class="text-muted">Last updated: ${formatDate(loc.timestamp)}</span>`;
        } else {
            document.getElementById('loc-lat').textContent = '—';
            document.getElementById('loc-lng').textContent = '—';
            document.getElementById('loc-time').textContent = '—';
        }
    } catch (err) {
        console.error('Failed to load location:', err);
    }
}

// ============================================================
// Settings Page
// ============================================================
function initSettings() {
    document.getElementById('save-baselines-btn').addEventListener('click', saveBaselines);
}

function loadSettings() {
    if (!currentChildId) return;

    // Load child data for settings
    api('/api/child/status?child_id=' + currentChildId)
        .then(res => res.json())
        .then(data => {
            if (data.child) {
                document.getElementById('set-baseline-hr').value = data.child.baseline_hr || 80;
                document.getElementById('set-baseline-hrv').value = data.child.baseline_hrv || 50;
                document.getElementById('set-device-id').textContent = data.child.device_id || 'Not paired';
                document.getElementById('set-battery').textContent = Math.round(data.child.current_battery || 0) + '%';
            }
        })
        .catch(err => console.error('Failed to load settings:', err));
}

async function saveBaselines() {
    if (!currentChildId) return;
    const banner = document.getElementById('settings-banner');

    const baselineHr = parseFloat(document.getElementById('set-baseline-hr').value);
    const baselineHrv = parseFloat(document.getElementById('set-baseline-hrv').value);

    if (isNaN(baselineHr) || isNaN(baselineHrv)) {
        showAlert(banner, 'Please enter valid numbers.', 'error');
        return;
    }

    try {
        const res = await api('/api/child/update', {
            method: 'POST',
            body: JSON.stringify({
                child_id: currentChildId,
                baseline_hr: baselineHr,
                baseline_hrv: baselineHrv
            })
        });

        if (res.ok) {
            showAlert(banner, 'Baselines updated successfully.', 'success');
        } else {
            const data = await res.json();
            showAlert(banner, data.error || 'Failed to update baselines.', 'error');
        }
    } catch (err) {
        showAlert(banner, 'Network error.', 'error');
    }
}
