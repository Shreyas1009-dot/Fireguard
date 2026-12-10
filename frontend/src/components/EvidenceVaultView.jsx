import React, { useState, useEffect, useCallback } from 'react';
import { DEMO_INCIDENTS } from '../data/demoData';
import { getEvidence } from '../api/evidence';
import { ShieldCheck, FileText, ChevronDown, Lock, RefreshCw, Loader2, AlertCircle } from 'lucide-react';

// Normalize a real backend evidence record for display
function normalizeBackendEvidence(ev) {
  const primaryDet = ev.bounding_boxes?.[0];
  const isFire = primaryDet?.class_id === 0 || primaryDet?.class_name === 'fire';
  return {
    id: ev.evidence_id,
    incidentId: ev.incident_id,
    type: isFire ? 'fire' : 'smoke',
    severity: ev.severity || 'LOW',
    confidence: ev.fire_confidence || 0,
    smokeConfidence: ev.smoke_confidence || 0,
    riskScore: ev.risk_score || 0,
    locationName: 'See incident record',
    timestamp: ev.timestamp ? new Date(ev.timestamp).toLocaleTimeString('en-GB', { hour12: false }) + ' UTC' : '—',
    imageRef: ev.image_ref ? (ev.image_ref.startsWith('/') ? ev.image_ref : `/sample_images/${ev.image_ref.split('/').pop()}`) : null,
    bounding_boxes: ev.bounding_boxes || [],
    // For image dimensions, fall back to sensible defaults
    image_width: 1280,
    image_height: 720,
    isReal: true,
    rawRecord: ev,
  };
}

// Build demo evidence records from DEMO_INCIDENTS
function buildDemoEvidence() {
  return DEMO_INCIDENTS.map((inc) => ({
    id: `ev_demo_${inc.id}`,
    incidentId: inc.id,
    type: inc.type,
    severity: inc.severity,
    confidence: inc.confidence,
    smokeConfidence: inc.smokeConfidence,
    riskScore: inc.riskScore,
    locationName: inc.locationName,
    timestamp: inc.timestamp,
    imageRef: inc.imageRef,
    bounding_boxes: inc.boundingBox ? [{ ...inc.boundingBox, class_name: inc.type }] : [],
    image_width: 1280,
    image_height: 720,
    isReal: false,
    isDemo: true,
    demoIncident: inc,
  }));
}

export default function EvidenceVaultView({ onSelectIncident, dataMode = 'REAL' }) {
  const isReal = dataMode === 'REAL';
  const [expandedId, setExpandedId] = useState(null);
  const [realEvidence, setRealEvidence] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const [backendError, setBackendError] = useState(null);
  const [lastRefresh, setLastRefresh] = useState(null);

  const fetchEvidence = useCallback(async () => {
    try {
      setIsLoading(true);
      setBackendError(null);
      const data = await getEvidence();
      setRealEvidence((data || []).map(normalizeBackendEvidence));
      setLastRefresh(new Date());
    } catch {
      setBackendError('Backend unavailable — showing demo records only.');
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchEvidence();
    const interval = setInterval(fetchEvidence, 15000);
    return () => clearInterval(interval);
  }, [fetchEvidence]);

  const demoEvidence = buildDemoEvidence();
  const allEvidence = isReal ? realEvidence : demoEvidence;

  return (
    <div className="ops-panel" style={{ flex: 1, display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
      <div className="ops-panel-header">
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <ShieldCheck size={16} color="var(--color-safe)" />
          <span>EVIDENCE & EXPLAINABILITY VAULT</span>
          {realEvidence.length > 0 && (
            <span style={{ fontSize: '9px', fontWeight: 700, padding: '1px 6px', borderRadius: '2px', backgroundColor: 'rgba(229,57,53,0.15)', color: 'var(--color-fire)' }}>
              {realEvidence.length} REAL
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
            onClick={fetchEvidence}
            style={{ backgroundColor: 'transparent', border: 'none', color: 'var(--text-secondary)', cursor: 'pointer', display: 'flex', alignItems: 'center', gap: '4px', fontSize: '10px', fontFamily: 'var(--font-mono)' }}
          >
            <RefreshCw size={11} />
            REFRESH
          </button>
        </div>
      </div>

      {backendError && (
        <div style={{ padding: '6px 12px', backgroundColor: 'rgba(229,57,53,0.08)', borderBottom: '1px solid rgba(229,57,53,0.2)', display: 'flex', alignItems: 'center', gap: '6px', fontSize: '10px', color: 'var(--text-secondary)' }}>
          <AlertCircle size={12} color="var(--color-fire)" />
          {backendError}
        </div>
      )}

      <div style={{ flex: 1, overflowY: 'auto', padding: '14px', display: 'flex', flexDirection: 'column', gap: '14px' }}>
        {allEvidence.length === 0 && (
          <div style={{ flex: 1, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', padding: '40px 16px', textAlign: 'center', color: 'var(--text-secondary)' }}>
            <Lock size={32} color="var(--text-disabled)" style={{ marginBottom: '8px' }} />
            <div style={{ fontSize: '12px', fontWeight: 700, color: 'var(--text-primary)', marginBottom: '4px' }}>
              NO PERSISTED EVIDENCE RECORDS
            </div>
            <div style={{ fontSize: '10px', color: 'var(--text-secondary)', maxWidth: '320px', lineHeight: 1.5 }}>
              {isReal
                ? 'Forensic evidence records are generated when YOLO26n verifies a fire or smoke event. Analyze an image in Live Monitor to create a verified incident and forensic record.'
                : 'No demo evidence records available.'}
            </div>
          </div>
        )}
        {allEvidence.map((ev) => {
          const isExpanded = expandedId === ev.id;
          const isFire = ev.type === 'fire';
          const sevColor = ev.severity === 'HIGH' ? 'var(--color-fire)' : ev.severity === 'MODERATE' ? 'var(--color-smoke)' : 'var(--color-info)';

          // Determine fallback image
          const imgSrc = ev.imageRef || '/sample_images/AoF01030.jpg';

          // For BB overlay: if real, compute from actual coordinates as % of image dims
          const primaryBB = ev.bounding_boxes?.[0];
          const bbLeft   = primaryBB ? ((primaryBB.x1 || 0) / ev.image_width) * 100 : null;
          const bbTop    = primaryBB ? ((primaryBB.y1 || 0) / ev.image_height) * 100 : null;
          const bbWidth  = primaryBB ? (((primaryBB.x2 || 0) - (primaryBB.x1 || 0)) / ev.image_width) * 100 : null;
          const bbHeight = primaryBB ? (((primaryBB.y2 || 0) - (primaryBB.y1 || 0)) / ev.image_height) * 100 : null;
          const showRealBB = primaryBB && bbWidth > 0 && bbHeight > 0;

          // For demo incidents with fixed hardcoded bbox, use percentage approach
          const showDemoBB = !showRealBB && ev.demoIncident?.boundingBox && ev.demoIncident.boundingBox.x2 > 0;

          return (
            <div key={ev.id} style={{ backgroundColor: 'var(--bg-card)', border: '1px solid var(--border-subtle)', borderRadius: 'var(--radius-panel)', overflow: 'hidden' }}>

              {/* Card Header */}
              <div style={{ padding: '10px 14px', backgroundColor: 'var(--bg-panel-header)', display: 'flex', alignItems: 'center', justifyContent: 'space-between', borderBottom: '1px solid var(--border-subtle)' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                  <FileText size={14} color="var(--color-info)" />
                  <span className="font-mono" style={{ fontSize: '12px', fontWeight: 600, color: 'var(--text-primary)' }}>
                    {ev.incidentId}
                  </span>
                  {ev.isReal ? (
                    <span style={{ fontSize: '8px', fontWeight: 700, padding: '1px 5px', borderRadius: '2px', backgroundColor: 'rgba(229,57,53,0.12)', color: 'var(--color-fire)', fontFamily: 'var(--font-mono)' }}>REAL EVIDENCE</span>
                  ) : (
                    <span className="demo-tag-subtle" style={{ fontSize: '8px' }}>DEMO EVIDENCE</span>
                  )}
                  <span style={{ fontSize: '11px', color: isFire ? 'var(--color-fire)' : 'var(--color-smoke)', fontWeight: 600 }}>
                    {ev.type.toUpperCase()} DETECTED · {ev.severity}
                  </span>
                </div>

                <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                  <span className="font-mono" style={{ fontSize: '10px', color: 'var(--text-secondary)' }}>
                    Captured: {ev.timestamp}
                  </span>
                  <button
                    onClick={() => setExpandedId(isExpanded ? null : ev.id)}
                    style={{ backgroundColor: 'transparent', border: 'none', color: 'var(--text-secondary)', cursor: 'pointer', fontSize: '11px', fontFamily: 'var(--font-mono)' }}
                  >
                    {isExpanded ? 'Hide Details ▲' : 'View Details ▼'}
                  </button>
                </div>
              </div>

              {/* Card Body */}
              <div style={{ padding: '12px', display: 'grid', gridTemplateColumns: '240px 1fr', gap: '14px' }}>

                {/* Evidence Image with BB overlay */}
                <div style={{ position: 'relative', width: '100%', height: '150px', backgroundColor: '#000', borderRadius: '2px', overflow: 'hidden', border: '1px solid var(--border-main)' }}>
                  <img src={imgSrc} alt="Evidence Frame" style={{ width: '100%', height: '100%', objectFit: 'cover' }} />

                  {/* Real bounding box — computed from actual pixel coords */}
                  {showRealBB && (
                    <div
                      style={{
                        position: 'absolute',
                        left: `${bbLeft}%`, top: `${bbTop}%`,
                        width: `${bbWidth}%`, height: `${bbHeight}%`,
                        border: `2px solid ${isFire ? 'var(--color-fire)' : 'var(--color-smoke)'}`,
                        backgroundColor: isFire ? 'rgba(229,57,53,0.15)' : 'rgba(245,124,0,0.15)',
                        borderRadius: '2px',
                      }}
                    >
                      <span style={{ position: 'absolute', top: '-16px', left: '-2px', backgroundColor: isFire ? 'var(--color-fire)' : 'var(--color-smoke)', color: '#fff', fontSize: '8px', fontFamily: 'var(--font-mono)', fontWeight: 700, padding: '1px 4px', borderRadius: '2px 2px 0 0' }}>
                        {(primaryBB.class_name || ev.type).toUpperCase()} {((primaryBB.confidence || ev.confidence) * 100).toFixed(1)}%
                      </span>
                    </div>
                  )}

                  {/* Demo bounding box placeholder (16-75% / 10-80% range) */}
                  {showDemoBB && !showRealBB && (
                    <div style={{ position: 'absolute', top: '15%', left: '20%', width: '45%', height: '55%', border: `2px solid ${isFire ? 'var(--color-fire)' : 'var(--color-smoke)'}`, backgroundColor: isFire ? 'rgba(229,57,53,0.15)' : 'rgba(245,124,0,0.15)', borderRadius: '2px' }}>
                      <span style={{ position: 'absolute', top: '-16px', left: '-2px', backgroundColor: isFire ? 'var(--color-fire)' : 'var(--color-smoke)', color: '#fff', fontSize: '8px', fontFamily: 'var(--font-mono)', fontWeight: 700, padding: '1px 4px', borderRadius: '2px 2px 0 0' }}>
                        {ev.type.toUpperCase()} {(ev.confidence * 100).toFixed(1)}%
                      </span>
                    </div>
                  )}
                </div>

                {/* Evidence Metrics */}
                <div style={{ display: 'flex', flexDirection: 'column', justifyContent: 'space-between' }}>
                  <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '8px' }}>
                    {[
                      ['LOCATION', ev.locationName],
                      ['FIRE CONF', (ev.confidence * 100).toFixed(1) + '%'],
                      ['SMOKE CONF', (ev.smokeConfidence * 100).toFixed(1) + '%'],
                      ['RISK SCORE', ev.riskScore + ' / 100'],
                    ].map(([label, val]) => (
                      <div key={label}>
                        <span style={{ fontSize: '9px', color: 'var(--text-disabled)', display: 'block' }}>{label}</span>
                        <span className={label.includes('CONF') || label.includes('RISK') ? 'font-mono' : ''} style={{ fontSize: '11px', fontWeight: 600, color: label.includes('FIRE') ? 'var(--color-fire)' : label.includes('SMOKE') ? 'var(--color-smoke)' : label.includes('RISK') ? sevColor : 'var(--text-primary)' }}>
                          {val}
                        </span>
                      </div>
                    ))}
                  </div>

                  <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', borderTop: '1px solid var(--border-subtle)', paddingTop: '8px' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '10px', color: 'var(--color-safe)' }}>
                      <Lock size={12} />
                      <span>IMMUTABLE EVIDENCE RECORD</span>
                    </div>

                    {ev.demoIncident && (
                      <button
                        onClick={() => onSelectIncident && onSelectIncident(ev.demoIncident)}
                        style={{ padding: '4px 10px', backgroundColor: 'var(--bg-hover)', border: '1px solid var(--border-main)', borderRadius: '2px', color: 'var(--text-primary)', fontSize: '10px', fontFamily: 'var(--font-mono)', cursor: 'pointer' }}
                      >
                        OPEN INCIDENT DETAIL →
                      </button>
                    )}
                  </div>
                </div>
              </div>

              {/* Expanded Technical Details */}
              {isExpanded && (
                <div style={{ padding: '10px 14px', borderTop: '1px dashed var(--border-subtle)', backgroundColor: 'var(--bg-app)', display: 'flex', flexDirection: 'column', gap: '6px' }}>
                  <div style={{ fontSize: '9px', color: 'var(--text-disabled)', fontWeight: 600, letterSpacing: '0.04em' }}>
                    BOUNDING BOX TELEMETRY & RAW METADATA
                  </div>
                  {ev.bounding_boxes && ev.bounding_boxes.length > 0 ? (
                    ev.bounding_boxes.map((bb, i) => (
                      <div key={i} className="font-mono" style={{ fontSize: '10px', color: 'var(--text-secondary)' }}>
                        [{bb.class_name || ev.type}] x1: {(bb.x1 || 0).toFixed(1)} | y1: {(bb.y1 || 0).toFixed(1)} | x2: {(bb.x2 || 0).toFixed(1)} | y2: {(bb.y2 || 0).toFixed(1)} | conf: {((bb.confidence || ev.confidence) * 100).toFixed(1)}%
                      </div>
                    ))
                  ) : (
                    <div className="font-mono" style={{ fontSize: '10px', color: 'var(--text-secondary)' }}>No bounding box data</div>
                  )}
                  <div className="font-mono" style={{ fontSize: '10px', color: 'var(--text-disabled)' }}>
                    Model: YOLO26n | Checkpoint: ml/models/yolo26n_dfire_best.pt | Input: 640 × 640 | EvidenceID: {ev.id}
                  </div>
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
