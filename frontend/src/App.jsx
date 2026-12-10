import React, { useState, useEffect, useCallback } from 'react';
import Header from './components/Header';
import NavigationRail from './components/NavigationRail';
import CoordinateMap from './components/CoordinateMap';
import { REGION_PRESETS } from './data/regions';
import RadioLogPanel from './components/RadioLogPanel';
import ModelStatusPanel from './components/ModelStatusPanel';
import LiveMonitorView from './components/LiveMonitorView';
import IncidentsLedgerView from './components/IncidentsLedgerView';
import EvidenceVaultView from './components/EvidenceVaultView';
import AlertsView from './components/AlertsView';
import MonitoringCoveragePanel from './components/MonitoringCoveragePanel';
import OperationsLogPanel from './components/OperationsLogPanel';
import IncidentDetailModal from './components/IncidentDetailModal';
import SourceRegistryPanel from './components/SourceRegistryPanel';
import StatusBar from './components/StatusBar';

import { DEMO_INCIDENTS } from './data/demoData';
import { getIncidents } from './api/incidents';
import { getObservations, refreshObservations } from './api/fireData';
import { getDetailedHealth, getSystemConfig } from './api/health';

export default function App() {
  const [activeTab, setActiveTab] = useState('OVERVIEW');
  const [selectedIncident, setSelectedIncident] = useState(null);
  const [detailModalIncident, setDetailModalIncident] = useState(null);
  const [realIncidents, setRealIncidents] = useState([]);
  const [realIncidentCounts, setRealIncidentCounts] = useState({ total: 0, high: 0, moderate: 0, low: 0, critical: 0 });
  const [backendOnline, setBackendOnline] = useState(false);
  const [dataMode, setDataMode] = useState('REAL'); // REAL or DEMO
  const [observations, setObservations] = useState([]);
  const [selectedRegion, setSelectedRegion] = useState('GLOBAL');
  const [customBbox, setCustomBbox] = useState(null);
  const [regionMetadata, setRegionMetadata] = useState({
    region: 'GLOBAL',
    region_name: 'GLOBAL',
    observation_count: 0,
    bbox: '-180.0,-90.0,180.0,90.0',
  });
  const [systemHealth, setSystemHealth] = useState(null);
  const [systemConfig, setSystemConfig] = useState(null);
  const [lastUpdated, setLastUpdated] = useState(null);

  const fetchIncidentCounts = useCallback(async () => {
    try {
      const data = await getIncidents();
      const incidents = data || [];
      setBackendOnline(true);
      setRealIncidents(incidents);
      setRealIncidentCounts({
        total: incidents.length,
        critical: incidents.filter(i => i.severity === 'CRITICAL').length,
        high: incidents.filter(i => i.severity === 'HIGH').length,
        moderate: incidents.filter(i => i.severity === 'MODERATE').length,
        low: incidents.filter(i => i.severity === 'LOW').length,
      });
    } catch {
      setBackendOnline(false);
    }
  }, []);

  const fetchObservations = useCallback(async (regionKey = selectedRegion, bboxVal = customBbox) => {
    try {
      const data = await getObservations(500, 48, bboxVal, regionKey);
      let obsList = data?.observations || [];
      if (!obsList || obsList.length === 0) {
        // Trigger background refresh if initial fetch is empty
        try {
          await refreshObservations(true, bboxVal, regionKey);
          const refreshed = await getObservations(500, 48, bboxVal, regionKey);
          obsList = refreshed?.observations || [];
        } catch {
          // ignore background refresh error
        }
      }
      setObservations(obsList);
      setRegionMetadata({
        region: regionKey,
        region_name: REGION_PRESETS[regionKey]?.name || regionKey,
        observation_count: obsList.length,
        bbox: bboxVal || REGION_PRESETS[regionKey]?.bbox || null,
      });
      setLastUpdated(new Date().toISOString());
    } catch {
      // Backend may not be running — no observations available
    }
  }, [selectedRegion, customBbox]);

  const handleRegionChange = useCallback(async (newRegion, newBbox = null) => {
    setSelectedRegion(newRegion);
    setCustomBbox(newBbox);
    try {
      let data = await getObservations(500, 48, newBbox, newRegion);
      let obs = data?.observations || [];
      if (!obs || obs.length === 0) {
        await refreshObservations(true, newBbox, newRegion);
        data = await getObservations(500, 48, newBbox, newRegion);
        obs = data?.observations || [];
      }
      setObservations(obs);
      setRegionMetadata({
        region: newRegion,
        region_name: REGION_PRESETS[newRegion]?.name || newRegion,
        observation_count: obs.length,
        bbox: newBbox || REGION_PRESETS[newRegion]?.bbox || null,
      });
      setLastUpdated(new Date().toISOString());
    } catch (err) {
      console.error("Failed to load observations for region:", newRegion, err);
    }
  }, []);

  const fetchHealth = useCallback(async () => {
    try {
      const [health, config] = await Promise.all([
        getDetailedHealth().catch(() => null),
        getSystemConfig().catch(() => null),
      ]);
      if (health) setSystemHealth(health);
      if (config) {
        setSystemConfig(config);
        // Auto-select mode based on FIRMS config
        if (config.firms_enabled) {
          setDataMode('REAL');
        }
      }
    } catch {
      // Silent — health is optional
    }
  }, []);

  useEffect(() => {
    fetchIncidentCounts();
    fetchObservations(selectedRegion, customBbox);
    fetchHealth();
    const interval = setInterval(() => {
      fetchIncidentCounts();
      fetchObservations(selectedRegion, customBbox);
    }, 15000);
    const healthInterval = setInterval(fetchHealth, 30000);
    return () => {
      clearInterval(interval);
      clearInterval(healthInterval);
    };
  }, [fetchIncidentCounts, fetchObservations, fetchHealth, selectedRegion, customBbox]);

  const handleRefreshData = useCallback(async () => {
    try {
      await refreshObservations(true, customBbox, selectedRegion);
      await fetchObservations(selectedRegion, customBbox);
      await fetchIncidentCounts();
      setLastUpdated(new Date().toISOString());
    } catch {
      // error handled
    }
  }, [selectedRegion, customBbox, fetchObservations, fetchIncidentCounts]);

  const isRealMode = dataMode === 'REAL';
  const firmsConfigured = systemConfig?.firms_enabled || false;

  const displayTotalCount = isRealMode
    ? (realIncidentCounts.total > 0
      ? `${realIncidentCounts.total} REAL`
      : 'NO ACTIVE INCIDENTS')
    : `${DEMO_INCIDENTS.length} DEMO`;

  const handleSelectIncident = (inc) => setSelectedIncident(inc);
  const handleOpenDetailModal = (inc) => setDetailModalIncident(inc);
  const handleCloseDetailModal = () => setDetailModalIncident(null);

  const handleStatusUpdated = () => {
    fetchIncidentCounts();
  };

  return (
    <div style={{ width: '100vw', height: '100vh', display: 'flex', flexDirection: 'column', overflow: 'hidden', backgroundColor: 'var(--bg-app)' }}>
      <Header
        dataMode={dataMode}
        onToggleMode={() => setDataMode(m => m === 'REAL' ? 'DEMO' : 'REAL')}
        firmsConfigured={firmsConfigured}
      />

      <div style={{ flex: 1, display: 'flex', overflow: 'hidden' }}>
        <NavigationRail activeTab={activeTab} setActiveTab={setActiveTab} />

        <main style={{ flex: 1, display: 'flex', padding: '8px', gap: '8px', overflow: 'hidden' }}>

          {(activeTab === 'OVERVIEW' || activeTab === 'MAP') && (
            <>
              <div style={{ flex: 1, display: 'flex', flexDirection: 'column', height: '100%', gap: '8px', overflow: 'hidden' }}>

                {/* Active Situation Summary Strip */}
                <div style={{ padding: '8px 12px', backgroundColor: 'var(--bg-panel)', border: '1px solid var(--border-main)', borderRadius: 'var(--radius-panel)', display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
                    <div style={{ fontSize: '12px', fontWeight: 700, color: 'var(--text-primary)' }}>
                      ACTIVE SITUATION SUMMARY
                    </div>
                    <div style={{ height: '14px', width: '1px', backgroundColor: 'var(--border-subtle)' }} />
                    <div className="font-mono" style={{ fontSize: '11px', color: 'var(--text-secondary)' }}>
                      {displayTotalCount}
                    </div>
                    <span className={`data-mode-badge ${isRealMode ? 'real' : 'demo'}`}>
                      {isRealMode ? '● REAL DATA' : '◆ DEMO DATA'}
                    </span>
                    {backendOnline && (
                      <div style={{ fontSize: '9px', color: 'var(--color-safe)', fontFamily: 'var(--font-mono)', fontWeight: 600 }}>
                        ● BACKEND ONLINE
                      </div>
                    )}
                    {observations.length > 0 && isRealMode && (
                      <div style={{ fontSize: '9px', color: 'var(--color-info)', fontFamily: 'var(--font-mono)', fontWeight: 600 }}>
                        🛰 {observations.length} SATELLITE OBS
                      </div>
                    )}
                    {isRealMode && (
                      <div style={{ fontSize: '9px', color: 'var(--text-accent)', fontFamily: 'var(--font-mono)', fontWeight: 600 }}>
                        📍 {regionMetadata?.region_name || selectedRegion}
                      </div>
                    )}
                  </div>

                  {/* Severity Breakdown + Refresh */}
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                    {isRealMode ? (
                      <>
                        {realIncidentCounts.critical > 0 && (
                          <span className="severity-badge critical">{realIncidentCounts.critical} CRITICAL</span>
                        )}
                        {realIncidentCounts.high > 0 && (
                          <span className="severity-badge high">{realIncidentCounts.high} HIGH</span>
                        )}
                        {realIncidentCounts.moderate > 0 && (
                          <span className="severity-badge moderate">{realIncidentCounts.moderate} MODERATE</span>
                        )}
                        {realIncidentCounts.low > 0 && (
                          <span className="severity-badge low">{realIncidentCounts.low} LOW</span>
                        )}
                        {realIncidentCounts.total === 0 && (
                          <span className="severity-badge safe">ALL CLEAR</span>
                        )}
                      </>
                    ) : (
                      <>
                        <span className="severity-badge high">2 HIGH</span>
                        <span className="severity-badge moderate">1 MODERATE</span>
                        <span className="severity-badge low">1 LOW</span>
                        <span className="demo-tag-subtle" style={{ fontSize: '8px' }}>DEMO DATA</span>
                      </>
                    )}
                    <button onClick={handleRefreshData} className="refresh-btn" title="Refresh data">⟳</button>
                  </div>
                </div>

                {/* Leaflet GIS Map */}
                <CoordinateMap
                  selectedIncident={selectedIncident}
                  onSelectIncident={handleSelectIncident}
                  onOpenDetail={handleOpenDetailModal}
                  onNavigateTab={setActiveTab}
                  dataMode={dataMode}
                  observations={observations}
                  backendOnline={backendOnline}
                  selectedRegion={selectedRegion}
                  onRegionChange={handleRegionChange}
                  regionMetadata={regionMetadata}
                  lastUpdated={lastUpdated}
                />

                {/* Bottom Row */}
                <div style={{ height: '140px', display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '8px', flexShrink: 0 }}>
                  <MonitoringCoveragePanel
                    dataMode={dataMode}
                    systemHealth={systemHealth}
                  />
                  <OperationsLogPanel
                    dataMode={dataMode}
                    observations={observations}
                    realIncidents={realIncidents}
                    selectedRegion={selectedRegion}
                    regionName={regionMetadata?.region_name || selectedRegion}
                    lastUpdated={lastUpdated}
                    systemHealth={systemHealth}
                  />
                </div>
              </div>

              {/* Right Column */}
              <div style={{ width: '320px', display: 'flex', flexDirection: 'column', gap: '8px', flexShrink: 0, height: '100%' }}>
                <div style={{ flex: 1, minHeight: '220px', overflow: 'hidden' }}>
                  <RadioLogPanel
                    selectedIncident={selectedIncident}
                    onSelectIncident={handleSelectIncident}
                    dataMode={dataMode}
                    realIncidents={realIncidents}
                  />
                </div>
                <ModelStatusPanel systemHealth={systemHealth} />
              </div>
            </>
          )}

          {activeTab === 'LIVE_MONITOR' && (
            <LiveMonitorView onAnalysisComplete={fetchIncidentCounts} dataMode={dataMode} />
          )}
          {activeTab === 'INCIDENTS' && (
            <IncidentsLedgerView onOpenDetail={handleOpenDetailModal} dataMode={dataMode} />
          )}
          {activeTab === 'EVIDENCE' && (
            <EvidenceVaultView onSelectIncident={handleOpenDetailModal} dataMode={dataMode} />
          )}
          {activeTab === 'ALERTS' && <AlertsView dataMode={dataMode} />}
          {activeTab === 'SOURCES' && <SourceRegistryPanel />}

        </main>
      </div>

      {/* Incident Detail Modal */}
      {detailModalIncident && (
        <IncidentDetailModal
          incident={detailModalIncident}
          onClose={handleCloseDetailModal}
          onStatusUpdated={handleStatusUpdated}
        />
      )}

      <StatusBar
        backendOnline={backendOnline}
        dataMode={dataMode}
        lastUpdated={lastUpdated}
        observationCount={observations.length}
        systemHealth={systemHealth}
      />
    </div>
  );
}
