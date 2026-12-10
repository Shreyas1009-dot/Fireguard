/**
 * FIREGUARD AI - Detection API Client
 * 
 * Interacts with /api/detect and /api/analyze endpoints for real YOLO26n detection.
 */

import { request, API_BASE_URL } from './client';

export async function detectObjects(imageInput, options = {}) {
  const { confThreshold = 0.25 } = options;

  if (imageInput instanceof File || imageInput instanceof Blob) {
    const formData = new FormData();
    formData.append('file', imageInput);
    formData.append('conf_threshold', confThreshold.toString());

    return request('/api/detect', {
      method: 'POST',
      body: formData,
    });
  } else {
    return request('/api/detect', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        image_ref: typeof imageInput === 'string' ? imageInput : 'frame_input',
        conf_threshold: confThreshold,
      }),
    });
  }
}

export async function analyzeImage(imageInput, options = {}) {
  const { confThreshold = 0.25, latitude, longitude, locationName } = options;

  if (imageInput instanceof File || imageInput instanceof Blob) {
    const formData = new FormData();
    formData.append('file', imageInput);
    formData.append('conf_threshold', confThreshold.toString());
    if (latitude !== undefined) formData.append('latitude', latitude.toString());
    if (longitude !== undefined) formData.append('longitude', longitude.toString());
    if (locationName) formData.append('location_name', locationName);

    return request('/api/analyze', {
      method: 'POST',
      body: formData,
    });
  } else {
    return request('/api/analyze', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        image_ref: typeof imageInput === 'string' ? imageInput : 'frame_input',
        conf_threshold: confThreshold,
        latitude,
        longitude,
        location_name: locationName,
      }),
    });
  }
}
