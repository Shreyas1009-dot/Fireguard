import React from 'react';

export default function StatusBar({ backendOnline = false, dataMode = 'REAL', lastUpdated, observationCount = 0, systemHealth }) {
  const isReal = dataMode === 'REAL';
  const firmsStatus = systemHealth?.nasa_firms?.health_status || systemHealth?.nasa_firms?.status || 'UNKNOWN';
  const modelStatus = systemHealth?.yolo_model?.status || 'UNKNOWN';
  const cameraStatus = systemHealth?.camera_sources?.status || 'NO_SOURCES';

  const statusIndicator = (status) => {
    const colors = {
      CONNECTED: 'var(--color-safe)', OPERATIONAL: 'var(--color-safe)',
      READY: 'var(--color-safe)', ONLINE: 'var(--color-safe)',
      CONFIGURED: 'var(--color-safe)',
      STALE: 'var(--color-smoke)', UNKNOWN: 'var(--text-disabled)',
      UNAVAILABLE: 'var(--color-fire)', OFFLINE: 'var(--color-fire)',
      NOT_CONFIGURED: 'var(--text-disabled)', NOT_AVAILABLE: 'var(--text-disabled)',
      NOT_INITIALIZED: 'var(--text-disabled)', NO_SOURCES: 'var(--text-disabled)',
      ERROR: 'var(--color-fire)',
    };
    return colors[status] || 'var(--text-disabled)';
  };

  return (
    <footer style={{
      height: '22px', display: 'flex', alignItems: 'center', justifyContent: 'space-between',
      padding: '0 12px', backgroundColor: 'var(--bg-panel)',
      borderTop: '1px solid var(--border-main)', flexShrink: 0,
    }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
        <span style={{ fontSize: '8px', fontFamily: 'var(--font-mono)', color: backendOnline ? 'var(--color-safe)' : 'var(--color-fire)', fontWeight: 600 }}>
          ● {backendOnline ? 'BACKEND ONLINE' : 'BACKEND OFFLINE'}
        </span>

        {isReal && (
          <>
            <span style={{ fontSize: '8px', fontFamily: 'var(--font-mono)', color: statusIndicator(firmsStatus), fontWeight: 600 }}>
              FIRMS: {firmsStatus}
            </span>
            <span style={{ fontSize: '8px', fontFamily: 'var(--font-mono)', color: statusIndicator(modelStatus), fontWeight: 600 }}>
              YOLO: {modelStatus}
            </span>
            <span style={{ fontSize: '8px', fontFamily: 'var(--font-mono)', color: statusIndicator(cameraStatus), fontWeight: 600 }}>
              CAMERAS: {cameraStatus}
            </span>
          </>
        )}
      </div>

      <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
        {isReal && observationCount > 0 && (
          <span style={{ fontSize: '8px', fontFamily: 'var(--font-mono)', color: 'var(--text-secondary)' }}>
            {observationCount} OBS
          </span>
        )}
        {lastUpdated && (
          <span style={{ fontSize: '8px', fontFamily: 'var(--font-mono)', color: 'var(--text-disabled)' }}>
            UPDATED: {new Date(lastUpdated).toLocaleTimeString()}
          </span>
        )}
        <span className={`data-mode-badge ${isReal ? 'real' : 'demo'}`} style={{ fontSize: '7px' }}>
          {isReal ? 'REAL' : 'DEMO'}
        </span>
      </div>
    </footer>
  );
}
