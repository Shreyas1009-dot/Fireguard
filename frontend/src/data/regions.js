/**
 * FIREGUARD AI - Geographic Region Presets
 * Shared constants for Region Selector across Map and Application state
 */

export const REGION_PRESETS = {
  GLOBAL: {
    id: 'GLOBAL',
    name: 'GLOBAL',
    label: 'GLOBAL',
    bbox: '-180.0,-90.0,180.0,90.0',
    center: [20.0, 0.0],
    zoom: 2,
    description: 'Worldwide satellite active-fire thermal observations',
  },
  UNITED_STATES: {
    id: 'UNITED_STATES',
    name: 'UNITED STATES',
    label: 'UNITED STATES',
    bbox: '-125.0,24.0,-66.5,49.5',
    center: [39.8283, -98.5795],
    zoom: 4,
    description: 'Contiguous United States (CONUS)',
  },
  OREGON_DESCHUTES: {
    id: 'OREGON_DESCHUTES',
    name: 'OREGON — DESCHUTES NATIONAL FOREST',
    label: 'OREGON — DESCHUTES',
    bbox: '-122.0,43.5,-121.0,44.6',
    center: [44.05, -121.4],
    zoom: 9,
    description: 'Central Oregon / Deschutes National Forest corridor',
  },
  CUSTOM: {
    id: 'CUSTOM',
    name: 'CUSTOM BOUNDING BOX',
    label: 'CUSTOM BBOX',
    bbox: null,
    center: null,
    zoom: 5,
    description: 'User-specified geographical coordinates',
  },
};

