/**
 * Structured frontend logger for PrivaTrace.
 *
 * - Emits ECS-compatible JSON to the browser console (visible in DevTools and
 *   any browser-side log collector / extension).
 * - Ships ERROR and WARN events to the backend POST /api/log so they appear in
 *   the server-side SIEM stream as structured JSON alongside backend events.
 *
 * Usage:
 *   import log from '@/logger';          // or '../logger' etc.
 *   log.info('file_analyzed', { file_name: 'report.pdf', entity_count: 7 });
 *   log.error('analysis_failed', { error_message: err.message }, err);
 */

// SMART-ROUTING: mirrors the pattern in SecureChat.jsx / Dashboard.jsx
const API_BASE_URL = window.location.origin.includes('localhost:3000')
  ? 'http://localhost:8001/api'
  : '/api';

const SERVICE_NAME = 'privatrace-ui';

/** @param {'DEBUG'|'INFO'|'WARN'|'ERROR'} level */
function _buildEntry(level, action, extra, err) {
  const entry = {
    '@timestamp': new Date().toISOString(),
    'log.level': level,
    'service.name': SERVICE_NAME,
    'event.action': action,
    'url.path': window.location.pathname,
    ...extra,
  };
  if (err) {
    entry['error.type'] = err.name || 'Error';
    entry['error.message'] = err.message;
    // Axios response detail
    if (err.response?.data?.detail) {
      entry['error.detail'] = err.response.data.detail;
    }
    if (err.response?.status) {
      entry['http.response.status_code'] = err.response.status;
    }
  }
  return entry;
}

/** Fire-and-forget: send ERROR and WARN to backend so they reach the SIEM. */
async function _ship(entry) {
  try {
    await fetch(`${API_BASE_URL}/log`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(entry),
      // Don't let a logging failure block the UI
      keepalive: true,
    });
  } catch {
    // Intentionally silent — logging must never break the app
  }
}

const log = {
  debug(action, extra = {}) {
    const entry = _buildEntry('DEBUG', action, extra, null);
    console.debug('[privatrace]', JSON.stringify(entry));
  },

  info(action, extra = {}) {
    const entry = _buildEntry('INFO', action, extra, null);
    console.info('[privatrace]', JSON.stringify(entry));
  },

  warn(action, extra = {}, err = null) {
    const entry = _buildEntry('WARN', action, extra, err);
    console.warn('[privatrace]', JSON.stringify(entry));
    _ship(entry);
  },

  error(action, extra = {}, err = null) {
    const entry = _buildEntry('ERROR', action, extra, err);
    console.error('[privatrace]', JSON.stringify(entry));
    _ship(entry);
  },
};

export default log;
