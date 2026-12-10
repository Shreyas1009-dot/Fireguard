/**
 * FIREGUARD AI - Fire Data (Observations) API Client
 * 
 * Interfaces with satellite observation endpoints.
 * Never calls external APIs directly — all data comes through the backend.
 */

import { request } from './client';

export async function getRegions() {
  return request('/api/regions');
}

export async function getObservations(limit = 500, hours = null, bbox = null, region = null) {
  const params = new URLSearchParams();
  params.append('limit', limit.toString());
  if (hours !== null) params.append('hours', hours.toString());
  if (bbox) params.append('bbox', bbox);
  if (region) params.append('region', region);
  const query = params.toString() ? `?${params.toString()}` : '';
  return request(`/api/observations${query}`);
}

export async function getObservation(observationId) {
  return request(`/api/observations/${observationId}`);
}

export async function refreshObservations(force = false, bbox = null, region = null) {
  const params = new URLSearchParams();
  if (force) params.append('force', 'true');
  if (bbox) params.append('bbox', bbox);
  if (region) params.append('region', region);
  const query = params.toString() ? `?${params.toString()}` : '';
  return request(`/api/observations/refresh${query}`, { method: 'POST' });
}

export async function createIncidentFromObservation(observationId, locationName = null) {
  return request('/api/incidents/from-observation', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      observation_id: observationId,
      location_name: locationName,
    }),
  });
}
