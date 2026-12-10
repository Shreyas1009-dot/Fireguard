import React, { useState } from 'react';
import { DEMO_INCIDENTS } from '../data/demoData';
import { Flame, ShieldCheck, MapPin } from 'lucide-react';

export default function RadioLogPanel({ selectedIncident, onSelectIncident, dataMode = 'REAL', realIncidents = [] }) {
  const [typeFilter, setTypeFilter] = useState('ALL');
  const isReal = dataMode === 'REAL';

  const baseIncidents = isReal ? realIncidents : DEMO_INCIDENTS;

  const normalizedIncidents = baseIncidents.map((inc, idx) => ({
    id: inc.incident_id || inc.id || `inc_${idx}`,
    type: inc.type || (inc.fire_confidence > (inc.smoke_confidence || 0) ? 'fire' : 'smoke'),
    severity: inc.severity || 'LOW',
    confidence: inc.confidence !== undefined ? inc.confidence : (inc.fire_confidence || 0),
    locationName: inc.locationName || inc.location || 'Location unavailable',
    zone: inc.zone || inc.zone_name || '',
    timestamp: inc.timestamp || inc.created_at || null,
    detectedAgo: inc.detectedAgo || null,
    raw: inc,
  }));

  const filteredIncidents = normalizedIncidents.filter((inc) => {
    if (typeFilter === 'FIRE') return inc.type === 'fire';
    if (typeFilter === 'SMOKE') return inc.type === 'smoke';
    if (typeFilter === 'SAFE') return inc.type === 'safe';
    return true;
  });

  return (
    <div className="ops-panel" style={{ flex: 1, display: 'flex', flexDirection: 'column', height: '100%' }}>
      {/* Header */}
      <div className="ops-panel-header">
        <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
          <Flame size={14} color="var(--color-fire)" />
          <span>ACTIVE INCIDENTS ({filteredIncidents.length})</span>
        </div>
        <span className={`data-mode-badge ${isReal ? 'real' : 'demo'}`} style={{ fontSize: '8px' }}>
          {isReal ? '● REAL DATA' : '◆ DEMO FEED'}
        </span>
      </div>

      {/* Filter Tabs */}
      <div style={{ padding: '6px 8px', borderBottom: '1px solid var(--border-subtle)', display: 'flex', gap: '4px', backgroundColor: 'var(--bg-panel)' }}>
        {['ALL', 'FIRE', 'SMOKE', 'SAFE'].map((f) => (
          <button
            key={f}
            onClick={() => setTypeFilter(f)}
            style={{
              padding: '2px 8px',
              backgroundColor: typeFilter === f ? 'var(--bg-card)' : 'transparent',
              border: `1px solid ${typeFilter === f ? 'var(--border-main)' : 'transparent'}`,
              borderRadius: '2px',
              color: typeFilter === f ? 'var(--text-primary)' : 'var(--text-secondary)',
              fontSize: '10px',
              fontFamily: 'var(--font-mono)',
              cursor: 'pointer',
              fontWeight: typeFilter === f ? 600 : 400
            }}
          >
            {f}
          </button>
        ))}
      </div>

      {/* Incident List */}
      <div style={{ flex: 1, overflowY: 'auto', padding: '6px 8px', display: 'flex', flexDirection: 'column', gap: '6px' }}>
        {filteredIncidents.length === 0 ? (
          <div style={{ flex: 1, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', padding: '24px 16px', textAlign: 'center' }}>
            <ShieldCheck size={28} color="var(--color-safe)" style={{ marginBottom: '8px' }} />
            <div style={{ fontSize: '11px', fontWeight: 700, color: 'var(--text-primary)', marginBottom: '4px', letterSpacing: '0.04em' }}>
              NO ACTIVE FIREGUARD INCIDENTS
            </div>
            <div style={{ fontSize: '10px', color: 'var(--text-secondary)', maxWidth: '240px', lineHeight: 1.4 }}>
              {isReal
                ? 'All monitored sectors currently clear. Satellite thermal observations are logged under the SAT layer on the map.'
                : 'No synthetic demo incidents match this filter.'}
            </div>
          </div>
        ) : (
          filteredIncidents.map((inc) => {
            const isSelected = selectedIncident && selectedIncident.id === inc.id;
            const isFire = inc.type === 'fire';
            const isSmoke = inc.type === 'smoke';

            const badgeColor = isFire ? 'var(--color-fire)' : isSmoke ? 'var(--color-smoke)' : 'var(--color-safe)';
            const badgeBg = isFire ? 'var(--color-fire-bg)' : isSmoke ? 'var(--color-smoke-bg)' : 'var(--color-safe-bg)';

            return (
              <div
                key={inc.id}
                onClick={() => onSelectIncident && onSelectIncident(inc)}
                style={{
                  padding: '8px 10px',
                  backgroundColor: isSelected ? 'var(--bg-active)' : 'var(--bg-card)',
                  border: `1px solid ${isSelected ? 'var(--border-focus)' : 'var(--border-subtle)'}`,
                  borderLeft: `3px solid ${badgeColor}`,
                  borderRadius: '2px',
                  cursor: 'pointer',
                  transition: 'background 0.1s ease'
                }}
              >
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '3px' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                    <span className="font-mono" style={{ fontSize: '11px', fontWeight: 600, color: 'var(--text-primary)' }}>
                      {inc.id}
                    </span>
                    <span
                      style={{
                        fontSize: '9px',
                        fontWeight: 700,
                        padding: '1px 5px',
                        borderRadius: '2px',
                        backgroundColor: badgeBg,
                        color: badgeColor
                      }}
                    >
                      {inc.severity}
                    </span>
                  </div>

                  <span className="font-mono" style={{ fontSize: '10px', color: 'var(--text-secondary)' }}>
                    {inc.detectedAgo || (inc.timestamp ? new Date(inc.timestamp).toLocaleTimeString() : 'RECENT')}
                  </span>
                </div>

                <div style={{ fontSize: '11px', fontWeight: 500, color: 'var(--text-primary)', marginBottom: '2px' }}>
                  {inc.type === 'fire' ? 'Fire detected' : inc.type === 'smoke' ? 'Smoke detected' : 'Contained / Safe'} — {Math.round((inc.confidence || 0) * 100)}% confidence
                </div>

                <div style={{ fontSize: '10px', color: 'var(--text-secondary)', display: 'flex', alignItems: 'center', gap: '4px' }}>
                  <MapPin size={10} color="var(--text-disabled)" />
                  <span>{inc.locationName || 'Location unavailable'} {inc.zone ? `(${inc.zone})` : ''}</span>
                </div>
              </div>
            );
          })
        )}
      </div>
    </div>
  );
}
