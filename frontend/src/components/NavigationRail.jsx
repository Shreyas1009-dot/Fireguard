import React from 'react';
import { 
  LayoutDashboard, 
  Radio, 
  Flame, 
  Map as MapIcon, 
  ShieldCheck, 
  Bell,
  Camera,
  Cpu 
} from 'lucide-react';

const NAV_ITEMS = [
  { id: 'OVERVIEW', label: 'Overview', icon: LayoutDashboard },
  { id: 'LIVE_MONITOR', label: 'Live Monitor', icon: Radio },
  { id: 'INCIDENTS', label: 'Incidents', icon: Flame },
  { id: 'MAP', label: 'Map', icon: MapIcon },
  { id: 'EVIDENCE', label: 'Evidence', icon: ShieldCheck },
  { id: 'ALERTS', label: 'Alerts', icon: Bell },
  { id: 'SOURCES', label: 'Sources', icon: Camera },
];

export default function NavigationRail({ activeTab, setActiveTab }) {
  return (
    <aside 
      style={{
        width: '180px',
        backgroundColor: 'var(--bg-panel)',
        borderRight: '1px solid var(--border-main)',
        display: 'flex',
        flexDirection: 'column',
        justify: 'space-between',
        padding: '8px 0',
        userSelect: 'none',
        flexShrink: 0
      }}
    >
      <div>
        <div style={{ padding: '4px 12px 8px 12px', fontSize: '10px', color: 'var(--text-disabled)', fontWeight: 600, letterSpacing: '0.06em' }}>
          NAVIGATION
        </div>

        <nav style={{ display: 'flex', flexDirection: 'column', gap: '1px' }}>
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const isActive = activeTab === item.id;
            return (
              <button
                key={item.id}
                onClick={() => setActiveTab(item.id)}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: '10px',
                  padding: '8px 12px',
                  width: '100%',
                  backgroundColor: isActive ? 'var(--bg-active)' : 'transparent',
                  borderLeft: isActive ? '3px solid var(--color-fire)' : '3px solid transparent',
                  borderTop: 'none',
                  borderRight: 'none',
                  borderBottom: 'none',
                  color: isActive ? 'var(--text-primary)' : 'var(--text-secondary)',
                  cursor: 'pointer',
                  textAlign: 'left',
                  fontSize: '12px',
                  fontWeight: isActive ? 600 : 400,
                  transition: 'background 0.1s ease'
                }}
              >
                <Icon 
                  size={15} 
                  color={isActive ? 'var(--color-fire)' : 'var(--text-secondary)'} 
                />
                <span>{item.label}</span>
              </button>
            );
          })}
        </nav>
      </div>

      {/* Model Spec Box at Bottom */}
      <div 
        style={{
          margin: '8px',
          padding: '8px 10px',
          backgroundColor: 'var(--bg-card)',
          border: '1px solid var(--border-subtle)',
          borderRadius: 'var(--radius-panel)',
          display: 'flex',
          flexDirection: 'column',
          gap: '4px'
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
          <span style={{ fontSize: '9px', color: 'var(--text-disabled)', fontWeight: 600 }}>MODEL</span>
          <Cpu size={12} color="var(--color-safe)" />
        </div>
        <span className="font-mono" style={{ fontSize: '11px', color: 'var(--text-primary)', fontWeight: 600 }}>
          YOLO26n READY
        </span>
        <span style={{ fontSize: '9px', color: 'var(--text-secondary)' }}>
          640 × 640 • 2 Classes
        </span>
      </div>
    </aside>
  );
}
