/**
 * CalmGuard — Frontend JavaScript
 * API helper, auth utilities, and shared UI functions.
 * No frameworks. Vanilla JS only.
 */

// ============================================================
// Configuration
// ============================================================
const API_BASE = window.location.origin;

// ============================================================
// API Helper
// ============================================================

/**
 * Make an API request with default headers.
 * Automatically attaches Content-Type and Authorization if token exists.
 * @param {string} endpoint - API path, e.g. '/api/guardian/login'
 * @param {object} options  - fetch options (method, body, headers, etc.)
 * @returns {Promise<Response>}
 */
async function api(endpoint, options = {}) {
    const url = API_BASE + endpoint;
    const token = localStorage.getItem('cg_token');

    const headers = {
        'Content-Type': 'application/json',
        ...options.headers
    };

    if (token && !headers['Authorization']) {
        headers['Authorization'] = 'Bearer ' + token;
    }

    return fetch(url, {
        ...options,
        headers
    });
}

// ============================================================
// Auth Utilities
// ============================================================

/**
 * Check if user is authenticated.
 * @returns {boolean}
 */
function isAuthenticated() {
    return !!localStorage.getItem('cg_token');
}

/**
 * Get the stored guardian profile.
 * @returns {object|null}
 */
function getGuardian() {
    const data = localStorage.getItem('cg_guardian');
    return data ? JSON.parse(data) : null;
}

/**
 * Log out — clear stored credentials and redirect to login.
 */
function logout() {
    localStorage.removeItem('cg_token');
    localStorage.removeItem('cg_guardian');
    window.location.href = '/login';
}

/**
 * Require authentication. Redirects to login if not authenticated.
 * Call at the top of protected pages.
 */
function requireAuth() {
    if (!isAuthenticated()) {
        window.location.href = '/login';
    }
}

// ============================================================
// UI Helpers
// ============================================================

/**
 * Show an alert banner.
 * @param {HTMLElement} el    - The alert banner element
 * @param {string}     msg   - Message to display
 * @param {string}     type  - 'error' or 'success'
 */
function showAlert(el, msg, type) {
    el.textContent = msg;
    el.className = 'alert-banner visible ' + type;
}

/**
 * Hide an alert banner.
 * @param {HTMLElement} el - The alert banner element
 */
function hideAlert(el) {
    el.classList.remove('visible');
}

/**
 * Format an ISO date string for display.
 * @param {string} isoStr - ISO 8601 date string
 * @returns {string} Formatted date
 */
function formatDate(isoStr) {
    if (!isoStr) return '—';
    const d = new Date(isoStr);
    return d.toLocaleString(undefined, {
        month: 'short',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
    });
}

/**
 * Get human-readable stress state label.
 * @param {string} state - 'GREEN', 'YELLOW', or 'RED'
 * @returns {string}
 */
function stressLabel(state) {
    const labels = {
        GREEN: 'Calm',
        YELLOW: 'Elevated',
        RED: 'Critical'
    };
    return labels[state] || state;
}

/**
 * Get CSS class for a stress state.
 * @param {string} state
 * @returns {string}
 */
function stressClass(state) {
    return (state || 'GREEN').toLowerCase();
}
