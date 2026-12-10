import React, { useState, useEffect, useCallback } from 'react';
import { DEMO_INCIDENTS } from '../data/demoData';
import { getIncidents, updateIncidentStatus } from '../api/incidents';
import { Flame, Cloud, Search, RefreshCw, Loader2, AlertCircle } from 'lucide-react';

const VALID_TRANSITIONS = {
  DETECTED: ['VERIFIED', 'ACKNOWLEDGED'],
  VERIFIED: ['ACKNOWLEDGED'],
  ACKNOWLEDGED: ['RESPONDING'],
  RESPONDING: ['RESOLVED'],
  RESOLVED: [],
};

const getSeverityColor = (severity) => {
  switch (severity) {
    case 'HIGH': return 'var(--color-fire)';
    case 'MODERATE': return 'var(--color-smoke)';
    case 'LOW': return 'var(--color-info)';
    default: return 'var(--color-safe)';
  }
};

// Normalize a real backend incident into the display schema
function normalizeBackendIncident(inc) {
  return {
    id: inc.incident_id,
    type: inc.fire_type || (inc.fire_confidence > inc.smoke_confidence ? 'fire' : 'smoke'),
    severity: inc.severity || 'LOW',
    confidence: inc.fire_confidence || 0,
    smokeConfidence: inc.smoke_confidence || 0,
    riskScore: inc.risk_score || 0,
    zone: inc.zone_name || 'Unknown Zone',
    locationName: inc.location || 'Location unavailable',
    lat: inc.latitude || null,
    lng: inc.longitude || null,
    timestamp: inc.created_at || new Date().toISOString(),
    status: inc.status || 'DETECTED',
    assignedUnit: 'UNASSIGNED',
    description: inc.description || `${(inc.fire_type || 'fire').toUpperCase()} detected by YOLO26n.`,
    imageRef: inc.image_ref ? `/sample_images/${inc.image_ref.split('/').pop()}` : null,
    boundingBox: inc.first_bbox || null,
    alerts: [],
    isReal: true,
    rawBackend: inc,
  };
}

export default function IncidentsLedgerView({ onOpenDetail, dataMode = 'REAL' }) {
  const isReal = dataMode === 'REAL';
  const [searchTerm, setSearchTerm] = useState('');
  const [statusFilter, setStatusFilter] = useState('ALL');
  const [realIncidents, setRealIncidents] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const [backendError, setBackendError] = useState(null);
  const [lastRefresh, setLastRefresh] = useState(null);
  const [updatingId, setUpdatingId] = useState(null);

  const fetchRealIncidents = useCallback(async () => {
    try {
      setIsLoading(true);
      setBackendError(null);
      const data = await getIncidents();
      setRealIncidents((data || []).map(normalizeBackendIncident));
      setLastRefresh(new Date());
    } catch (err) {
      setBackendError('Backend unavailable — showing demo records only.');
    } finally {
      setIsLoading(false);
    }
  }, []);

  // Poll every 10 seconds
  useEffect(() => {
    fetchRealIncidents();
    const interval = setInterval(fetchRealIncidents, 10000);
    return () => clearInterval(interval);
  }, [fetchRealIncidents]);

  // Use only real incidents in REAL mode, or synthetic demo incidents in DEMO mode
  const allIncidents = isReal ? realIncidents : DEMO_INCIDENTS;

  const filteredIncidents = allIncidents.filter((inc) => {
    const term = searchTerm.toLowerCase();
    const matchesSearch = !term ||
      inc.id.toLowerCase().includes(term) ||
      inc.zone.toLowerCase().includes(term) ||
      inc.locationName.toLowerCase().includes(term);
    const matchesStatus = statusFilter === 'ALL' || inc.status === statusFilter;
    return matchesSearch && matchesStatus;
  });

  const handleStatusUpdate = async (e, inc, newStatus) => {
    e.stopPropagation();
    if (!inc.isReal) return;
    setUpdatingId(inc.id);
    try {
      await updateIncidentStatus(inc.rawBackend.incident_id, newStatus);
      await fetchRealIncidents();
    } catch (err) {
      console.error('Status update failed:', err.message);
    } finally {
      setUpdatingId(null);
    }
  };

  return (
    <div className="ops-panel" style={{ flex: 1, display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
      <div className="ops-panel-header">
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <Flame size={14} color="var(--color-fire)" />
          <span>INCIDENTS DISPATCH LEDGER</span>
          {realIncidents.length > 0 && (
            <span style={{ fontSize: '9px', fontWeight: 700, padding: '1px 6px', borderRadius: '2px', backgroundColor: 'rgba(229,57,53,0.15)', color: 'var(--color-fire)' }}>
              {realIncidents.length} REAL
            </span>
          )}
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          {isLoading && <Loader2 size={12} color="var(--text-disabled)" style={{ animation: 'spin 1s linear infinite' }} />}
          {lastRefresh && (
            <span className="font-mono" style={{ fontSize: '9px', color: 'var(--text-disabled)' }}>
              {lastRefresh.toLocaleTimeString()}
            </span>
          )}
          <button
            onClick={fetchRealIncidents}
            style={{ backgroundColor: 'transparent', border: 'none', color: 'var(--text-secondary)', cursor: 'pointer', display: 'flex', alignItems: 'center', gap: '4px', fontSize: '10px', fontFamily: 'var(--font-mono)' }}
          >
            <RefreshCw size={11} />
            REFRESH
          </button>
        </div>
      </div>

      {/* Backend status / error */}
      {backendError && (
        <div style={{ padding: '6px 12px', backgroundColor: 'rgba(229,57,53,0.08)', borderBottom: '1px solid rgba(229,57,53,0.2)', display: 'flex', alignItems: 'center', gap: '6px', fontSize: '10px', color: 'var(--text-secondary)' }}>
          <AlertCircle size={12} color="var(--color-fire)" />
          {backendError}
        </div>
      )}

      {/* Search & Filter Toolbar */}
      <div style={{ padding: '8px 12px', borderBottom: '1px solid var(--border-subtle)', display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: '12px', backgroundColor: 'var(--bg-panel)' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '6px', flex: 1, maxWidth: '320px', backgroundColor: 'var(--bg-card)', border: '1px solid var(--border-subtle)', borderRadius: '2px', padding: '3px 8px' }}>
          <Search size={13} color="var(--text-disabled)" />
          <input
            type="text"
            placeholder="Filter by ID, Zone, Location..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            style={{ backgroundColor: 'transparent', border: 'none', outline: 'none', color: 'var(--text-primary)', fontFamily: 'var(--font-sans)', fontSize: '11px', width: '100%' }}
          />
        </div>

        <div style={{ display: 'flex', gap: '4px' }}>
          {['ALL', 'DETECTED', 'VERIFIED', 'ACKNOWLEDGED', 'RESPONDING', 'RESOLVED'].map((st) => (
            <button
              key={st}
              onClick={() => setStatusFilter(st)}
              style={{
                padding: '3px 8px',
                backgroundColor: statusFilter === st ? 'var(--bg-card)' : 'transparent',
                border: `1px solid ${statusFilter === st ? 'var(--border-main)' : 'transparent'}`,
                borderRadius: '2px',
                color: statusFilter === st ? 'var(--text-primary)' : 'var(--text-secondary)',
                fontFamily: 'var(--font-mono)',
                fontSize: '9px',
                cursor: 'pointer'
              }}
            >
              {st}
            </button>
          ))}
        </div>
      </div>

      {/* Incidents Table */}
      <div style={{ flex: 1, overflowY: 'auto', padding: '8px 12px' }}>
        <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '11px' }}>
          <thead>
            <tr style={{ borderBottom: '1px solid var(--border-subtle)', color: 'var(--text-disabled)', fontFamily: 'var(--font-mono)', fontSize: '10px' }}>
              <th style={{ padding: '6px 8px' }}>SOURCE</th>
              <th style={{ padding: '6px 8px' }}>INCIDENT ID</th>
              <th style={{ padding: '6px 8px' }}>TYPE</th>
              <th style={{ padding: '6px 8px' }}>SEVERITY</th>
              <th style={{ padding: '6px 8px' }}>ZONE / LOCATION</th>
              <th style={{ padding: '6px 8px' }}>CONFIDENCE</th>
              <th style={{ padding: '6px 8px' }}>STATUS</th>
              <th style={{ padding: '6px 8px' }}>ACTION</th>
            </tr>
          </thead>
          <tbody>
            {filteredIncidents.length === 0 && (
              <tr>
                <td colSpan={8} style={{ padding: '32px 16px', textAlign: 'center', color: 'var(--text-disabled)', fontSize: '11px' }}>
                  {searchTerm || statusFilter !== 'ALL'
                    ? 'No incidents match current filters.'
                    : isReal
                      ? 'NO ACTIVE FIREGUARD INCIDENTS — All sectors clear. Satellite thermal observations are tracked under the GIS Map.'
                      : 'No demo incidents available.'}
                </td>
              </tr>
            )}
            {filteredIncidents.map((inc) => {
              const isFire = inc.type === 'fire';
              const badgeColor = isFire ? 'var(--color-fire)' : inc.type === 'smoke' ? 'var(--color-smoke)' : 'var(--color-safe)';
              const sevColor = getSeverityColor(inc.severity);
              const validNextStates = inc.isReal ? (VALID_TRANSITIONS[inc.status] || []) : [];
              const isUpdating = updatingId === inc.id;

              return (
                <tr
                  key={inc.id}
                  onClick={() => onOpenDetail && onOpenDetail(inc)}
                  style={{ borderBottom: '1px solid var(--border-subtle)', cursor: 'pointer' }}
                  onMouseEnter={(e) => e.currentTarget.style.backgroundColor = 'var(--bg-hover)'}
                  onMouseLeave={(e) => e.currentTarget.style.backgroundColor = 'transparent'}
                >
                  <td style={{ padding: '7px 8px' }}>
                    {inc.isReal ? (
                      <span style={{ fontSize: '8px', fontWeight: 700, padding: '2px 5px', borderRadius: '2px', backgroundColor: 'rgba(229,57,53,0.12)', color: 'var(--color-fire)', fontFamily: 'var(--font-mono)' }}>
                        REAL
                      </span>
                    ) : (
                      <span className="demo-tag-subtle" style={{ fontSize: '8px' }}>DEMO</span>
                    )}
                  </td>
                  <td className="font-mono" style={{ padding: '7px 8px', fontWeight: 600, color: 'var(--text-primary)' }}>{inc.id}</td>
                  <td style={{ padding: '7px 8px', fontWeight: 600, color: badgeColor }}>{inc.type.toUpperCase()}</td>
                  <td style={{ padding: '7px 8px' }}>
                    <span style={{ fontSize: '9px', fontWeight: 700, color: sevColor, padding: '1px 4px', borderRadius: '2px', backgroundColor: 'var(--bg-card)' }}>
                      {inc.severity}
                    </span>
                  </td>
                  <td style={{ padding: '7px 8px' }}>
                    <div style={{ fontSize: '10px', color: 'var(--text-primary)', fontWeight: 500 }}>{inc.locationName}</div>
                    <div className="font-mono" style={{ fontSize: '9px', color: 'var(--text-secondary)' }}>{inc.zone}</div>
                  </td>
                  <td className="font-mono" style={{ padding: '7px 8px', color: 'var(--text-primary)', fontWeight: 600 }}>
                    {(inc.confidence * 100).toFixed(1)}%
                  </td>
                  <td style={{ padding: '7px 8px' }}>
                    <span className="font-mono" style={{ fontSize: '9px', color: 'var(--text-primary)', fontWeight: 600 }}>{inc.status}</span>
                  </td>
                  <td style={{ padding: '7px 8px' }}>
                    <div style={{ display: 'flex', gap: '4px', alignItems: 'center' }} onClick={(e) => e.stopPropagation()}>
                      {/* Lifecycle actions for real incidents */}
                      {inc.isReal && validNextStates.map((nextState) => (
                        <button
                          key={nextState}
                          onClick={(e) => handleStatusUpdate(e, inc, nextState)}
                          disabled={isUpdating}
                          style={{
                            padding: '2px 5px',
                            backgroundColor: 'var(--color-fire-bg)',
                            border: '1px solid rgba(229,57,53,0.3)',
                            borderRadius: '2px',
                            color: 'var(--color-fire)',
                            fontSize: '8px',
                            fontFamily: 'var(--font-mono)',
                            cursor: 'pointer',
                            fontWeight: 600,
                            opacity: isUpdating ? 0.5 : 1
                          }}
                        >
                          {nextState === 'ACKNOWLEDGED' ? 'ACK' :
                            nextState === 'RESPONDING' ? 'RESPOND' :
                              nextState === 'RESOLVED' ? 'RESOLVE' :
                                nextState}
                        </button>
                      ))}
                      <button
                        onClick={(e) => { e.stopPropagation(); onOpenDetail && onOpenDetail(inc); }}
                        style={{ padding: '2px 6px', backgroundColor: 'var(--bg-card)', border: '1px solid var(--border-main)', borderRadius: '2px', color: 'var(--text-primary)', fontSize: '9px', fontFamily: 'var(--font-mono)', cursor: 'pointer' }}
                      >
                        DETAIL →
                      </button>
                    </div>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}
