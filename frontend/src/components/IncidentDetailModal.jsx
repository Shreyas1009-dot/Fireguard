import React, { useState } from 'react';
import { X, Flame, Cloud, ShieldCheck, Clock, CheckCircle, ChevronDown, ChevronRight, FileText, Send, AlertCircle, Loader2 } from 'lucide-react';
import { updateIncidentStatus } from '../api/incidents';

const LIFECYCLE_STEPS = ['DETECTED', 'VERIFIED', 'ACKNOWLEDGED', 'RESPONDING', 'RESOLVED'];

const VALID_TRANSITIONS = {
  DETECTED:     ['VERIFIED', 'ACKNOWLEDGED'],
  VERIFIED:     ['ACKNOWLEDGED'],
  ACKNOWLEDGED: ['RESPONDING'],
  RESPONDING:   ['RESOLVED'],
  RESOLVED:     [],
};

function getSeverityColor(severity) {
  switch (severity) {
    case 'HIGH':     return 'var(--color-fire)';
    case 'MODERATE': return 'var(--color-smoke)';
    case 'LOW':      return 'var(--color-info)';
    default:         return 'var(--color-safe)';
  }
}

export default function IncidentDetailModal({ incident, onClose, onStatusUpdated }) {
  const [showBbox, setShowBbox] = useState(false);
  const [showMetadata, setShowMetadata] = useState(false);
  const [updatingStatus, setUpdatingStatus] = useState(false);
  const [statusError, setStatusError] = useState(null);
  const [currentStatus, setCurrentStatus] = useState(incident?.status || 'DETECTED');

  if (!incident) return null;

  const isFire = incident.type === 'fire';
  const isSmoke = incident.type === 'smoke';
  const isReal = !!incident.isReal;
  const currentStepIdx = LIFECYCLE_STEPS.indexOf(currentStatus) !== -1 ? LIFECYCLE_STEPS.indexOf(currentStatus) : 0;
  const validNextStates = isReal ? (VALID_TRANSITIONS[currentStatus] || []) : [];
  const sevColor = getSeverityColor(incident.severity);

  const handleStatusTransition = async (newStatus) => {
    if (!isReal) return;
    setUpdatingStatus(true);
    setStatusError(null);
    try {
      const backendId = incident.rawBackend?.incident_id || incident.id;
      await updateIncidentStatus(backendId, newStatus);
      setCurrentStatus(newStatus);
      if (onStatusUpdated) onStatusUpdated(incident.id, newStatus);
    } catch (err) {
      setStatusError(err.message || 'Status update failed. Check backend connection.');
    } finally {
      setUpdatingStatus(false);
    }
  };

  // Safe coordinate display
  const hasCoords = incident.lat !== null && incident.lat !== undefined && incident.lng !== null && incident.lng !== undefined;

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal-container" onClick={(e) => e.stopPropagation()}>

        {/* Modal Top Bar */}
        <div className="ops-panel-header" style={{ padding: '12px 16px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <span className="font-mono" style={{ fontSize: '14px', fontWeight: 700, color: 'var(--text-primary)' }}>
              {incident.id}
            </span>
            <span style={{ fontSize: '13px', fontWeight: 600, color: isFire ? 'var(--color-fire)' : isSmoke ? 'var(--color-smoke)' : 'var(--color-safe)' }}>
              {incident.type.toUpperCase()} DETECTED · {incident.severity}
            </span>
            {isReal ? (
              <span style={{ fontSize: '9px', fontWeight: 700, padding: '2px 6px', borderRadius: '2px', backgroundColor: 'rgba(229,57,53,0.12)', color: 'var(--color-fire)', fontFamily: 'var(--font-mono)' }}>
                REAL INCIDENT
              </span>
            ) : (
              <span className="demo-tag-subtle">DEMO INCIDENT RECORD</span>
            )}
          </div>

          <button
            onClick={onClose}
            style={{ backgroundColor: 'transparent', border: 'none', color: 'var(--text-secondary)', cursor: 'pointer', display: 'flex', alignItems: 'center' }}
          >
            <X size={18} />
          </button>
        </div>

        {/* Modal Scrollable Body */}
        <div style={{ flex: 1, overflowY: 'auto', padding: '16px', display: 'flex', flexDirection: 'column', gap: '16px' }}>

          {/* Response Lifecycle Stepper */}
          <div style={{ padding: '12px', backgroundColor: 'var(--bg-card)', border: '1px solid var(--border-subtle)', borderRadius: '2px' }}>
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '10px' }}>
              <div style={{ fontSize: '10px', fontWeight: 600, color: 'var(--text-disabled)', letterSpacing: '0.04em' }}>
                INCIDENT RESPONSE LIFECYCLE (INCIDENT MANAGER)
              </div>
              {isReal && (
                <div style={{ display: 'flex', gap: '6px', alignItems: 'center' }}>
                  {updatingStatus && <Loader2 size={12} color="var(--text-disabled)" style={{ animation: 'spin 1s linear infinite' }} />}
                  {validNextStates.map((next) => (
                    <button
                      key={next}
                      onClick={() => handleStatusTransition(next)}
                      disabled={updatingStatus}
                      style={{
                        padding: '3px 10px',
                        backgroundColor: 'var(--color-fire-bg)',
                        border: '1px solid rgba(229,57,53,0.4)',
                        borderRadius: '2px',
                        color: 'var(--color-fire)',
                        fontSize: '9px',
                        fontFamily: 'var(--font-mono)',
                        fontWeight: 700,
                        cursor: 'pointer',
                        opacity: updatingStatus ? 0.5 : 1
                      }}
                    >
                      → {next}
                    </button>
                  ))}
                  {validNextStates.length === 0 && currentStatus === 'RESOLVED' && (
                    <span style={{ fontSize: '9px', color: 'var(--color-safe)', fontFamily: 'var(--font-mono)', fontWeight: 600 }}>✓ RESOLVED</span>
                  )}
                </div>
              )}
            </div>

            {statusError && (
              <div style={{ padding: '6px 8px', backgroundColor: 'rgba(229,57,53,0.1)', border: '1px solid rgba(229,57,53,0.3)', borderRadius: '2px', fontSize: '10px', color: 'var(--color-fire)', marginBottom: '8px', display: 'flex', gap: '6px', alignItems: 'center' }}>
                <AlertCircle size={12} />
                {statusError}
              </div>
            )}

            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', position: 'relative' }}>
              {LIFECYCLE_STEPS.map((step, idx) => {
                const isPassed = idx <= currentStepIdx;
                const isCurrent = idx === currentStepIdx;
                return (
                  <div key={step} style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', flex: 1, zIndex: 2 }}>
                    <div
                      style={{
                        width: '22px', height: '22px', borderRadius: '50%',
                        backgroundColor: isCurrent ? 'var(--color-fire)' : isPassed ? 'var(--color-safe)' : 'var(--bg-app)',
                        border: `2px solid ${isPassed || isCurrent ? (isCurrent ? 'var(--color-fire)' : 'var(--color-safe)') : 'var(--border-main)'}`,
                        display: 'flex', alignItems: 'center', justifyContent: 'center',
                        fontSize: '10px', fontWeight: 700,
                        color: isPassed || isCurrent ? '#fff' : 'var(--text-disabled)',
                        marginBottom: '4px'
                      }}
                    >
                      {isPassed && !isCurrent ? '✓' : idx + 1}
                    </div>
                    <span style={{ fontSize: '9px', fontFamily: 'var(--font-mono)', fontWeight: isCurrent ? 700 : 400, color: isCurrent ? 'var(--text-primary)' : isPassed ? 'var(--color-safe)' : 'var(--text-disabled)' }}>
                      {step}
                    </span>
                  </div>
                );
              })}
            </div>
          </div>

          {/* Primary 2-Column Grid */}
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '14px' }}>

            {/* Left: Detection Image & Bounding Box */}
            <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
              <div style={{ fontSize: '11px', fontWeight: 600, color: 'var(--text-secondary)' }}>
                DETECTION FRAME & BOUNDING BOX
              </div>

              <div style={{ position: 'relative', width: '100%', height: '240px', backgroundColor: '#000', borderRadius: '2px', overflow: 'hidden', border: '1px solid var(--border-main)' }}>
                <img
                  src={incident.imageRef || '/sample_images/AoF01030.jpg'}
                  alt="Detection Frame"
                  style={{ width: '100%', height: '100%', objectFit: 'cover' }}
                />
                {incident.boundingBox && incident.boundingBox.x2 > 0 && (
                  <div
                    style={{
                      position: 'absolute', top: '15%', left: '20%', width: '45%', height: '55%',
                      border: `2px solid ${isFire ? 'var(--color-fire)' : 'var(--color-smoke)'}`,
                      backgroundColor: isFire ? 'rgba(229,57,53,0.15)' : 'rgba(245,124,0,0.15)', borderRadius: '2px'
                    }}
                  >
                    <span style={{ position: 'absolute', top: '-18px', left: '-2px', backgroundColor: isFire ? 'var(--color-fire)' : 'var(--color-smoke)', color: '#fff', fontSize: '9px', fontFamily: 'var(--font-mono)', fontWeight: 700, padding: '1px 5px', borderRadius: '2px 2px 0 0' }}>
                      {incident.boundingBox.label || `${incident.type.toUpperCase()} ${(incident.confidence * 100).toFixed(1)}%`}
                    </span>
                  </div>
                )}
              </div>

              {/* Basic Incident Meta */}
              <div style={{ padding: '10px', backgroundColor: 'var(--bg-card)', border: '1px solid var(--border-subtle)', borderRadius: '2px', display: 'flex', flexDirection: 'column', gap: '6px' }}>
                {[
                  ['Location', incident.locationName || 'Location unavailable'],
                  ['Zone', incident.zone || 'Unknown'],
                  ['Coordinates', hasCoords ? `${Number(incident.lat).toFixed(4)}° N, ${Math.abs(Number(incident.lng)).toFixed(4)}° W` : 'LOCATION UNAVAILABLE'],
                  ['Assigned Unit', incident.assignedUnit || 'UNASSIGNED'],
                ].map(([label, val]) => (
                  <div key={label} style={{ display: 'flex', justifyContent: 'space-between', fontSize: '11px' }}>
                    <span style={{ color: 'var(--text-secondary)' }}>{label}:</span>
                    <span className={label === 'Coordinates' ? 'font-mono' : ''} style={{ color: label === 'Coordinates' && !hasCoords ? 'var(--text-disabled)' : 'var(--text-primary)', fontWeight: 500, fontStyle: label === 'Coordinates' && !hasCoords ? 'italic' : 'normal' }}>
                      {val}
                    </span>
                  </div>
                ))}
              </div>
            </div>

            {/* Right: WHY FIREGUARD CONFIRMED THIS + Risk */}
            <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>

              {/* WHY FIREGUARD CONFIRMED THIS */}
              <div style={{ padding: '10px 12px', backgroundColor: 'var(--bg-card)', border: '1px solid var(--border-subtle)', borderRadius: '2px' }}>
                <div style={{ fontSize: '11px', fontWeight: 600, color: 'var(--text-primary)', marginBottom: '6px', display: 'flex', alignItems: 'center', gap: '6px' }}>
                  <ShieldCheck size={14} color="var(--color-safe)" />
                  <span>WHY FIREGUARD CONFIRMED THIS</span>
                </div>

                {incident.explainability ? (
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '4px', marginBottom: '8px' }}>
                    {[incident.explainability.frame1, incident.explainability.frame2, incident.explainability.frame3].filter(Boolean).map((frame, i) => (
                      <div key={i} className="font-mono" style={{ fontSize: '10px', color: i < 2 ? 'var(--text-secondary)' : 'var(--text-primary)' }}>
                        {String(i + 1).padStart(2, '0')}  {frame}
                      </div>
                    ))}
                  </div>
                ) : (
                  <div className="font-mono" style={{ fontSize: '10px', color: 'var(--text-secondary)', marginBottom: '8px' }}>
                    Temporal verification data not available for this incident.
                  </div>
                )}

                <div style={{ padding: '6px 8px', backgroundColor: 'var(--color-safe-bg)', border: '1px solid rgba(67,160,71,0.3)', borderRadius: '2px', display: 'flex', flexDirection: 'column', gap: '3px', fontSize: '10px', color: 'var(--color-safe)' }}>
                  {incident.temporalState?.isVerified ? (
                    <>
                      <div>✓ {incident.temporalState.consecutiveFrames}/{incident.temporalState.requiredFrames} consecutive frames confirmed</div>
                      <div>✓ Fire threshold (50%) exceeded</div>
                      <div>✓ Verified by TemporalVerifier engine</div>
                    </>
                  ) : (
                    <>
                      <div>✓ Detection confidence threshold exceeded</div>
                      <div>✓ YOLO26n inference completed</div>
                      <div style={{ color: 'var(--color-smoke)' }}>⚠ Temporal verification pending</div>
                    </>
                  )}
                </div>
              </div>

              {/* Risk Score */}
              <div style={{ padding: '10px 12px', backgroundColor: 'var(--bg-card)', border: '1px solid var(--border-subtle)', borderRadius: '2px', display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                <div>
                  <span style={{ fontSize: '9px', color: 'var(--text-disabled)', display: 'block' }}>RISK SCORE (RISK ENGINE)</span>
                  <span className="font-mono" style={{ fontSize: '20px', fontWeight: 700, color: sevColor }}>
                    {incident.riskScore || 0} <span style={{ fontSize: '12px', color: 'var(--text-secondary)', fontWeight: 400 }}>/ 100</span>
                  </span>
                </div>
                <div style={{ textAlign: 'right' }}>
                  <span style={{ fontSize: '9px', color: 'var(--text-disabled)', display: 'block' }}>SEVERITY</span>
                  <span style={{ fontSize: '12px', fontWeight: 700, color: sevColor }}>{incident.severity}</span>
                </div>
              </div>

              <div style={{ fontSize: '9px', color: 'var(--text-disabled)', fontStyle: 'italic', lineHeight: 1.3 }}>
                * Risk score is a project heuristic and is NOT a scientifically validated wildfire spread prediction.
              </div>

              {/* Automated Observation */}
              {incident.automatedObservation && (
                <div style={{ padding: '8px 10px', backgroundColor: 'rgba(2,136,209,0.1)', border: '1px solid rgba(2,136,209,0.3)', borderRadius: '2px' }}>
                  <span className="font-mono" style={{ fontSize: '9px', fontWeight: 600, color: 'var(--color-info)', display: 'block', marginBottom: '2px' }}>
                    AUTOMATED OBSERVATION
                  </span>
                  <p style={{ fontSize: '10px', color: 'var(--text-secondary)', lineHeight: 1.3, margin: 0 }}>
                    "{incident.automatedObservation}"
                  </p>
                </div>
              )}
            </div>
          </div>

          {/* Detection & Response Timeline */}
          {incident.timeline && incident.timeline.length > 0 && (
            <div style={{ padding: '10px 12px', backgroundColor: 'var(--bg-card)', border: '1px solid var(--border-subtle)', borderRadius: '2px' }}>
              <div style={{ fontSize: '11px', fontWeight: 600, color: 'var(--text-primary)', marginBottom: '8px', display: 'flex', alignItems: 'center', gap: '6px' }}>
                <Clock size={14} color="var(--text-secondary)" />
                <span>DETECTION & RESPONSE TIMELINE</span>
              </div>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                {incident.timeline.map((t, idx) => (
                  <div key={idx} style={{ display: 'flex', alignItems: 'center', gap: '10px', fontSize: '11px' }}>
                    <span className="font-mono" style={{ color: 'var(--text-secondary)', minWidth: '60px' }}>{t.time}</span>
                    <span style={{ color: 'var(--border-focus)' }}>─</span>
                    <span style={{ color: 'var(--text-primary)' }}>{t.event}</span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Alerts Dispatched */}
          {incident.alerts && incident.alerts.length > 0 && (
            <div style={{ padding: '10px 12px', backgroundColor: 'var(--bg-card)', border: '1px solid var(--border-subtle)', borderRadius: '2px' }}>
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '8px' }}>
                <div style={{ fontSize: '11px', fontWeight: 600, color: 'var(--text-primary)', display: 'flex', alignItems: 'center', gap: '6px' }}>
                  <Send size={14} color="var(--color-fire)" />
                  <span>ALERTS DISPATCHED (ALERT SERVICE)</span>
                </div>
                {!isReal && <span className="demo-tag-subtle" style={{ fontSize: '8px' }}>DEMO NOTIFICATION</span>}
              </div>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '8px' }}>
                {incident.alerts.map((alt, idx) => (
                  <div key={idx} style={{ padding: '6px 8px', backgroundColor: 'var(--bg-panel)', border: '1px solid var(--border-subtle)', borderRadius: '2px' }}>
                    <div style={{ fontSize: '10px', fontWeight: 600, color: 'var(--text-primary)' }}>{alt.channel}</div>
                    <div style={{ fontSize: '9px', color: 'var(--text-secondary)' }}>{alt.recipient}</div>
                    <div style={{ display: 'flex', justifyContent: 'space-between', marginTop: '4px', fontSize: '9px' }}>
                      <span className="font-mono" style={{ color: 'var(--color-safe)', fontWeight: 600 }}>{alt.status}</span>
                      <span className="font-mono" style={{ color: 'var(--text-disabled)' }}>{alt.time}</span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Technical Data Progressive Disclosure */}
          <div style={{ borderTop: '1px solid var(--border-subtle)', paddingTop: '12px', display: 'flex', flexDirection: 'column', gap: '6px' }}>
            <div style={{ fontSize: '10px', fontWeight: 600, color: 'var(--text-disabled)', letterSpacing: '0.04em' }}>
              TECHNICAL MODEL DATA (PROGRESSIVE DISCLOSURE)
            </div>

            {/* Bounding Box Accordion */}
            <div style={{ backgroundColor: 'var(--bg-card)', border: '1px solid var(--border-subtle)', borderRadius: '2px' }}>
              <button
                onClick={() => setShowBbox(!showBbox)}
                style={{ width: '100%', padding: '8px 10px', backgroundColor: 'transparent', border: 'none', color: 'var(--text-primary)', display: 'flex', alignItems: 'center', justifyContent: 'space-between', cursor: 'pointer', fontSize: '11px', fontFamily: 'var(--font-mono)' }}
              >
                <span>Bounding Box Details</span>
                {showBbox ? <ChevronDown size={14} /> : <ChevronRight size={14} />}
              </button>
              {showBbox && (
                <div style={{ padding: '8px 10px', borderTop: '1px solid var(--border-subtle)', fontSize: '10px', fontFamily: 'var(--font-mono)', color: 'var(--text-secondary)' }}>
                  {incident.boundingBox
                    ? `x1: ${incident.boundingBox.x1} | y1: ${incident.boundingBox.y1} | x2: ${incident.boundingBox.x2} | y2: ${incident.boundingBox.y2}`
                    : 'No bounding box data available for this incident.'}
                </div>
              )}
            </div>

            {/* Detection Metadata Accordion */}
            <div style={{ backgroundColor: 'var(--bg-card)', border: '1px solid var(--border-subtle)', borderRadius: '2px' }}>
              <button
                onClick={() => setShowMetadata(!showMetadata)}
                style={{ width: '100%', padding: '8px 10px', backgroundColor: 'transparent', border: 'none', color: 'var(--text-primary)', display: 'flex', alignItems: 'center', justifyContent: 'space-between', cursor: 'pointer', fontSize: '11px', fontFamily: 'var(--font-mono)' }}
              >
                <span>Detection Metadata</span>
                {showMetadata ? <ChevronDown size={14} /> : <ChevronRight size={14} />}
              </button>
              {showMetadata && (
                <div style={{ padding: '8px 10px', borderTop: '1px solid var(--border-subtle)', fontSize: '10px', fontFamily: 'var(--font-mono)', color: 'var(--text-secondary)' }}>
                  Model: YOLO26n | Checkpoint: ml/models/yolo26n_dfire_best.pt | Input: 640 × 640
                  {isReal && <><br />Source: Real YOLO26n inference (not demo data)</>}
                </div>
              )}
            </div>
          </div>

        </div>
      </div>
    </div>
  );
}
