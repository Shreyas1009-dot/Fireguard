/**
 * FIREGUARD AI - Visual Sources API Client
 */

import { request } from './client';

export async function getSources(enabledOnly = false) {
  const query = enabledOnly ? '?enabled_only=true' : '';
  return request(`/api/sources${query}`);
}

export async function getSource(sourceId) {
  return request(`/api/sources/${sourceId}`);
}

export async function updateSource(sourceId, updates) {
  return request(`/api/sources/${sourceId}`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(updates),
  });
}
