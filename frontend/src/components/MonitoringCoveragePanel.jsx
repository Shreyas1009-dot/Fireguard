import React from 'react';
import { DEMO_COVERAGE } from '../data/demoData';
import { Activity, Satellite } from 'lucide-react';

export default function MonitoringCoveragePanel({ dataMode = 'REAL', systemHealth = null }) {
  const isReal = dataMode === 'REAL';
  const cameraSources = systemHealth?.camera_sources;
  const realCamerasOnline = cameraSources?.sources_online || 0;
  const realCamerasTotal = cameraSources?.sources_total || 0;

  return (
    <div className="ops-panel" style={{ padding: '10px 12px', display: 'flex', flexDirection: 'column', gap: '8px' }}>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', borderBottom: '1px solid var(--border-subtle)', paddingBottom: '4px' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
          <Activity size={13} color="var(--color-safe)" />
          <span style={{ fontSize: '11px', fontWeight: 600, color: 'var(--text-primary)' }}>
            MONITORING COVERAGE
          </span>
        </div>
        <span className={`data-mode-badge ${isReal ? 'real' : 'demo'}`} style={{ fontSize: '8px' }}>
          {isReal ? '● REAL STATUS' : '◆ DEMO INFRASTRUCTURE'}
        </span>
      </div>

      {isReal ? (
        <>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '6px' }}>
            <div style={{ padding: '4px 6px', backgroundColor: 'var(--bg-card)', border: '1px solid var(--border-subtle)', borderRadius: '2px' }}>
              <span style={{ fontSize: '8px', color: 'var(--text-disabled)', display: 'block' }}>VISUAL SOURCES</span>
              <span className="font-mono" style={{ fontSize: '11px', fontWeight: 700, color: realCamerasTotal > 0 ? 'var(--color-safe)' : 'var(--text-secondary)' }}>
                {realCamerasTotal > 0 ? `${realCamerasOnline} / ${realCamerasTotal}` : '0 CONNECTED'}
              </span>
            </div>

            <div style={{ padding: '4px 6px', backgroundColor: 'var(--bg-card)', border: '1px solid var(--border-subtle)', borderRadius: '2px' }}>
              <span style={{ fontSize: '8px', color: 'var(--text-disabled)', display: 'block' }}>SATELLITE SENSORS</span>
              <span className="font-mono" style={{ fontSize: '11px', fontWeight: 700, color: 'var(--color-safe)' }}>
                MODIS + VIIRS
              </span>
            </div>

            <div style={{ padding: '4px 6px', backgroundColor: 'var(--bg-card)', border: '1px solid var(--border-subtle)', borderRadius: '2px' }}>
              <span style={{ fontSize: '8px', color: 'var(--text-disabled)', display: 'block' }}>CAMERA STATUS</span>
              <span className="font-mono" style={{ fontSize: '10px', color: realCamerasTotal > 0 ? 'var(--color-safe)' : 'var(--color-smoke)' }}>
                {realCamerasTotal > 0 ? `${realCamerasOnline} ONLINE` : 'NO CONNECTED CAMERA SOURCES'}
              </span>
            </div>
          </div>

          {/* Operational Subtitle */}
          <div style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '9px', fontFamily: 'var(--font-mono)', color: 'var(--text-secondary)', paddingTop: '2px' }}>
            <Satellite size={11} color="var(--color-info)" />
            <span>SATELLITE THERMAL COVERAGE ACTIVE · VISUAL SOURCES AVAILABLE: {realCamerasTotal}</span>
          </div>
        </>
      ) : (
        <>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '6px' }}>
            <div style={{ padding: '4px 6px', backgroundColor: 'var(--bg-card)', border: '1px solid var(--border-subtle)', borderRadius: '2px' }}>
              <span style={{ fontSize: '8px', color: 'var(--text-disabled)', display: 'block' }}>CAMERAS ONLINE</span>
              <span className="font-mono" style={{ fontSize: '11px', fontWeight: 700, color: 'var(--color-safe)' }}>
                {DEMO_COVERAGE.camerasOnline} / {DEMO_COVERAGE.camerasTotal}
              </span>
            </div>

            <div style={{ padding: '4px 6px', backgroundColor: 'var(--bg-card)', border: '1px solid var(--border-subtle)', borderRadius: '2px' }}>
              <span style={{ fontSize: '8px', color: 'var(--text-disabled)', display: 'block' }}>ACTIVE ZONES</span>
              <span className="font-mono" style={{ fontSize: '11px', fontWeight: 700, color: 'var(--text-primary)' }}>
                {DEMO_COVERAGE.activeZones}
              </span>
            </div>

            <div style={{ padding: '4px 6px', backgroundColor: 'var(--bg-card)', border: '1px solid var(--border-subtle)', borderRadius: '2px' }}>
              <span style={{ fontSize: '8px', color: 'var(--text-disabled)', display: 'block' }}>LAST IMAGE</span>
              <span className="font-mono" style={{ fontSize: '10px', color: 'var(--text-primary)' }}>
                {DEMO_COVERAGE.lastImageSecAgo} sec ago
              </span>
            </div>
          </div>

          {/* Zone Status Matrix */}
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', overflowX: 'auto', paddingTop: '2px' }}>
            <span style={{ fontSize: '9px', color: 'var(--text-disabled)', fontWeight: 600 }}>ZONE MATRIX:</span>
            {DEMO_COVERAGE.zones.map((z) => {
              const isFire = z.status === 'FIRE';
              const isWarn = z.status === 'WARN';
              const color = isFire ? 'var(--color-fire)' : isWarn ? 'var(--color-smoke)' : 'var(--color-safe)';

              return (
                <div key={z.name} style={{ display: 'flex', alignItems: 'center', gap: '3px', fontSize: '9px', fontFamily: 'var(--font-mono)' }}>
                  <span style={{ width: '5px', height: '5px', borderRadius: '50%', backgroundColor: color }} />
                  <span style={{ color: 'var(--text-secondary)' }}>{z.name}</span>
                </div>
              );
            })}
          </div>
        </>
      )}
    </div>
  );
}
