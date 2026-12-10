/**
 * FIREGUARD AI - Alerts API Client
 */

import { request } from './client';

export async function getAlerts() {
  return request('/api/alerts');
}

export async function getAlert(alertId) {
  return request(`/api/alerts/${alertId}`);
}

export async function getAlertProviderStatus() {
  return request('/api/alerts/provider/status');
}

export async function sendWhatsAppTestMessage() {
  return request('/api/alerts/test-whatsapp', { method: 'POST' });
}

export async function sendWhatsAppIncidentAlert(incidentId = null) {
  const query = incidentId ? `?incident_id=${encodeURIComponent(incidentId)}` : '';
  return request(`/api/alerts/send-incident-whatsapp${query}`, { method: 'POST' });
}
