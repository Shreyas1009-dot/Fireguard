import React, { useState, useEffect, useCallback } from 'react';
import { MapContainer, TileLayer, Marker, Popup, useMap } from 'react-leaflet';
import L from 'leaflet';
import { DEMO_INCIDENTS } from '../data/demoData';
import { REGION_PRESETS } from '../data/regions';
import { getIncidents } from '../api/incidents';
import { MapPin, Globe, Compass, X } from 'lucide-react';

const ICON_COLORS = {
  satellite: { bg: '#ff6f00', border: '#ffab40' },
  fire: { bg: '#e53935', border: '#ff5252' },
  smoke: { bg: '#fb8c00', border: '#ffa726' },
  safe: { bg: '#43a047', border: '#66bb6a' },
  demo: { bg: '#546e7a', border: '#78909c' },
};

const createCustomIcon = (type, isSelected, isReal = false, isSatellite = false) => {
  let colorSet = ICON_COLORS.fire;
  let label = 'F';
  
  if (isSatellite) { colorSet = ICON_COLORS.satellite; label = '🛰'; }
  else if (type === 'smoke') { colorSet = ICON_COLORS.smoke; label = 'S'; }
  else if (type === 'safe') { colorSet = ICON_COLORS.safe; label = '✓'; }
  else if (!isReal) { colorSet = ICON_COLORS.demo; }

  const size = isSelected ? 26 : isSatellite ? 16 : 20;
  const borderWidth = isReal ? '2px' : '1px';
  const borderColor = isSelected ? '#ffffff' : colorSet.border;

  return L.divIcon({
    className: 'custom-leaflet-marker-wrapper',
    html: `<div style="width: ${size}px; height: ${size}px; border-radius: 50%; background: ${colorSet.bg}; border: ${borderWidth} solid ${borderColor}; display: flex; align-items: center; justify-content: center; font-size: ${isSatellite ? '9px' : '8px'}; font-weight: 900; color: white; ${isSelected ? 'transform: scale(1.15); box-shadow: 0 0 8px rgba(229,57,53,0.6);' : ''}">${isSatellite ? '🛰' : isReal ? '★' : label}</div>`,
    iconSize: [size, size],
    iconAnchor: [size / 2, size / 2],
    popupAnchor: [0, -size / 2],
  });
};

function MapRecenter({ center, zoom }) {
  const map = useMap();
  React.useEffect(() => {
    if (center) {
      const targetZoom = zoom !== undefined && zoom !== null ? zoom : map.getZoom();
      map.flyTo(center, targetZoom, { duration: 0.8 });
    }
  }, [center, zoom, map]);
  return null;
}

function normalizeForMap(inc) {
  return {
    id: inc.incident_id,
    type: inc.fire_confidence > inc.smoke_confidence ? 'fire' : 'smoke',
    severity: inc.severity || 'LOW',
    confidence: inc.fire_confidence || 0,
    locationName: inc.location || 'Location unavailable',
    zone: inc.zone_name || '',
    lat: inc.latitude || null,
    lng: inc.longitude || null,
    status: inc.status || 'DETECTED',
    source_type: inc.source_type || 'SYSTEM',
    source_provider: inc.source_provider,
    isReal: true,
    rawBackend: inc,
  };
}

export default function CoordinateMap({
  selectedIncident,
  onSelectIncident,
  onOpenDetail,
  onNavigateTab,
  dataMode,
  observations = [],
  backendOnline = false,
  selectedRegion = 'GLOBAL',
  onRegionChange,
  regionMetadata = null,
  lastUpdated = null,
}) {
  const [basemap, setBasemap] = useState('dark');
  const [realIncidents, setRealIncidents] = useState([]);
  const [layers, setLayers] = useState({ satellite: true, incidents: true, demo: true });

  // Custom BBox Modal state
  const [showCustomModal, setShowCustomModal] = useState(false);
  const [customBboxForm, setCustomBboxForm] = useState({
    west: '-125.0',
    south: '24.0',
    east: '-66.5',
    north: '49.5'
  });
  const [customError, setCustomError] = useState(null);

  const isRealMode = dataMode === 'REAL';
  const activeRegion = REGION_PRESETS[selectedRegion] || REGION_PRESETS.GLOBAL;
  const regionDisplayName = regionMetadata?.region_name || activeRegion.name;

  const fetchRealIncidents = useCallback(async () => {
    try {
      const data = await getIncidents();
      const withCoords = (data || [])
        .map(normalizeForMap)
        .filter(inc => inc.lat !== null && inc.lng !== null);
      setRealIncidents(withCoords);
    } catch {
      // Backend unavailable
    }
  }, []);

  useEffect(() => {
    fetchRealIncidents();
    const interval = setInterval(fetchRealIncidents, 15000);
    return () => clearInterval(interval);
  }, [fetchRealIncidents]);

  const tileUrls = {
    dark: {
      url: 'https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Base/MapServer/tile/{z}/{y}/{x}',
      referenceUrl: 'https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Reference/MapServer/tile/{z}/{y}/{x}',
      attribution: '&copy; <a href="https://www.esri.com/">Esri</a> &copy; OpenStreetMap contributors',
    },
    satellite: {
      url: 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',
      attribution: 'Source: Esri, Maxar, Earthstar Geographics, GIS User Community',
    },
  };

  // Build markers based on mode and active layers
  const satMarkers = (isRealMode && layers.satellite) ? observations.map(obs => ({
    id: obs.observation_id,
    type: 'satellite',
    lat: obs.latitude,
    lng: obs.longitude,
    confidence: obs.confidence_numeric || 0,
    sensor: obs.sensor,
    source_provider: obs.source_provider,
    observed_at: obs.observed_at,
    frp: obs.frp,
    freshness_status: obs.freshness_status,
    isSatellite: true,
    isReal: true,
    locationName: `Satellite Observation`,
  })).filter(m => m.lat && m.lng) : [];

  const incidentMarkers = (isRealMode && layers.incidents) ? realIncidents : [];
  const demoMarkers = (!isRealMode && layers.demo) ? DEMO_INCIDENTS.filter(d => d.lat && d.lng) : [];

  const allMarkers = [...satMarkers, ...incidentMarkers, ...demoMarkers];

  // Dynamic Viewport Target (Center & Zoom)
  let targetCenter = activeRegion.center || [20.0, 0.0];
  let targetZoom = activeRegion.zoom || 2;

  if (selectedIncident && selectedIncident.lat && selectedIncident.lng) {
    targetCenter = [selectedIncident.lat, selectedIncident.lng];
    targetZoom = 12;
  } else if (selectedRegion === 'CUSTOM' && regionMetadata?.bbox) {
    const parts = regionMetadata.bbox.split(',').map(Number);
    if (parts.length === 4 && !parts.some(isNaN)) {
      targetCenter = [(parts[1] + parts[3]) / 2, (parts[0] + parts[2]) / 2];
      targetZoom = 5;
    }
  }

  const handleSelectRegionPreset = (regionKey) => {
    if (regionKey === 'CUSTOM') {
      setShowCustomModal(true);
      return;
    }
    if (onRegionChange) {
      onRegionChange(regionKey);
    }
  };

  const handleApplyCustomBbox = (e) => {
    e.preventDefault();
    setCustomError(null);
    const w = parseFloat(customBboxForm.west);
    const s = parseFloat(customBboxForm.south);
    const eLng = parseFloat(customBboxForm.east);
    const n = parseFloat(customBboxForm.north);

    if (isNaN(w) || isNaN(s) || isNaN(eLng) || isNaN(n)) {
      setCustomError('Coordinates must be valid numbers.');
      return;
    }
    if (w < -180 || w > 180 || eLng < -180 || eLng > 180) {
      setCustomError('Longitude must be between -180 and 180.');
      return;
    }
    if (s < -90 || s > 90 || n < -90 || n > 90) {
      setCustomError('Latitude must be between -90 and 90.');
      return;
    }
    if (s > n) {
      setCustomError('South latitude cannot exceed North latitude.');
      return;
    }

    const bboxString = `${w},${s},${eLng},${n}`;
    if (onRegionChange) {
      onRegionChange('CUSTOM', bboxString);
    }
    setShowCustomModal(false);
  };

  const freshness = observations[0]?.freshness_status || 'CONNECTED';
  const freshnessColor = freshness === 'FRESH' ? 'var(--color-safe)' : freshness === 'STALE' ? 'var(--color-smoke)' : 'var(--color-safe)';

  return (
    <div className="ops-panel" style={{ flex: 1, position: 'relative', display: 'flex', flexDirection: 'column' }}>
      
      {/* Top Map Header */}
      <div className="ops-panel-header" style={{ padding: '6px 12px', flexWrap: 'wrap', gap: '8px' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <MapPin size={14} color="var(--color-fire)" />
          <span style={{ fontWeight: 700 }}>GIS OPERATIONAL MAP</span>
          <span className={`data-mode-badge ${isRealMode ? 'real' : 'demo'}`} style={{ fontSize: '8px' }}>
            {isRealMode ? 'REAL DATA' : 'DEMO DATA'}
          </span>
        </div>

        {/* Region Selector Pills */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '4px', backgroundColor: 'var(--bg-app)', border: '1px solid var(--border-subtle)', borderRadius: '3px', padding: '2px 4px' }}>
          <Globe size={11} color="var(--color-info)" style={{ marginLeft: '2px' }} />
          <span style={{ fontSize: '9px', fontWeight: 600, color: 'var(--text-disabled)', marginRight: '4px' }}>REGION:</span>
          {Object.values(REGION_PRESETS).map((r) => {
            const isSelected = selectedRegion === r.id;
            return (
              <button
                key={r.id}
                onClick={() => handleSelectRegionPreset(r.id)}
                style={{
                  padding: '2px 7px',
                  backgroundColor: isSelected ? 'var(--bg-card)' : 'transparent',
                  color: isSelected ? 'var(--text-primary)' : 'var(--text-secondary)',
                  border: isSelected ? '1px solid var(--border-main)' : '1px solid transparent',
                  borderRadius: '2px',
                  fontSize: '9px',
                  fontFamily: 'var(--font-mono)',
                  cursor: 'pointer',
                  fontWeight: isSelected ? 700 : 400
                }}
                title={r.description}
              >
                {r.label}
              </button>
            );
          })}
        </div>

        {/* Controls: Layers & Basemap */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          {isRealMode && (
            <>
              <label className="layer-toggle" style={{ fontSize: '9px', display: 'flex', alignItems: 'center', gap: '3px', cursor: 'pointer', color: 'var(--text-secondary)' }}>
                <input type="checkbox" checked={layers.satellite} onChange={e => setLayers(l => ({ ...l, satellite: e.target.checked }))} style={{ width: '10px', height: '10px' }} />
                🛰 SAT ({satMarkers.length})
              </label>
              <label className="layer-toggle" style={{ fontSize: '9px', display: 'flex', alignItems: 'center', gap: '3px', cursor: 'pointer', color: 'var(--text-secondary)' }}>
                <input type="checkbox" checked={layers.incidents} onChange={e => setLayers(l => ({ ...l, incidents: e.target.checked }))} style={{ width: '10px', height: '10px' }} />
                ★ INC ({incidentMarkers.length})
              </label>
            </>
          )}

          <div style={{ display: 'flex', backgroundColor: 'var(--bg-app)', border: '1px solid var(--border-subtle)', borderRadius: '2px', padding: '2px' }}>
            {['dark', 'satellite'].map((mode) => (
              <button
                key={mode}
                onClick={() => setBasemap(mode)}
                style={{ padding: '2px 8px', backgroundColor: basemap === mode ? 'var(--bg-card)' : 'transparent', color: basemap === mode ? 'var(--text-primary)' : 'var(--text-secondary)', border: 'none', borderRadius: '2px', fontSize: '9px', fontFamily: 'var(--font-mono)', cursor: 'pointer', fontWeight: basemap === mode ? 600 : 400 }}
              >
                {mode === 'dark' ? 'DARK GIS' : 'SATELLITE'}
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Region Status & Freshness Info Bar */}
      <div style={{ padding: '4px 12px', backgroundColor: 'var(--bg-card)', borderBottom: '1px solid var(--border-subtle)', display: 'flex', alignItems: 'center', justifyContent: 'space-between', fontSize: '9px', fontFamily: 'var(--font-mono)' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
          <span style={{ color: 'var(--text-primary)', fontWeight: 700 }}>
            📍 {regionDisplayName}
          </span>
          <span style={{ color: 'var(--border-subtle)' }}>|</span>
          <span style={{ color: 'var(--color-info)', fontWeight: 600 }}>
            🛰 {satMarkers.length} ACTIVE OBSERVATIONS
          </span>
          {regionMetadata?.bbox && (
            <>
              <span style={{ color: 'var(--border-subtle)' }}>|</span>
              <span style={{ color: 'var(--text-disabled)' }}>
                BBOX: [{regionMetadata.bbox}]
              </span>
            </>
          )}
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
          <span style={{ color: freshnessColor, fontWeight: 600 }}>
            ● {freshness}
          </span>
          {lastUpdated && (
            <span style={{ color: 'var(--text-disabled)' }}>
              UPDATED: {new Date(lastUpdated).toLocaleTimeString()}
            </span>
          )}
        </div>
      </div>

      {/* Interactive Map */}
      <div style={{ flex: 1, width: '100%', position: 'relative' }}>
        <MapContainer
          center={targetCenter}
          zoom={targetZoom}
          scrollWheelZoom={true}
          style={{ width: '100%', height: '100%' }}
          zoomControl={true}
        >
          <TileLayer key={`${basemap}-base`} url={tileUrls[basemap].url} attribution={tileUrls[basemap].attribution} maxZoom={18} />
          {basemap === 'dark' && tileUrls.dark.referenceUrl && (
            <TileLayer key="dark-reference" url={tileUrls.dark.referenceUrl} attribution="" maxZoom={18} />
          )}

          <MapRecenter center={targetCenter} zoom={targetZoom} />

          {allMarkers.map((m) => {
            if (m.lat === null || m.lat === undefined || m.lng === null || m.lng === undefined) return null;
            const isSelected = selectedIncident && selectedIncident.id === m.id;
            const icon = createCustomIcon(m.type, isSelected, !!m.isReal, !!m.isSatellite);

            return (
              <Marker
                key={m.id}
                position={[m.lat, m.lng]}
                icon={icon}
                eventHandlers={{ click: () => onSelectIncident && onSelectIncident(m) }}
              >
                <Popup>
                  <div style={{ minWidth: '220px', fontSize: '11px' }}>
                    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '4px', borderBottom: '1px solid var(--border-subtle)', paddingBottom: '4px' }}>
                      <strong style={{ fontFamily: 'var(--font-mono)', color: 'var(--text-primary)', fontSize: '10px' }}>
                        {m.isSatellite ? 'SATELLITE OBSERVATION' : m.id}
                      </strong>
                      <span className={`data-mode-badge ${m.isReal ? 'real' : 'demo'}`} style={{ fontSize: '7px' }}>
                        {m.isReal ? (m.isSatellite ? 'SATELLITE' : 'REAL') : 'DEMO'}
                      </span>
                    </div>

                    {m.isSatellite ? (
                      <>
                        <div style={{ fontSize: '10px', color: 'var(--text-secondary)', marginBottom: '2px' }}>
                          Provider: {m.source_provider || 'NASA_FIRMS'}
                        </div>
                        <div style={{ fontSize: '10px', color: 'var(--text-secondary)', marginBottom: '2px' }}>
                          Sensor: {m.sensor || 'Unknown'}
                        </div>
                        <div style={{ fontSize: '10px', color: 'var(--text-secondary)', marginBottom: '2px' }}>
                          Observed: {m.observed_at || 'Unknown'}
                        </div>
                        <div className="font-mono" style={{ fontSize: '10px', color: 'var(--text-secondary)', marginBottom: '2px' }}>
                          Lat: {Number(m.lat).toFixed(4)}, Lng: {Number(m.lng).toFixed(4)}
                        </div>
                        {m.confidence > 0 && (
                          <div style={{ fontSize: '10px', color: 'var(--text-secondary)', marginBottom: '2px' }}>
                            Confidence: {m.confidence}
                          </div>
                        )}
                        {m.frp != null && (
                          <div style={{ fontSize: '10px', color: 'var(--text-secondary)', marginBottom: '2px' }}>
                            FRP: {m.frp} MW
                          </div>
                        )}
                        <div style={{ fontSize: '9px', color: m.freshness_status === 'FRESH' ? 'var(--color-safe)' : m.freshness_status === 'STALE' ? 'var(--color-smoke)' : 'var(--color-fire)', fontWeight: 600, marginBottom: '4px' }}>
                          {m.freshness_status || 'UNKNOWN'}
                        </div>
                      </>
                    ) : (
                      <>
                        <div style={{ color: 'var(--text-primary)', fontWeight: 600, marginBottom: '2px' }}>{m.locationName}</div>
                        <div className="font-mono" style={{ color: 'var(--text-secondary)', fontSize: '10px', marginBottom: '6px' }}>
                          Lat: {Number(m.lat).toFixed(4)}, Lng: {Number(m.lng).toFixed(4)}
                        </div>
                      </>
                    )}

                    {!m.isSatellite && (
                      <button
                        onClick={() => onOpenDetail && onOpenDetail(m)}
                        style={{ width: '100%', padding: '3px 6px', backgroundColor: 'var(--bg-hover)', border: '1px solid var(--border-main)', borderRadius: '2px', color: 'var(--text-primary)', fontSize: '9px', fontFamily: 'var(--font-mono)', cursor: 'pointer' }}
                      >
                        OPEN DETAIL →
                      </button>
                    )}
                  </div>
                </Popup>
              </Marker>
            );
          })}
        </MapContainer>

        {/* Empty Area Alert */}
        {isRealMode && allMarkers.length === 0 && (
          <div style={{
            position: 'absolute', top: '50%', left: '50%', transform: 'translate(-50%, -50%)',
            backgroundColor: 'rgba(26, 29, 27, 0.94)', padding: '16px 24px', borderRadius: '4px',
            border: '1px solid var(--border-main)', zIndex: 1000, textAlign: 'center', backdropFilter: 'blur(4px)'
          }}>
            <div style={{ fontSize: '12px', fontWeight: 700, color: 'var(--text-primary)', marginBottom: '4px' }}>
              NO ACTIVE FIRE OBSERVATIONS
            </div>
            <div style={{ fontSize: '10px', color: 'var(--text-secondary)' }}>
              {backendOnline
                ? `No satellite observations detected in ${regionDisplayName}`
                : 'Backend unavailable'}
            </div>
          </div>
        )}

        {/* Inspector HUD */}
        {selectedIncident && !selectedIncident.isSatellite && (
          <div
            style={{
              position: 'absolute', bottom: '16px', left: '16px', width: '300px',
              backgroundColor: 'rgba(26, 29, 27, 0.94)',
              border: '1px solid var(--border-main)', borderRadius: 'var(--radius-panel)',
              padding: '10px 12px', backdropFilter: 'blur(4px)',
              boxShadow: '0 4px 20px rgba(0,0,0,0.6)', zIndex: 1000
            }}
          >
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '6px', borderBottom: '1px solid var(--border-subtle)', paddingBottom: '4px' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                <span className="font-mono" style={{ fontSize: '12px', fontWeight: 700, color: 'var(--text-primary)' }}>{selectedIncident.id}</span>
                <span className={`data-mode-badge ${selectedIncident.isReal ? 'real' : 'demo'}`} style={{ fontSize: '7px' }}>
                  {selectedIncident.isReal ? 'REAL' : 'DEMO'}
                </span>
              </div>
            </div>

            <div style={{ fontSize: '11px', fontWeight: 600, color: 'var(--text-primary)', marginBottom: '2px' }}>{selectedIncident.locationName}</div>
            <div className="font-mono" style={{ fontSize: '10px', color: 'var(--text-secondary)', marginBottom: '8px' }}>
              {(selectedIncident.confidence * 100).toFixed(1)}% Confidence
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '4px', marginBottom: '8px', padding: '6px', backgroundColor: 'var(--bg-card)', borderRadius: '2px' }}>
              <div>
                <span style={{ fontSize: '8px', color: 'var(--text-disabled)', display: 'block' }}>RISK SCORE</span>
                <span className="font-mono" style={{ fontSize: '12px', fontWeight: 700, color: 'var(--color-fire)' }}>
                  {selectedIncident.riskScore || selectedIncident.risk_score || 'N/A'}
                </span>
              </div>
              <div>
                <span style={{ fontSize: '8px', color: 'var(--text-disabled)', display: 'block' }}>STATUS</span>
                <span className="font-mono" style={{ fontSize: '10px', color: 'var(--color-safe)', fontWeight: 600 }}>
                  {selectedIncident.status}
                </span>
              </div>
            </div>

            <div style={{ display: 'flex', gap: '6px' }}>
              <button
                onClick={() => onNavigateTab && onNavigateTab('EVIDENCE')}
                style={{ flex: 1, padding: '4px 6px', backgroundColor: 'var(--bg-panel)', border: '1px solid var(--border-main)', borderRadius: '2px', color: 'var(--text-primary)', fontSize: '9px', fontFamily: 'var(--font-mono)', cursor: 'pointer' }}
              >
                VIEW EVIDENCE
              </button>
              <button
                onClick={() => onOpenDetail && onOpenDetail(selectedIncident)}
                style={{ flex: 1, padding: '4px 6px', backgroundColor: 'var(--color-fire-bg)', border: '1px solid rgba(229,57,53,0.4)', borderRadius: '2px', color: 'var(--color-fire)', fontSize: '9px', fontFamily: 'var(--font-mono)', cursor: 'pointer', fontWeight: 600 }}
              >
                OPEN INCIDENT →
              </button>
            </div>
          </div>
        )}

        {/* Custom Bounding Box Modal */}
        {showCustomModal && (
          <div style={{
            position: 'absolute', top: 0, left: 0, right: 0, bottom: 0,
            backgroundColor: 'rgba(0,0,0,0.6)', backdropFilter: 'blur(3px)',
            display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 2000
          }}>
            <div style={{
              width: '360px', backgroundColor: 'var(--bg-panel)',
              border: '1px solid var(--border-main)', borderRadius: 'var(--radius-panel)',
              padding: '16px', boxShadow: '0 8px 32px rgba(0,0,0,0.8)'
            }}>
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '12px', borderBottom: '1px solid var(--border-subtle)', paddingBottom: '6px' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                  <Compass size={14} color="var(--color-info)" />
                  <span style={{ fontSize: '12px', fontWeight: 700, color: 'var(--text-primary)' }}>CUSTOM BOUNDING BOX</span>
                </div>
                <button onClick={() => setShowCustomModal(false)} style={{ background: 'none', border: 'none', color: 'var(--text-disabled)', cursor: 'pointer' }}>
                  <X size={14} />
                </button>
              </div>

              {customError && (
                <div style={{ padding: '6px 8px', backgroundColor: 'rgba(229,57,53,0.12)', border: '1px solid var(--color-fire)', borderRadius: '2px', color: 'var(--color-fire)', fontSize: '10px', marginBottom: '10px' }}>
                  {customError}
                </div>
              )}

              <form onSubmit={handleApplyCustomBbox} style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '8px' }}>
                  <div>
                    <label style={{ fontSize: '9px', color: 'var(--text-disabled)', display: 'block', marginBottom: '2px' }}>WEST LNG (-180 to 180)</label>
                    <input
                      type="text"
                      value={customBboxForm.west}
                      onChange={e => setCustomBboxForm(f => ({ ...f, west: e.target.value }))}
                      style={{ width: '100%', padding: '4px 6px', backgroundColor: 'var(--bg-card)', border: '1px solid var(--border-subtle)', color: 'var(--text-primary)', fontFamily: 'var(--font-mono)', fontSize: '11px', borderRadius: '2px' }}
                      required
                    />
                  </div>
                  <div>
                    <label style={{ fontSize: '9px', color: 'var(--text-disabled)', display: 'block', marginBottom: '2px' }}>SOUTH LAT (-90 to 90)</label>
                    <input
                      type="text"
                      value={customBboxForm.south}
                      onChange={e => setCustomBboxForm(f => ({ ...f, south: e.target.value }))}
                      style={{ width: '100%', padding: '4px 6px', backgroundColor: 'var(--bg-card)', border: '1px solid var(--border-subtle)', color: 'var(--text-primary)', fontFamily: 'var(--font-mono)', fontSize: '11px', borderRadius: '2px' }}
                      required
                    />
                  </div>
                  <div>
                    <label style={{ fontSize: '9px', color: 'var(--text-disabled)', display: 'block', marginBottom: '2px' }}>EAST LNG (-180 to 180)</label>
                    <input
                      type="text"
                      value={customBboxForm.east}
                      onChange={e => setCustomBboxForm(f => ({ ...f, east: e.target.value }))}
                      style={{ width: '100%', padding: '4px 6px', backgroundColor: 'var(--bg-card)', border: '1px solid var(--border-subtle)', color: 'var(--text-primary)', fontFamily: 'var(--font-mono)', fontSize: '11px', borderRadius: '2px' }}
                      required
                    />
                  </div>
                  <div>
                    <label style={{ fontSize: '9px', color: 'var(--text-disabled)', display: 'block', marginBottom: '2px' }}>NORTH LAT (-90 to 90)</label>
                    <input
                      type="text"
                      value={customBboxForm.north}
                      onChange={e => setCustomBboxForm(f => ({ ...f, north: e.target.value }))}
                      style={{ width: '100%', padding: '4px 6px', backgroundColor: 'var(--bg-card)', border: '1px solid var(--border-subtle)', color: 'var(--text-primary)', fontFamily: 'var(--font-mono)', fontSize: '11px', borderRadius: '2px' }}
                      required
                    />
                  </div>
                </div>

                <div style={{ display: 'flex', gap: '8px', marginTop: '8px' }}>
                  <button
                    type="button"
                    onClick={() => setShowCustomModal(false)}
                    style={{ flex: 1, padding: '5px', backgroundColor: 'var(--bg-card)', border: '1px solid var(--border-subtle)', borderRadius: '2px', color: 'var(--text-secondary)', fontSize: '10px', fontFamily: 'var(--font-mono)', cursor: 'pointer' }}
                  >
                    CANCEL
                  </button>
                  <button
                    type="submit"
                    style={{ flex: 1, padding: '5px', backgroundColor: 'var(--color-fire)', border: 'none', borderRadius: '2px', color: 'white', fontSize: '10px', fontFamily: 'var(--font-mono)', fontWeight: 600, cursor: 'pointer' }}
                  >
                    APPLY REGION
                  </button>
                </div>
              </form>
            </div>
          </div>
        )}

      </div>
    </div>
  );
}
