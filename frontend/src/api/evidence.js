/**
 * FIREGUARD AI - Evidence API Client
 */

import { request } from './client';

export async function getEvidence() {
  return request('/api/evidence');
}

export async function getEvidenceRecord(evidenceId) {
  return request(`/api/evidence/${evidenceId}`);
}

export async function getEvidenceForIncident(incidentId) {
  // Filter client-side from full list (no per-incident endpoint needed)
  const all = await getEvidence();
  return all.filter((ev) => ev.incident_id === incidentId);
}
