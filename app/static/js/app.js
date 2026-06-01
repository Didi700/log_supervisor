const API = 'http://127.0.0.1:5000/api';
let currentPage = 1;
let pieChart = null;
let lineChart = null;
let watchIntervals = {};

// Navigation
document.querySelectorAll('.nav-item').forEach(item => {
    item.addEventListener('click', e => {
        e.preventDefault();
        document.querySelectorAll('.nav-item').forEach(i => i.classList.remove('active'));
        document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));
        item.classList.add('active');
        document.getElementById('page-' + item.dataset.page).classList.add('active');
        if (item.dataset.page === 'dashboard') loadDashboard();
        if (item.dataset.page === 'logs') loadLogs();
        if (item.dataset.page === 'servers') loadServers();
        if (item.dataset.page === 'import') loadImportServers();
    });
});

// ─── DASHBOARD ───────────────────────────────────────────
async function loadDashboard() {
    const res = await fetch(`${API}/dashboard/stats`);
    const data = await res.json();

    document.getElementById('stat-total').textContent = data.total;
    document.getElementById('stat-info').textContent = data.by_level['INFO'] || 0;
    document.getElementById('stat-warning').textContent = data.by_level['WARNING'] || 0;
    document.getElementById('stat-error').textContent = data.by_level['ERROR'] || 0;

    renderPieChart(data.by_level);
    renderLineChart(data.by_day);
}

function renderPieChart(by_level) {
    const ctx = document.getElementById('chart-pie').getContext('2d');
    if (pieChart) pieChart.destroy();
    pieChart = new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: ['INFO', 'WARNING', 'ERROR'],
            datasets: [{
                data: [
                    by_level['INFO'] || 0,
                    by_level['WARNING'] || 0,
                    by_level['ERROR'] || 0
                ],
                backgroundColor: ['#3b82f6', '#f59e0b', '#ef4444'],
                borderWidth: 0
            }]
        },
        options: {
            plugins: { legend: { labels: { color: '#1e2a4a' } } },
            cutout: '65%'
        }
    });
}

function renderLineChart(by_day) {
    const ctx = document.getElementById('chart-line').getContext('2d');
    if (lineChart) lineChart.destroy();
    lineChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: by_day.map(d => d.date),
            datasets: [{
                label: 'Logs',
                data: by_day.map(d => d.count),
                borderColor: '#2563eb',
                backgroundColor: 'rgba(37,99,235,0.08)',
                fill: true,
                tension: 0.4
            }]
        },
        options: {
            scales: {
                x: { ticks: { color: '#64748b' }, grid: { color: '#f1f5f9' } },
                y: { ticks: { color: '#64748b' }, grid: { color: '#f1f5f9' } }
            },
            plugins: { legend: { labels: { color: '#1e2a4a' } } }
        }
    });
}

// ─── SERVEURS ────────────────────────────────────────────
async function loadServers() {
    const res = await fetch(`${API}/servers/`);
    const servers = await res.json();
    const container = document.getElementById('servers-list');

    if (servers.length === 0) {
        container.innerHTML = '<p style="color:#64748b">Aucun serveur ajouté.</p>';
        return;
    }

    container.innerHTML = servers.map(s => `
        <div class="server-card" id="server-card-${s.id}">
            <div class="server-info">
                <div class="server-avatar">${s.os_type === 'windows' ? '🪟' : '🐧'}</div>
                <div class="server-details">
                    <h4>${s.name}</h4>
                    <p>${s.host}:${s.port} — ${s.os_type}</p>
                    ${s.local_log_path ? `<p style="color:#2563eb;font-size:11px">📂 ${s.local_log_path}</p>` : ''}
                </div>
            </div>
            <div class="server-actions">
                <span class="server-badge">${s.os_type}</span>
                ${s.local_log_path ? `
                    <button class="btn btn-secondary" id="watch-btn-${s.id}"
                        onclick="toggleWatch(${s.id}, '${s.local_log_path}')">
                        ▶️ Surveiller
                    </button>
                ` : ''}
                <button class="btn btn-danger" onclick="deleteServer(${s.id})">Supprimer</button>
            </div>
        </div>
    `).join('');
}

async function addServer() {
    const body = {
        name: document.getElementById('server-name').value,
        host: document.getElementById('server-host').value,
        port: parseInt(document.getElementById('server-port').value) || 22,
        username: document.getElementById('server-username').value,
        os_type: document.getElementById('server-os').value,
        log_path: document.getElementById('server-logpath').value,
        local_log_path: document.getElementById('server-local-logpath').value
    };

    if (!body.name || !body.host) {
        alert('Nom et hôte obligatoires');
        return;
    }

    await fetch(`${API}/servers/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body)
    });

    ['server-name','server-host','server-logpath','server-local-logpath','server-username'].forEach(id => {
        document.getElementById(id).value = '';
    });

    loadServers();
}

async function deleteServer(id) {
    if (!confirm('Supprimer ce serveur et tous ses logs ?')) return;
    stopWatching(id);
    await fetch(`${API}/servers/${id}`, { method: 'DELETE' });
    loadServers();
}

// ─── SURVEILLANCE TEMPS RÉEL ──────────────────────────────
function toggleWatch(serverId, filePath) {
    const btn = document.getElementById(`watch-btn-${serverId}`);
    if (watchIntervals[serverId]) {
        stopWatching(serverId);
        btn.textContent = '▶️ Surveiller';
        btn.classList.remove('btn-primary');
        btn.classList.add('btn-secondary');
    } else {
        startWatching(serverId, filePath);
        btn.textContent = '⏹️ Arrêter';
        btn.classList.remove('btn-secondary');
        btn.classList.add('btn-primary');
    }
}

function startWatching(serverId, filePath) {
    syncServer(serverId, filePath);
    watchIntervals[serverId] = setInterval(() => {
        syncServer(serverId, filePath);
    }, 5000);
}

function stopWatching(serverId) {
    if (watchIntervals[serverId]) {
        clearInterval(watchIntervals[serverId]);
        delete watchIntervals[serverId];
    }
}

async function syncServer(serverId, filePath) {
    try {
        const res = await fetch(`${API}/logs/watch`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ server_id: serverId, file_path: filePath })
        });
        const data = await res.json();

        const dashActive = document.getElementById('page-dashboard').classList.contains('active');
        const logsActive = document.getElementById('page-logs').classList.contains('active');
        if (dashActive) loadDashboard();
        if (logsActive) loadLogs(currentPage);

        // Indicateur visuel sur la carte serveur
        const card = document.getElementById(`server-card-${serverId}`);
        if (card) {
            let indicator = card.querySelector('.sync-indicator');
            if (!indicator) {
                indicator = document.createElement('span');
                indicator.className = 'sync-indicator';
                indicator.style.cssText = 'font-size:11px;color:#16a34a;margin-left:8px;';
                card.querySelector('.server-details').appendChild(indicator);
            }
            const now = new Date().toLocaleTimeString('fr-FR');
            indicator.textContent = `✅ Synchro à ${now} — ${data.count} logs`;
        }
    } catch (e) {
        console.error('Erreur sync:', e);
    }
}

// ─── LOGS ─────────────────────────────────────────────────
async function loadLogs(page = 1) {
    currentPage = page;
    const server = document.getElementById('filter-server').value;
    const level = document.getElementById('filter-level').value;
    const search = document.getElementById('filter-search').value;

    let url = `${API}/logs/?page=${page}&per_page=50`;
    if (server) url += `&server_id=${server}`;
    if (level) url += `&level=${level}`;
    if (search) url += `&search=${encodeURIComponent(search)}`;

    const res = await fetch(url);
    const data = await res.json();

    const tbody = document.getElementById('logs-tbody');
    if (data.logs.length === 0) {
        tbody.innerHTML = '<tr><td colspan="5" style="text-align:center;color:#64748b;padding:32px">Aucun log trouvé</td></tr>';
    } else {
        tbody.innerHTML = data.logs.map(log => `
            <tr>
                <td style="white-space:nowrap;color:#64748b">${formatTimestamp(log.timestamp)}</td>
                <td><span class="badge badge-${log.level}">${log.level}</span></td>
                <td>${escapeHtml(log.message || '')}</td>
                <td style="color:#64748b">${log.source || '—'}</td>
                <td style="color:#64748b">${log.server_id}</td>
            </tr>
        `).join('');
    }

    renderPagination(data.pages, page);
}

function renderPagination(total, current) {
    const container = document.getElementById('pagination');
    if (total <= 1) { container.innerHTML = ''; return; }
    let html = '';
    for (let i = 1; i <= total; i++) {
        html += `<button class="${i === current ? 'active' : ''}" onclick="loadLogs(${i})">${i}</button>`;
    }
    container.innerHTML = html;
}

async function loadFilterServers() {
    const res = await fetch(`${API}/servers/`);
    const servers = await res.json();
    const select = document.getElementById('filter-server');
    select.innerHTML = '<option value="">Tous les serveurs</option>';
    servers.forEach(s => {
        select.innerHTML += `<option value="${s.id}">${s.name}</option>`;
    });
}

function exportCSV() {
    const server = document.getElementById('filter-server').value;
    const level = document.getElementById('filter-level').value;
    const search = document.getElementById('filter-search').value;

    let url = `${API}/logs/export?`;
    if (server) url += `&server_id=${server}`;
    if (level) url += `&level=${level}`;
    if (search) url += `&search=${encodeURIComponent(search)}`;

    window.location.href = url;
}

// ─── IMPORT ───────────────────────────────────────────────
async function loadImportServers() {
    const res = await fetch(`${API}/servers/`);
    const servers = await res.json();

    ['import-server', 'fetch-server'].forEach(id => {
        const select = document.getElementById(id);
        select.innerHTML = '<option value="">Sélectionner un serveur</option>';
        servers.forEach(s => {
            select.innerHTML += `<option value="${s.id}">${s.name}</option>`;
        });
    });
}

async function importFile() {
    const serverId = document.getElementById('import-server').value;
    const file = document.getElementById('import-file').files[0];
    const result = document.getElementById('import-result');

    if (!serverId || !file) {
        result.innerHTML = '<div class="msg-error">Sélectionnez un serveur et un fichier.</div>';
        return;
    }

    const formData = new FormData();
    formData.append('file', file);
    formData.append('server_id', serverId);

    const res = await fetch(`${API}/logs/import`, { method: 'POST', body: formData });
    const data = await res.json();

    if (res.ok) {
        result.innerHTML = `<div class="msg-success">✅ ${data.message}</div>`;
    } else {
        result.innerHTML = `<div class="msg-error">❌ ${data.error}</div>`;
    }
}

async function fetchLogs() {
    const serverId = document.getElementById('fetch-server').value;
    const result = document.getElementById('fetch-result');

    if (!serverId) {
        result.innerHTML = '<div class="msg-error">Sélectionnez un serveur.</div>';
        return;
    }

    result.innerHTML = '<div class="msg-success">⏳ Récupération en cours...</div>';
    const res = await fetch(`${API}/logs/fetch/${serverId}`, { method: 'POST' });
    const data = await res.json();

    if (res.ok) {
        result.innerHTML = `<div class="msg-success">✅ ${data.message}</div>`;
    } else {
        result.innerHTML = `<div class="msg-error">❌ Erreur lors de la récupération</div>`;
    }
}

// ─── UTILS ────────────────────────────────────────────────
function escapeHtml(text) {
    return text.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
}

function formatTimestamp(ts) {
    const date = new Date(ts);
    return date.toLocaleString('fr-FR', {
        timeZone: 'Europe/Paris',
        year: 'numeric',
        month: '2-digit',
        day: '2-digit',
        hour: '2-digit',
        minute: '2-digit',
        second: '2-digit'
    });
}
// ─── INIT ─────────────────────────────────────────────────
loadDashboard();
loadFilterServers();