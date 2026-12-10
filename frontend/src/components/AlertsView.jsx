import React, { useState, useEffect, useCallback } from 'react';
import { DEMO_ALERTS_LIST } from '../data/demoData';
import { getAlerts, getAlertProviderStatus, sendWhatsAppTestMessage, sendWhatsAppIncidentAlert } from '../api/alerts';
import { Bell, Send, RefreshCw, Loader2, AlertCircle, MessageSquare, CheckCircle, XCircle } from 'lucide-react';

function getSeverityColor(severity) {
  switch (severity) {
    case 'HIGH':     return 'var(--color-fire)';
    case 'MODERATE': return 'var(--color-smoke)';
    default:         return 'var(--color-info)';
  }
}

function normalizeBackendAlert(a) {
  const isWhatsApp = (a.channel || '').toLowerCase().includes('whatsapp') || a.recipient_type === 'TEST CONTACT';
  return {
    id: a.alert_id,
    incidentId: a.incident_id,
    severity: a.severity || 'LOW',
    title: a.title || 'Notification Alert',
    message: a.message || '',
    channel: isWhatsApp ? 'WhatsApp' : (a.channel || 'DEMO_LOG'),
    recipient: a.recipient_type || 'TEST CONTACT',
    status: a.status || 'SENT',
    deliveryStatus: a.delivery_status || a.status || 'SENT',
    providerResponse: a.provider_response || '',
    time: a.timestamp ? new Date(a.timestamp).toLocaleTimeString('en-GB', { hour12: false }) + ' UTC' : '—',
    isReal: !a.is_demo,
    isWhatsApp,
  };
}

export default function AlertsView({ dataMode = 'REAL' }) {
  const isReal = dataMode === 'REAL';
  const [realAlerts, setRealAlerts] = useState([]);
  const [providerStatus, setProviderStatus] = useState(null);
  const [isLoading, setIsLoading] = useState(false);
  const [isSending, setIsSending] = useState(false);
  const [actionFeedback, setActionFeedback] = useState(null);
  const [backendError, setBackendError] = useState(null);
  const [lastRefresh, setLastRefresh] = useState(null);

  const fetchAlerts = useCallback(async () => {
    try {
      setIsLoading(true);
      setBackendError(null);
      const [alertsData, statusData] = await Promise.all([
        getAlerts().catch(() => []),
        getAlertProviderStatus().catch(() => null),
      ]);
      setRealAlerts((alertsData || []).map(normalizeBackendAlert));
      if (statusData) setProviderStatus(statusData);
      setLastRefresh(new Date());
    } catch {
      setBackendError('Backend unavailable — showing demo records only.');
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchAlerts();
    const interval = setInterval(fetchAlerts, 10000);
    return () => clearInterval(interval);
  }, [fetchAlerts]);

  const handleSendTestMessage = async () => {
    setIsSending(true);
    setActionFeedback(null);
    try {
      const res = await sendWhatsAppTestMessage();
      setActionFeedback({
        type: res.status === 'FAILED' ? 'error' : 'success',
        msg: `Test Message: ${res.status || 'Dispatched'} ${res.provider_response ? `(${res.provider_response})` : ''}`,
      });
      await fetchAlerts();
    } catch (err) {
      setActionFeedback({ type: 'error', msg: `Failed to send WhatsApp test message: ${err.message}` });
    } finally {
      setIsSending(false);
    }
  };

  const handleSendIncidentMessage = async () => {
    setIsSending(true);
    setActionFeedback(null);
    try {
      const res = await sendWhatsAppIncidentAlert();
      setActionFeedback({
        type: res.status === 'FAILED' ? 'error' : 'success',
        msg: `Incident Alert: ${res.status || 'Dispatched'} ${res.provider_response ? `(${res.provider_response})` : ''}`,
      });
      await fetchAlerts();
    } catch (err) {
      setActionFeedback({ type: 'error', msg: `Failed to send incident alert: ${err.message}` });
    } finally {
      setIsSending(false);
    }
  };

  // Build display list: Only real alerts in REAL mode, or synthetic notifications in DEMO mode
  const demoAlerts = DEMO_ALERTS_LIST.map(d => ({
    id: d.id,
    incidentId: d.incidentId,
    severity: d.severity || 'LOW',
    title: '[DEMO ALERT] Wildfire Notification',
    message: 'Demo notification log record.',
    channel: 'DEMO LOG',
    recipient: d.recipient || 'DEMO LOG',
    status: 'RECORDED',
    deliveryStatus: 'SENT',
    time: d.time || '—',
    isReal: false,
    isWhatsApp: false,
  }));

  const allAlerts = isReal ? realAlerts : demoAlerts;

  const isTwilioConfigured = providerStatus?.real_provider?.is_configured;

  return (
    <div className="ops-panel" style={{ flex: 1, display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
      
      {/* Header */}
      <div className="ops-panel-header">
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <Bell size={14} color="var(--color-fire)" />
          <span>NOTIFICATION SERVICE (TWILIO WHATSAPP ONLY)</span>
          {realAlerts.length > 0 && (
            <span style={{ fontSize: '9px', fontWeight: 700, padding: '1px 6px', borderRadius: '2px', backgroundColor: 'rgba(67,160,71,0.15)', color: 'var(--color-safe)' }}>
              {realAlerts.length} REAL WHATSAPP RECORD(S)
            </span>
          )}
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          {isLoading && <Loader2 size={12} color="var(--text-disabled)" className="spin" style={{ animation: 'spin 1s linear infinite' }} />}
          {lastRefresh && (
            <span className="font-mono" style={{ fontSize: '9px', color: 'var(--text-disabled)' }}>
              {lastRefresh.toLocaleTimeString()}
            </span>
          )}
          <button
            onClick={fetchAlerts}
            style={{ backgroundColor: 'transparent', border: 'none', color: 'var(--text-secondary)', cursor: 'pointer', display: 'flex', alignItems: 'center', gap: '4px', fontSize: '10px', fontFamily: 'var(--font-mono)' }}
          >
            <RefreshCw size={11} />
            REFRESH
          </button>
        </div>
      </div>

      {/* Provider Status & Actions Strip */}
      <div style={{ padding: '8px 12px', backgroundColor: 'var(--bg-card)', borderBottom: '1px solid var(--border-subtle)', display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
            <MessageSquare size={14} color={isTwilioConfigured ? 'var(--color-safe)' : 'var(--text-disabled)'} />
            <span style={{ fontSize: '11px', fontWeight: 700, color: 'var(--text-primary)' }}>
              TWILIO WHATSAPP:
            </span>
            <span className="font-mono" style={{ fontSize: '10px', fontWeight: 700, color: isTwilioConfigured ? 'var(--color-safe)' : 'var(--color-fire)' }}>
              {isTwilioConfigured ? '● CONFIGURED (TEST RECIPIENT ONLY)' : '○ NOT CONFIGURED'}
            </span>
          </div>
        </div>

        {/* Dispatch Action Buttons */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <button
            onClick={handleSendTestMessage}
            disabled={isSending || !isTwilioConfigured}
            style={{
              padding: '4px 10px', backgroundColor: isTwilioConfigured ? 'var(--color-safe-bg)' : 'var(--bg-hover)',
              border: `1px solid ${isTwilioConfigured ? 'rgba(67,160,71,0.4)' : 'var(--border-main)'}`,
              borderRadius: '2px', color: isTwilioConfigured ? 'var(--color-safe)' : 'var(--text-disabled)',
              fontSize: '10px', fontFamily: 'var(--font-mono)', fontWeight: 600, cursor: isTwilioConfigured ? 'pointer' : 'not-allowed',
              display: 'flex', alignItems: 'center', gap: '6px'
            }}
          >
            {isSending ? <Loader2 size={11} className="spin" /> : <Send size={11} />}
            <span>SEND WHATSAPP TEST</span>
          </button>

          <button
            onClick={handleSendIncidentMessage}
            disabled={isSending || !isTwilioConfigured}
            style={{
              padding: '4px 10px', backgroundColor: isTwilioConfigured ? 'var(--color-fire-bg)' : 'var(--bg-hover)',
              border: `1px solid ${isTwilioConfigured ? 'rgba(229,57,53,0.4)' : 'var(--border-main)'}`,
              borderRadius: '2px', color: isTwilioConfigured ? 'var(--color-fire)' : 'var(--text-disabled)',
              fontSize: '10px', fontFamily: 'var(--font-mono)', fontWeight: 600, cursor: isTwilioConfigured ? 'pointer' : 'not-allowed',
              display: 'flex', alignItems: 'center', gap: '6px'
            }}
          >
            {isSending ? <Loader2 size={11} className="spin" /> : <Bell size={11} />}
            <span>SEND TEST INCIDENT WHATSAPP</span>
          </button>
        </div>
      </div>

      {/* Feedback Banner */}
      {actionFeedback && (
        <div style={{
          padding: '6px 12px',
          backgroundColor: actionFeedback.type === 'error' ? 'rgba(229,57,53,0.12)' : 'rgba(67,160,71,0.12)',
          borderBottom: `1px solid ${actionFeedback.type === 'error' ? 'rgba(229,57,53,0.3)' : 'rgba(67,160,71,0.3)'}`,
          display: 'flex', alignItems: 'center', gap: '6px', fontSize: '10px',
          color: actionFeedback.type === 'error' ? 'var(--color-fire)' : 'var(--color-safe)',
          fontFamily: 'var(--font-mono)', fontWeight: 600
        }}>
          {actionFeedback.type === 'error' ? <XCircle size={12} /> : <CheckCircle size={12} />}
          <span>{actionFeedback.msg}</span>
        </div>
      )}

      {backendError && (
        <div style={{ padding: '6px 12px', backgroundColor: 'rgba(229,57,53,0.08)', borderBottom: '1px solid rgba(229,57,53,0.2)', display: 'flex', alignItems: 'center', gap: '6px', fontSize: '10px', color: 'var(--text-secondary)' }}>
          <AlertCircle size={12} color="var(--color-fire)" />
          {backendError}
        </div>
      )}

      {/* Alerts Feed */}
      <div style={{ flex: 1, overflowY: 'auto', padding: '14px', display: 'flex', flexDirection: 'column', gap: '10px' }}>
        {allAlerts.length === 0 && !isLoading && (
          <div style={{ textAlign: 'center', padding: '40px 20px', color: 'var(--text-disabled)', fontSize: '12px' }}>
            No WhatsApp test messages or alerts recorded yet. Click "SEND WHATSAPP TEST" to verify integration.
          </div>
        )}

        {allAlerts.map((alt) => {
          const sevColor = getSeverityColor(alt.severity);
          const isWhatsApp = alt.isWhatsApp;
          const isSuccess = alt.status === 'SENT' || alt.status === 'DELIVERED';
          const isFailed = alt.status === 'FAILED' || alt.status === 'PROVIDER_ERROR';

          return (
            <div
              key={alt.id}
              style={{
                padding: '12px 14px',
                backgroundColor: 'var(--bg-card)',
                border: '1px solid var(--border-subtle)',
                borderLeft: `4px solid ${isWhatsApp ? 'var(--color-safe)' : sevColor}`,
                borderRadius: 'var(--radius-panel)',
                display: 'flex',
                flexDirection: 'column',
                gap: '6px'
              }}
            >
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                  <MessageSquare size={15} color={isWhatsApp ? 'var(--color-safe)' : sevColor} />
                  <div>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                      <span className="font-mono" style={{ fontSize: '12px', fontWeight: 700, color: 'var(--text-primary)' }}>
                        {alt.title}
                      </span>
                      <span style={{ fontSize: '9px', padding: '1px 5px', borderRadius: '2px', backgroundColor: 'var(--bg-hover)', color: 'var(--text-secondary)', fontFamily: 'var(--font-mono)' }}>
                        {alt.channel}
                      </span>
                    </div>
                  </div>
                </div>

                <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                  {alt.isReal ? (
                    <span style={{ fontSize: '8px', fontWeight: 700, padding: '2px 6px', borderRadius: '2px', backgroundColor: 'rgba(67,160,71,0.15)', color: 'var(--color-safe)', fontFamily: 'var(--font-mono)' }}>
                      REAL TEST MESSAGE
                    </span>
                  ) : (
                    <span className="demo-tag-subtle" style={{ fontSize: '8px' }}>DEMO NOTIFICATION</span>
                  )}

                  <span
                    className="font-mono"
                    style={{
                      fontSize: '9px',
                      fontWeight: 700,
                      padding: '2px 8px',
                      borderRadius: '2px',
                      backgroundColor: isSuccess ? 'var(--color-safe-bg)' : isFailed ? 'var(--color-fire-bg)' : 'var(--bg-hover)',
                      color: isSuccess ? 'var(--color-safe)' : isFailed ? 'var(--color-fire)' : 'var(--text-secondary)'
                    }}
                  >
                    {isSuccess ? `✓ ${alt.status}` : isFailed ? `⚠ ${alt.status}` : alt.status}
                  </span>
                </div>
              </div>

              {/* Message Details */}
              <div style={{ fontSize: '11px', color: 'var(--text-secondary)', lineHeight: 1.4, whiteSpace: 'pre-wrap', backgroundColor: 'var(--bg-panel)', padding: '6px 10px', borderRadius: '2px', fontFamily: 'var(--font-mono)' }}>
                {alt.message}
              </div>

              {/* Footer Metadata */}
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', fontSize: '9px', color: 'var(--text-disabled)', fontFamily: 'var(--font-mono)' }}>
                <span>
                  Incident: {alt.incidentId} • Recipient: {alt.recipient}
                </span>
                <span>
                  Dispatched at {alt.time} {alt.providerResponse ? `• ${alt.providerResponse}` : ''}
                </span>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
