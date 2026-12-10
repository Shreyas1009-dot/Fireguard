import React from 'react';
import { Shield } from 'lucide-react';

export default function Header({ dataMode = 'REAL', onToggleMode, firmsConfigured = false }) {
  const isReal = dataMode === 'REAL';

  return (
    <header style={{
      height: '42px', display: 'flex', alignItems: 'center', justifyContent: 'space-between',
      padding: '0 16px', backgroundColor: 'var(--bg-panel)',
      borderBottom: '1px solid var(--border-main)', flexShrink: 0,
    }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
        <Shield size={18} color="var(--color-fire)" />
        <span style={{ fontSize: '14px', fontWeight: 800, letterSpacing: '1.5px', color: 'var(--text-primary)' }}>
          FIREGUARD
        </span>
        <span style={{ fontSize: '10px', fontWeight: 500, color: 'var(--color-fire)', opacity: 0.8 }}>AI</span>
        <span style={{ fontSize: '9px', fontFamily: 'var(--font-mono)', color: 'var(--text-disabled)', marginLeft: '8px' }}>
          v6.0 — REAL-WORLD MONITORING
        </span>
      </div>

      <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
        {firmsConfigured && (
          <span style={{ fontSize: '8px', fontFamily: 'var(--font-mono)', color: 'var(--color-safe)', fontWeight: 600 }}>
            🛰 FIRMS CONNECTED
          </span>
        )}

        <button
          onClick={onToggleMode}
          className={`data-mode-toggle ${isReal ? 'real' : 'demo'}`}
          title={isReal ? 'Switch to demo data' : 'Switch to real data'}
        >
          {isReal ? '● REAL DATA' : '◆ DEMO MODE'}
        </button>
      </div>
    </header>
  );
}
