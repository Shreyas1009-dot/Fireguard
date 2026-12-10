/**
 * FIREGUARD AI - Incidents API Client
 * Phase 6: Alerts moved to alerts.js. Added createIncidentFromObservation.
 */

import { request } from './client';

export async function getIncidents(status, minRiskScore) {
  const params = new URLSearchParams();
  if (status) params.append('status', status);
  if (minRiskScore !== undefined) params.append('min_risk_score', minRiskScore.toString());
  const query = params.toString() ? `?${params.toString()}` : '';
  return request(`/api/incidents${query}`);
}

export async function getIncident(incidentId) {
  return request(`/api/incidents/${incidentId}`);
}

export async function updateIncidentStatus(incidentId, newStatus, notes) {
  return request(`/api/incidents/${incidentId}/status`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ new_status: newStatus, notes }),
  });
}

// Kept for backward compatibility
export async function getAlerts() {
  return request('/api/alerts');
}

export async function getHealth() {
  return request('/api/health');
}
