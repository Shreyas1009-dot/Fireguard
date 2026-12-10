/**
 * FIREGUARD AI - System Health API Client
 */

import { request } from './client';

export async function getHealth() {
  return request('/api/health');
}

export async function getDetailedHealth() {
  return request('/api/health/detailed');
}

export async function getSystemConfig() {
  return request('/api/system/config');
}
