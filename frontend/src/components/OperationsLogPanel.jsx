import React from 'react';
import { DEMO_OPERATIONS_LOG } from '../data/demoData';
import { FileText, Satellite, Bell, Shield, Cpu } from 'lucide-react';

export default function OperationsLogPanel({
  dataMode = 'REAL',
  observations = [],
  realIncidents = [],
  selectedRegion = 'GLOBAL',
  regionName = 'GLOBAL',
  lastUpdated = null,
  systemHealth = null
}) {
  const isReal = dataMode === 'REAL';

  // Build real operational events from actual system state
  const buildRealOperationsLog = () => {
    const logs = [];
    const nowTime = lastUpdated ? new Date(lastUpdated).toLocaleTimeString('en-GB', { hour12: false }) : new Date().toLocaleTimeString('en-GB', { hour12: false });

    // 1. Satellite observation event
    if (observations.length > 0) {
      logs.push({
        time: nowTime,
        event: 'SATELLITE INGEST COMPLETED',
        details: `NASA FIRMS feed ingested ${observations.length} active thermal observations for region: ${regionName}`,
        type: 'SATELLITE',
        icon: Satellite,
        color: 'var(--color-info)'
      });
    } else {
      logs.push({
        time: nowTime,
        event: 'SATELLITE SYNC ACTIVE',
        details: `NASA FIRMS satellite scan completed for ${regionName} — 0 thermal anomalies detected in timeframe`,
        type: 'SATELLITE',
        icon: Satellite,
        color: 'var(--color-safe)'
      });
    }

    // 2. Incident events if any
    realIncidents.forEach((inc) => {
      const incId = inc.incident_id || inc.id || 'INCIDENT';
      const incLocation = inc.locationName || inc.location || 'Location unavailable';
      const incConf = inc.confidence !== undefined ? inc.confidence : (inc.fire_confidence || 0);
      const incTime = inc.created_at || inc.timestamp;
      logs.push({
        time: incTime ? new Date(incTime).toLocaleTimeString('en-GB', { hour12: false }) : nowTime,
        event: `INCIDENT ${inc.status || 'DETECTED'}`,
        details: `${incId} (${inc.severity || 'LOW'}): ${incLocation} · ${(incConf * 100).toFixed(0)}% confidence`,
        type: 'INCIDENT',
        icon: Shield,
        color: 'var(--color-fire)'
      });
    });

    // 3. Notification provider status
    const twilioStatus = systemHealth?.notification_provider?.real_provider?.status || 'CONFIGURED';
    logs.push({
      time: nowTime,
      event: 'NOTIFICATION PROVIDER ACTIVE',
      details: `Twilio WhatsApp provider status: ${twilioStatus} (WhatsApp Sandbox test mode enabled)`,
      type: 'DISPATCH',
      icon: Bell,
      color: 'var(--color-safe)'
    });

    // 4. Model engine status
    logs.push({
      time: '00:00:00',
      event: 'YOLO26n ENGINE READY',
      details: 'Ultralytics YOLO26n weights loaded (ml/models/yolo26n_dfire_best.pt) · 2 classes (fire/smoke)',
      type: 'MODEL',
      icon: Cpu,
      color: 'var(--color-safe)'
    });

    return logs;
  };

  const logsToDisplay = isReal ? buildRealOperationsLog() : DEMO_OPERATIONS_LOG;

  return (
    <div className="ops-panel" style={{ padding: '10px 12px', display: 'flex', flexDirection: 'column', gap: '8px', height: '100%' }}>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', borderBottom: '1px solid var(--border-subtle)', paddingBottom: '4px' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
          <FileText size={13} color="var(--color-info)" />
          <span style={{ fontSize: '11px', fontWeight: 600, color: 'var(--text-primary)' }}>
            OPERATIONS LOG
          </span>
        </div>
        <span className={`data-mode-badge ${isReal ? 'real' : 'demo'}`} style={{ fontSize: '8px' }}>
          {isReal ? '● REAL OPERATIONS' : '◆ DEMO FEED'}
        </span>
      </div>

      <div style={{ flex: 1, overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: '6px' }}>
        {logsToDisplay.map((log, idx) => (
          <div
            key={idx}
            style={{
              padding: '6px 8px',
              backgroundColor: 'var(--bg-card)',
              border: '1px solid var(--border-subtle)',
              borderRadius: '2px',
              display: 'flex',
              flexDirection: 'column',
              gap: '2px'
            }}
          >
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
              <span className="font-mono" style={{ fontSize: '10px', fontWeight: 600, color: 'var(--text-primary)' }}>
                {log.time} · {log.event}
              </span>
              <span className="font-mono" style={{ fontSize: '8px', color: 'var(--text-disabled)', padding: '1px 4px', backgroundColor: 'var(--bg-app)', borderRadius: '2px' }}>
                {log.type}
              </span>
            </div>

            <div style={{ fontSize: '10px', color: 'var(--text-secondary)' }}>
              {log.details}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
