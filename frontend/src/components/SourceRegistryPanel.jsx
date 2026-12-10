import React, { useState, useEffect, useCallback } from 'react';
import { getSources, updateSource } from '../api/sources';
import { Camera } from 'lucide-react';

export default function SourceRegistryPanel() {
  const [sources, setSources] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const fetchSources = useCallback(async () => {
    try {
      const data = await getSources();
      setSources(data || []);
      setError(null);
    } catch (e) {
      setError('Failed to load sources');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchSources();
    const interval = setInterval(fetchSources, 15000);
    return () => clearInterval(interval);
  }, [fetchSources]);

  const handleToggle = async (sourceId, enabled) => {
    try {
      await updateSource(sourceId, { enabled: !enabled });
      await fetchSources();
    } catch {
      // Handle error
    }
  };

  const statusColor = (status) => {
    switch (status) {
      case 'ONLINE': return 'var(--color-safe)';
      case 'OFFLINE': return 'var(--color-fire)';
      case 'STALE': return 'var(--color-smoke)';
      default: return 'var(--text-disabled)';
    }
  };

  return (
    <div className="ops-panel" style={{ flex: 1, display: 'flex', flexDirection: 'column' }}>
      <div className="ops-panel-header">
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <Camera size={14} color="var(--color-info)" />
          <span>VISUAL SOURCE REGISTRY</span>
          <span className="font-mono" style={{ fontSize: '10px', color: 'var(--text-secondary)' }}>
            {sources.length} SOURCES
          </span>
        </div>
      </div>

      <div style={{ flex: 1, overflow: 'auto', padding: '8px' }}>
        {loading && (
          <div style={{ textAlign: 'center', padding: '40px', color: 'var(--text-secondary)', fontSize: '11px' }}>
            Loading sources...
          </div>
        )}

        {!loading && error && (
          <div style={{ textAlign: 'center', padding: '40px', color: 'var(--text-secondary)', fontSize: '11px' }}>
            {error}
          </div>
        )}

        {!loading && !error && sources.length === 0 && (
          <div style={{ textAlign: 'center', padding: '40px' }}>
            <div style={{ fontSize: '12px', fontWeight: 700, color: 'var(--text-primary)', marginBottom: '8px' }}>
              NO VISUAL SOURCES REGISTERED
            </div>
            <div style={{ fontSize: '10px', color: 'var(--text-secondary)', lineHeight: 1.5 }}>
              Camera coverage not available.<br />
              Sources can be registered via the backend API.
            </div>
          </div>
        )}

        {sources.map(source => (
          <div key={source.source_id} style={{
            padding: '10px', marginBottom: '6px',
            backgroundColor: 'var(--bg-card)', border: '1px solid var(--border-main)',
            borderRadius: '4px',
          }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '4px' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                <span style={{ fontSize: '11px', fontWeight: 700, color: 'var(--text-primary)' }}>
                  {source.name}
                </span>
                <span style={{ fontSize: '8px', padding: '1px 4px', borderRadius: '2px', backgroundColor: 'var(--bg-hover)', color: 'var(--text-secondary)', fontFamily: 'var(--font-mono)' }}>
                  {source.source_type}
                </span>
              </div>
              <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                <span style={{ fontSize: '9px', fontWeight: 600, color: statusColor(source.status) }}>
                  ● {source.status}
                </span>
                <button
                  onClick={() => handleToggle(source.source_id, source.enabled)}
                  style={{
                    fontSize: '8px', padding: '2px 6px', border: '1px solid var(--border-main)',
                    borderRadius: '2px', cursor: 'pointer', fontFamily: 'var(--font-mono)',
                    backgroundColor: source.enabled ? 'rgba(67,160,71,0.1)' : 'var(--bg-hover)',
                    color: source.enabled ? 'var(--color-safe)' : 'var(--text-disabled)',
                  }}
                >
                  {source.enabled ? 'ENABLED' : 'DISABLED'}
                </button>
              </div>
            </div>
            <div className="font-mono" style={{ fontSize: '9px', color: 'var(--text-secondary)' }}>
              {source.latitude != null ? `Lat: ${source.latitude.toFixed(4)}, Lng: ${source.longitude.toFixed(4)}` : 'Location: NOT SET'}
              {source.last_seen && ` · Last seen: ${source.last_seen}`}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
