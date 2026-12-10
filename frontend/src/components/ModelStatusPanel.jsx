import React, { useEffect, useState } from 'react';
import { DEMO_MODEL_STATUS } from '../data/demoData';
import { getHealth } from '../api/incidents';
import { Cpu, CheckCircle2, AlertCircle } from 'lucide-react';

export default function ModelStatusPanel() {
  const { holdoutBenchmark } = DEMO_MODEL_STATUS;
  const [backendHealth, setBackendHealth] = useState(null);

  useEffect(() => {
    getHealth()
      .then((data) => setBackendHealth(data))
      .catch(() => setBackendHealth(null));
  }, []);

  return (
    <div className="ops-panel" style={{ padding: '12px', display: 'flex', flexDirection: 'column', gap: '8px' }}>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', borderBottom: '1px solid var(--border-subtle)', paddingBottom: '6px' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
          <Cpu size={14} color="var(--color-safe)" />
          <span style={{ fontSize: '11px', fontWeight: 600, color: 'var(--text-primary)' }}>
            DETECTOR MODEL STATUS
          </span>
        </div>
        <span className="demo-tag-subtle" style={{ fontSize: '8px' }}>SPEC & BENCHMARK</span>
      </div>

      {/* Grid of Technical Badges */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '6px' }}>
        <div style={{ padding: '4px 6px', backgroundColor: 'var(--bg-card)', border: '1px solid var(--border-subtle)', borderRadius: '2px' }}>
          <span style={{ fontSize: '8px', color: 'var(--text-disabled)', display: 'block' }}>MODEL</span>
          <span className="font-mono" style={{ fontSize: '11px', fontWeight: 600, color: 'var(--text-primary)' }}>
            {DEMO_MODEL_STATUS.modelName}
          </span>
        </div>

        <div style={{ padding: '4px 6px', backgroundColor: 'var(--bg-card)', border: '1px solid var(--border-subtle)', borderRadius: '2px' }}>
          <span style={{ fontSize: '8px', color: 'var(--text-disabled)', display: 'block' }}>CLASSES</span>
          <span style={{ fontSize: '10px', fontWeight: 600, color: 'var(--text-primary)' }}>
            {DEMO_MODEL_STATUS.classes}
          </span>
        </div>

        <div style={{ padding: '4px 6px', backgroundColor: 'var(--bg-card)', border: '1px solid var(--border-subtle)', borderRadius: '2px' }}>
          <span style={{ fontSize: '8px', color: 'var(--text-disabled)', display: 'block' }}>RESOLUTION</span>
          <span className="font-mono" style={{ fontSize: '10px', fontWeight: 600, color: 'var(--text-primary)' }}>
            {DEMO_MODEL_STATUS.inputResolution}
          </span>
        </div>

        <div style={{ padding: '4px 6px', backgroundColor: 'var(--bg-card)', border: '1px solid var(--border-subtle)', borderRadius: '2px' }}>
          <span style={{ fontSize: '8px', color: 'var(--text-disabled)', display: 'block' }}>MODEL STATUS</span>
          <span style={{ fontSize: '11px', fontWeight: 700, color: 'var(--color-safe)' }}>
            {DEMO_MODEL_STATUS.status}
          </span>
        </div>
      </div>

      {/* Verified Benchmark Metrics Section (Task 6) */}
      <div style={{ padding: '8px', backgroundColor: 'var(--bg-card)', border: '1px solid var(--border-subtle)', borderRadius: '2px' }}>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '4px' }}>
          <span style={{ fontSize: '9px', fontWeight: 700, color: 'var(--text-secondary)', letterSpacing: '0.04em' }}>
            D-FIRE HOLDOUT BENCHMARK (4,306 IMAGES)
          </span>
          <span style={{ fontSize: '8px', color: 'var(--text-disabled)', fontFamily: 'var(--font-mono)' }}>REFERENCE</span>
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '4px', marginBottom: '4px' }}>
          <div>
            <span style={{ fontSize: '8px', color: 'var(--text-disabled)', display: 'block' }}>PRECISION</span>
            <span className="font-mono" style={{ fontSize: '11px', fontWeight: 600, color: 'var(--text-primary)' }}>
              {holdoutBenchmark.precision}
            </span>
          </div>
          <div>
            <span style={{ fontSize: '8px', color: 'var(--text-disabled)', display: 'block' }}>RECALL</span>
            <span className="font-mono" style={{ fontSize: '11px', fontWeight: 600, color: 'var(--text-primary)' }}>
              {holdoutBenchmark.recall}
            </span>
          </div>
          <div>
            <span style={{ fontSize: '8px', color: 'var(--text-disabled)', display: 'block' }}>mAP50</span>
            <span className="font-mono" style={{ fontSize: '11px', fontWeight: 600, color: 'var(--color-safe)' }}>
              {holdoutBenchmark.mAP50}
            </span>
          </div>
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '4px' }}>
          <div>
            <span style={{ fontSize: '8px', color: 'var(--text-disabled)', display: 'block' }}>mAP50-95</span>
            <span className="font-mono" style={{ fontSize: '11px', fontWeight: 600, color: 'var(--text-primary)' }}>
              {holdoutBenchmark.mAP50_95}
            </span>
          </div>
          <div>
            <span style={{ fontSize: '8px', color: 'var(--text-disabled)', display: 'block' }}>FIRE AP50</span>
            <span className="font-mono" style={{ fontSize: '11px', fontWeight: 600, color: 'var(--color-fire)' }}>
              {holdoutBenchmark.fireAP50 || 0.813}
            </span>
          </div>
          <div>
            <span style={{ fontSize: '8px', color: 'var(--text-disabled)', display: 'block' }}>SMOKE AP50</span>
            <span className="font-mono" style={{ fontSize: '11px', fontWeight: 600, color: 'var(--color-smoke)' }}>
              {holdoutBenchmark.smokeAP50 || 0.676}
            </span>
          </div>
        </div>
      </div>

      {/* Backend Link Status */}
      <div style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '9px', color: 'var(--text-secondary)' }}>
        {backendHealth ? (
          <>
            <CheckCircle2 size={12} color="var(--color-safe)" />
            <span>FASTAPI BACKEND: <strong style={{ color: 'var(--color-safe)' }}>ONLINE ({backendHealth.mock_mode ? 'MOCK MODE' : 'REAL YOLO26n MODEL'})</strong></span>
          </>
        ) : (
          <>
            <AlertCircle size={12} color="var(--color-smoke)" />
            <span>FASTAPI BACKEND: <strong style={{ color: 'var(--color-smoke)' }}>OFFLINE (START FASTAPI SERVER)</strong></span>
          </>
        )}
      </div>
    </div>
  );
}
