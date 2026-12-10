import React, { useState, useRef, useEffect, useCallback } from 'react';
import { analyzeImage } from '../api/detection';
import { Radio, Upload, Cpu, AlertCircle, Loader2, Play, Pause, SkipBack, SkipForward, RefreshCw } from 'lucide-react';

// D-Fire sample images for DEMO PLAYBACK with REAL YOLO26n ANALYSIS
const DEMO_SAMPLES = [
  { frame: 1, id: 'SAMPLE-01', name: 'AoF01030', label: 'Active Fire Site', filename: 'AoF01030.jpg', ref: '/sample_images/AoF01030.jpg' },
  { frame: 2, id: 'SAMPLE-02', name: 'AoF00015', label: 'Smoke Plume',       filename: 'AoF00015.jpg', ref: '/sample_images/AoF00015.jpg' },
  { frame: 3, id: 'SAMPLE-03', name: 'AoF00007', label: 'Active Fire Site 2',filename: 'AoF00007.jpg', ref: '/sample_images/AoF00007.jpg' },
  { frame: 4, id: 'SAMPLE-04', name: 'AoF00103', label: 'Haze/Smoke Layer',  filename: 'AoF00103.jpg', ref: '/sample_images/AoF00103.jpg' },
];

const getSeverityColor = (severity) => {
  switch (severity) {
    case 'HIGH':     return 'var(--color-fire)';
    case 'MODERATE': return 'var(--color-smoke)';
    case 'LOW':      return 'var(--color-info)';
    default:         return 'var(--color-safe)';
  }
};

export default function LiveMonitorView({ onAnalysisComplete }) {
  // Current mode: 'SAMPLE_GRID' | 'DEMO_SEQUENCE' | 'REAL_ANALYSIS'
  const [activeMode, setActiveMode] = useState('SAMPLE_GRID');
  const [selectedSample, setSelectedSample] = useState(DEMO_SAMPLES[0]);

  // Real Analysis state
  const [analysisResult, setAnalysisResult] = useState(null);
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [errorMessage, setErrorMessage] = useState(null);
  const [previewImage, setPreviewImage] = useState(null);
  const fileInputRef = useRef(null);

  // Demo sequence playback state
  const [seqFrameIdx, setSeqFrameIdx] = useState(0);
  const [seqIsPlaying, setSeqIsPlaying] = useState(false);
  const [seqResults, setSeqResults] = useState([]); // per-frame analysis results
  const [seqIsAnalyzing, setSeqIsAnalyzing] = useState(false);
  const playTimerRef = useRef(null);

  const totalFrames = DEMO_SAMPLES.length;
  const currentSeqFrame = DEMO_SAMPLES[seqFrameIdx];
  const currentSeqResult = seqResults[seqFrameIdx] || null;

  // Analyze a single sequence frame with real YOLO26n
  const analyzeSequenceFrame = useCallback(async (frameIdx) => {
    const frame = DEMO_SAMPLES[frameIdx];
    if (!frame) return;
    setSeqIsAnalyzing(true);
    try {
      const data = await analyzeImage(frame.filename, { confThreshold: 0.25 });
      setSeqResults((prev) => {
        const updated = [...prev];
        updated[frameIdx] = { ...data, frame: frame.frame, frameLabel: frame.label, timestamp: new Date().toISOString() };
        return updated;
      });
      if (onAnalysisComplete) onAnalysisComplete(data);
    } catch {
      setSeqResults((prev) => {
        const updated = [...prev];
        updated[frameIdx] = { error: true, frame: frame.frame, frameLabel: frame.label };
        return updated;
      });
    } finally {
      setSeqIsAnalyzing(false);
    }
  }, [onAnalysisComplete]);

  // Auto-play timer for demo sequence playback
  useEffect(() => {
    if (seqIsPlaying) {
      playTimerRef.current = setTimeout(async () => {
        if (!seqResults[seqFrameIdx]) {
          await analyzeSequenceFrame(seqFrameIdx);
        }
        const next = (seqFrameIdx + 1) % totalFrames;
        setSeqFrameIdx(next);
      }, seqResults[seqFrameIdx] ? 3000 : 800);
    }
    return () => clearTimeout(playTimerRef.current);
  }, [seqIsPlaying, seqFrameIdx, seqResults, analyzeSequenceFrame, totalFrames]);

  // Auto-analyze frame when index changes
  useEffect(() => {
    if (activeMode === 'DEMO_SEQUENCE' && !seqResults[seqFrameIdx] && !seqIsAnalyzing) {
      analyzeSequenceFrame(seqFrameIdx);
    }
  }, [seqFrameIdx, activeMode, seqResults, seqIsAnalyzing, analyzeSequenceFrame]);

  const handleStartDemoSequence = () => {
    setActiveMode('DEMO_SEQUENCE');
    setSeqFrameIdx(0);
    setSeqResults([]);
    setSeqIsPlaying(false);
    setErrorMessage(null);
  };

  const handleSeqPrev = () => {
    setSeqIsPlaying(false);
    setSeqFrameIdx((i) => Math.max(0, i - 1));
  };

  const handleSeqNext = () => {
    setSeqIsPlaying(false);
    setSeqFrameIdx((i) => Math.min(totalFrames - 1, i + 1));
  };

  const handleSeqReset = () => {
    setSeqIsPlaying(false);
    setSeqFrameIdx(0);
    setSeqResults([]);
    clearTimeout(playTimerRef.current);
  };

  // Run real analysis on upload or sample image
  const handleRunRealAnalysis = async (imageInput, displaySrc) => {
    setIsAnalyzing(true);
    setErrorMessage(null);
    setAnalysisResult(null);
    setActiveMode('REAL_ANALYSIS');
    if (displaySrc) setPreviewImage(displaySrc);

    try {
      const data = await analyzeImage(imageInput, { confThreshold: 0.25 });
      setAnalysisResult(data);
      if (onAnalysisComplete) onAnalysisComplete(data);
    } catch (err) {
      setErrorMessage(err.message || 'Unable to analyze image.');
    } finally {
      setIsAnalyzing(false);
    }
  };

  const handleFileUpload = (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    if (!file.type.startsWith('image/')) {
      setErrorMessage('Invalid image file type. Please upload a JPG, JPEG, or PNG image.');
      return;
    }
    if (file.size > 20 * 1024 * 1024) {
      setErrorMessage('File size exceeds 20MB limit.');
      return;
    }
    const reader = new FileReader();
    reader.onload = (event) => {
      const src = event.target?.result;
      handleRunRealAnalysis(file, src);
    };
    reader.readAsDataURL(file);
  };

  const currentDisplayImage = activeMode === 'REAL_ANALYSIS'
    ? (previewImage || selectedSample.ref)
    : activeMode === 'DEMO_SEQUENCE'
    ? currentSeqFrame.ref
    : selectedSample.ref;

  const activeResult = activeMode === 'DEMO_SEQUENCE' ? currentSeqResult : analysisResult;

  return (
    <div style={{ flex: 1, display: 'flex', gap: '8px', overflow: 'hidden' }}>

      {/* Main Workspace */}
      <div style={{ flex: 1, display: 'flex', flexDirection: 'column', gap: '8px', overflow: 'hidden' }}>

        {/* Workspace Toolbar */}
        <div className="ops-panel-header" style={{ padding: '8px 12px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <Radio size={14} color={
              activeMode === 'REAL_ANALYSIS' ? 'var(--color-fire)' :
              activeMode === 'DEMO_SEQUENCE' ? 'var(--color-smoke)' :
              'var(--color-info)'
            } />
            <span style={{ fontWeight: 600 }}>
              {activeMode === 'REAL_ANALYSIS' ? 'REAL YOLO26n INFERENCE WORKSPACE' :
               activeMode === 'DEMO_SEQUENCE' ? 'DEMO PLAYBACK — REAL YOLO26n ANALYSIS' :
               'DEMO VISUAL INPUT SAMPLES'}
            </span>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <input type="file" ref={fileInputRef} accept="image/*" style={{ display: 'none' }} onChange={handleFileUpload} />

            <button
              onClick={() => fileInputRef.current?.click()}
              style={{ padding: '4px 10px', backgroundColor: 'var(--color-fire-bg)', border: '1px solid rgba(229, 57, 53, 0.4)', borderRadius: '2px', color: 'var(--color-fire)', fontSize: '10px', fontFamily: 'var(--font-mono)', fontWeight: 600, cursor: 'pointer', display: 'flex', alignItems: 'center', gap: '6px' }}
            >
              <Upload size={12} />
              <span>ANALYZE LOCAL IMAGE</span>
            </button>

            <button
              onClick={handleStartDemoSequence}
              style={{ padding: '4px 10px', backgroundColor: activeMode === 'DEMO_SEQUENCE' ? 'var(--bg-card)' : 'transparent', border: `1px solid ${activeMode === 'DEMO_SEQUENCE' ? 'var(--color-smoke)' : 'var(--border-subtle)'}`, borderRadius: '2px', color: activeMode === 'DEMO_SEQUENCE' ? 'var(--color-smoke)' : 'var(--text-secondary)', fontSize: '10px', fontFamily: 'var(--font-mono)', fontWeight: activeMode === 'DEMO_SEQUENCE' ? 600 : 400, cursor: 'pointer', display: 'flex', alignItems: 'center', gap: '6px' }}
            >
              <Play size={11} />
              <span>DEMO PLAYBACK</span>
            </button>

            {(activeMode === 'REAL_ANALYSIS' || activeMode === 'DEMO_SEQUENCE') && (
              <button
                onClick={() => { setActiveMode('SAMPLE_GRID'); setAnalysisResult(null); setErrorMessage(null); setSeqIsPlaying(false); clearTimeout(playTimerRef.current); }}
                style={{ padding: '4px 8px', backgroundColor: 'var(--bg-card)', border: '1px solid var(--border-main)', borderRadius: '2px', color: 'var(--text-secondary)', fontSize: '10px', fontFamily: 'var(--font-mono)', cursor: 'pointer' }}
              >
                SAMPLE SITES
              </button>
            )}

            <span className="demo-tag-subtle">
              {activeMode === 'REAL_ANALYSIS' ? 'REAL YOLO26n' : 'DEMO PLAYBACK'}
            </span>
          </div>
        </div>

        {/* SAMPLE GRID MODE */}
        {activeMode === 'SAMPLE_GRID' && (
          <div style={{ flex: 1, display: 'flex', flexDirection: 'column', gap: '8px', overflow: 'hidden' }}>

            {/* Quick-Run Toolbar */}
            <div style={{ padding: '6px 12px', backgroundColor: 'var(--bg-panel)', border: '1px solid var(--border-main)', borderRadius: 'var(--radius-panel)', display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
              <span style={{ fontSize: '10px', color: 'var(--text-secondary)', fontWeight: 600 }}>TRIGGER REAL YOLO26n ANALYSIS:</span>
              <div style={{ display: 'flex', gap: '6px' }}>
                {DEMO_SAMPLES.map((s) => (
                  <button
                    key={s.filename}
                    onClick={() => handleRunRealAnalysis(s.filename, s.ref)}
                    style={{ padding: '3px 8px', backgroundColor: 'var(--bg-card)', border: '1px solid var(--border-subtle)', borderRadius: '2px', color: 'var(--text-primary)', fontSize: '9px', fontFamily: 'var(--font-mono)', cursor: 'pointer' }}
                  >
                    ▶ {s.name} ({s.label})
                  </button>
                ))}
              </div>
            </div>

            {/* 4 Sample Cards Grid */}
            <div style={{ flex: 1, display: 'grid', gridTemplateColumns: '1fr 1fr', gridTemplateRows: '1fr 1fr', gap: '8px' }}>
              {DEMO_SAMPLES.map((sample) => {
                const isSelected = selectedSample && selectedSample.id === sample.id;
                return (
                  <div
                    key={sample.id}
                    onClick={() => setSelectedSample(sample)}
                    style={{ position: 'relative', backgroundColor: '#000', border: `2px solid ${isSelected ? 'var(--border-focus)' : 'var(--border-main)'}`, borderRadius: 'var(--radius-panel)', overflow: 'hidden', cursor: 'pointer', display: 'flex', flexDirection: 'column' }}
                  >
                    <div style={{ padding: '4px 8px', backgroundColor: 'rgba(24, 27, 25, 0.9)', borderBottom: '1px solid var(--border-subtle)', display: 'flex', alignItems: 'center', justifyContent: 'space-between', zIndex: 10 }}>
                      <span className="font-mono" style={{ fontSize: '10px', fontWeight: 600, color: 'var(--text-primary)' }}>
                        [{sample.id}] {sample.name} — {sample.label}
                      </span>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                        <span className="demo-tag-subtle" style={{ fontSize: '8px' }}>DEMO VISUAL INPUT</span>
                        <button
                          onClick={(e) => { e.stopPropagation(); handleRunRealAnalysis(sample.filename, sample.ref); }}
                          style={{ padding: '1px 5px', backgroundColor: 'var(--color-fire-bg)', border: '1px solid rgba(229, 57, 53, 0.4)', borderRadius: '2px', color: 'var(--color-fire)', fontSize: '8px', fontFamily: 'var(--font-mono)', cursor: 'pointer', fontWeight: 600 }}
                        >
                          RUN YOLO →
                        </button>
                      </div>
                    </div>
                    <div style={{ flex: 1, position: 'relative', overflow: 'hidden' }}>
                      <img src={sample.ref} alt={sample.name} style={{ width: '100%', height: '100%', objectFit: 'cover' }} />
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        )}

        {/* DEMO SEQUENCE MODE */}
        {activeMode === 'DEMO_SEQUENCE' && (
          <div style={{ flex: 1, display: 'flex', flexDirection: 'column', gap: '8px', overflow: 'hidden' }}>

            {/* Playback Controls */}
            <div style={{ padding: '8px 12px', backgroundColor: 'var(--bg-panel)', border: '1px solid var(--border-main)', borderRadius: 'var(--radius-panel)', display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                <span className="demo-tag-subtle" style={{ fontSize: '9px' }}>DEMO PLAYBACK • REAL YOLO26n</span>
                <span className="font-mono" style={{ fontSize: '12px', fontWeight: 700, color: 'var(--text-primary)' }}>
                  SAMPLE {String(seqFrameIdx + 1).padStart(2, '0')} / {String(totalFrames).padStart(2, '0')}
                </span>
                <span style={{ fontSize: '11px', color: 'var(--text-secondary)' }}>
                  {currentSeqFrame.name} — {currentSeqFrame.label}
                </span>
              </div>

              <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                <button onClick={handleSeqReset} title="Reset" style={seqBtnStyle}>
                  <RefreshCw size={12} />
                </button>
                <button onClick={handleSeqPrev} disabled={seqFrameIdx === 0} title="Previous" style={{ ...seqBtnStyle, opacity: seqFrameIdx === 0 ? 0.4 : 1 }}>
                  <SkipBack size={12} />
                </button>
                <button
                  onClick={() => setSeqIsPlaying((p) => !p)}
                  style={{ ...seqBtnStyle, backgroundColor: seqIsPlaying ? 'var(--color-smoke-bg)' : 'var(--color-fire-bg)', borderColor: seqIsPlaying ? 'rgba(245,124,0,0.4)' : 'rgba(229,57,53,0.4)', color: seqIsPlaying ? 'var(--color-smoke)' : 'var(--color-fire)', padding: '4px 12px' }}
                >
                  {seqIsPlaying ? <Pause size={12} /> : <Play size={12} />}
                  <span style={{ marginLeft: '4px', fontFamily: 'var(--font-mono)', fontWeight: 600, fontSize: '10px' }}>{seqIsPlaying ? 'PAUSE' : 'PLAY'}</span>
                </button>
                <button onClick={handleSeqNext} disabled={seqFrameIdx === totalFrames - 1} title="Next" style={{ ...seqBtnStyle, opacity: seqFrameIdx === totalFrames - 1 ? 0.4 : 1 }}>
                  <SkipForward size={12} />
                </button>
              </div>
            </div>

            {/* Sequence Sample Strip */}
            <div style={{ display: 'flex', gap: '6px', padding: '0 2px', flexShrink: 0 }}>
              {DEMO_SAMPLES.map((sample, idx) => {
                const res = seqResults[idx];
                const isActive = idx === seqFrameIdx;
                const hasFire = res && res.detections && res.detections.some(d => d.class_id === 0);
                const hasSmoke = res && res.detections && res.detections.some(d => d.class_id === 1);
                return (
                  <button
                    key={sample.frame}
                    onClick={() => { setSeqIsPlaying(false); setSeqFrameIdx(idx); }}
                    style={{
                      flex: 1, padding: '5px 6px', backgroundColor: isActive ? 'var(--bg-card)' : 'var(--bg-panel)',
                      border: `1px solid ${isActive ? 'var(--border-focus)' : 'var(--border-subtle)'}`,
                      borderRadius: '2px', cursor: 'pointer', display: 'flex', flexDirection: 'column', alignItems: 'flex-start', gap: '2px'
                    }}
                  >
                    <span className="font-mono" style={{ fontSize: '8px', color: isActive ? 'var(--text-primary)' : 'var(--text-secondary)', fontWeight: isActive ? 700 : 400 }}>
                      S{String(idx + 1).padStart(2, '0')} {sample.name}
                    </span>
                    <span style={{ fontSize: '8px', color: hasFire ? 'var(--color-fire)' : hasSmoke ? 'var(--color-smoke)' : res ? 'var(--color-safe)' : 'var(--text-disabled)', fontWeight: 600 }}>
                      {res && res.error ? '⚠ ERR' : res ? (hasFire ? '● FIRE' : hasSmoke ? '● SMOKE' : '✓ CLEAR') : '○ PENDING'}
                    </span>
                  </button>
                );
              })}
            </div>

            {/* Main Display Frame */}
            <div style={{ flex: 1, backgroundColor: '#000', border: '1px solid var(--border-main)', borderRadius: 'var(--radius-panel)', position: 'relative', overflow: 'hidden', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>

              {seqIsAnalyzing && (
                <div style={{ position: 'absolute', inset: 0, backgroundColor: 'rgba(0,0,0,0.85)', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: '10px', zIndex: 100 }}>
                  <Loader2 size={24} color="var(--color-smoke)" className="spin" style={{ animation: 'spin 1s linear infinite' }} />
                  <div style={{ fontSize: '12px', fontWeight: 600, color: 'var(--text-primary)' }}>RUNNING REAL YOLO26n INFERENCE…</div>
                  <div className="font-mono" style={{ fontSize: '10px', color: 'var(--text-secondary)' }}>Processing {currentSeqFrame.name}</div>
                </div>
              )}

              <img src={currentSeqFrame.ref} alt={currentSeqFrame.name} style={{ width: '100%', height: '100%', objectFit: 'contain' }} />

              {/* Real Bounding Boxes Overlay */}
              {currentSeqResult && currentSeqResult.detections && currentSeqResult.detections.map((det, idx2) => {
                const isFire = det.class_id === 0 || det.class_name === 'fire';
                const imgW = currentSeqResult.detection_result?.image_width || currentSeqResult.image_width || 640;
                const imgH = currentSeqResult.detection_result?.image_height || currentSeqResult.image_height || 640;
                const left = (det.x1 / imgW) * 100;
                const top = (det.y1 / imgH) * 100;
                const width = ((det.x2 - det.x1) / imgW) * 100;
                const height = ((det.y2 - det.y1) / imgH) * 100;
                return (
                  <div
                    key={idx2}
                    style={{
                      position: 'absolute', left: `${left}%`, top: `${top}%`, width: `${width}%`, height: `${height}%`,
                      border: `2px solid ${isFire ? 'var(--color-fire)' : 'var(--color-smoke)'}`,
                      backgroundColor: isFire ? 'rgba(229, 57, 53, 0.15)' : 'rgba(245, 124, 0, 0.15)', borderRadius: '2px'
                    }}
                  >
                    <span style={{ position: 'absolute', top: '-18px', left: '-2px', backgroundColor: isFire ? 'var(--color-fire)' : 'var(--color-smoke)', color: '#fff', fontSize: '9px', fontFamily: 'var(--font-mono)', fontWeight: 700, padding: '1px 5px', borderRadius: '2px 2px 0 0' }}>
                      {det.class_name.toUpperCase()} {(det.confidence * 100).toFixed(1)}%
                    </span>
                  </div>
                );
              })}

              {currentSeqResult && !seqIsAnalyzing && (!currentSeqResult.detections || currentSeqResult.detections.length === 0) && (
                <div style={{ position: 'absolute', top: '16px', left: '50%', transform: 'translateX(-50%)', backgroundColor: 'rgba(67, 160, 71, 0.9)', color: '#fff', padding: '6px 14px', borderRadius: '2px', fontSize: '11px', fontFamily: 'var(--font-mono)', fontWeight: 700 }}>
                  ✓ NO FIRE/SMOKE DETECTION
                </div>
              )}

              <div style={{ position: 'absolute', top: '8px', left: '8px' }}>
                <span className="demo-tag-subtle" style={{ fontSize: '8px' }}>DEMO PLAYBACK</span>
              </div>
            </div>
          </div>
        )}

        {/* REAL ANALYSIS MODE */}
        {activeMode === 'REAL_ANALYSIS' && (
          <div style={{ flex: 1, backgroundColor: '#000', border: '1px solid var(--border-main)', borderRadius: 'var(--radius-panel)', position: 'relative', overflow: 'hidden', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>

            {isAnalyzing && (
              <div style={{ position: 'absolute', inset: 0, backgroundColor: 'rgba(0,0,0,0.85)', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: '10px', zIndex: 100 }}>
                <Loader2 size={24} color="var(--color-fire)" className="spin" style={{ animation: 'spin 1s linear infinite' }} />
                <div style={{ fontSize: '12px', fontWeight: 600, color: 'var(--text-primary)' }}>RUNNING REAL YOLO26n ANALYSIS…</div>
              </div>
            )}

            <img src={currentDisplayImage} alt="Real Analysis Input" style={{ width: '100%', height: '100%', objectFit: 'contain' }} />

            {analysisResult && analysisResult.detections && analysisResult.detections.map((det, idx) => {
              const isFire = det.class_id === 0 || det.class_name === 'fire';
              const w = analysisResult.detection_result?.image_width || analysisResult.image_width || 640;
              const h = analysisResult.detection_result?.image_height || analysisResult.image_height || 640;
              return (
                <div
                  key={idx}
                  style={{
                    position: 'absolute', left: `${(det.x1 / w) * 100}%`, top: `${(det.y1 / h) * 100}%`,
                    width: `${((det.x2 - det.x1) / w) * 100}%`, height: `${((det.y2 - det.y1) / h) * 100}%`,
                    border: `2px solid ${isFire ? 'var(--color-fire)' : 'var(--color-smoke)'}`,
                    backgroundColor: isFire ? 'rgba(229, 57, 53, 0.18)' : 'rgba(245, 124, 0, 0.18)', borderRadius: '2px'
                  }}
                >
                  <span style={{ position: 'absolute', top: '-18px', left: '-2px', backgroundColor: isFire ? 'var(--color-fire)' : 'var(--color-smoke)', color: '#fff', fontSize: '9px', fontFamily: 'var(--font-mono)', fontWeight: 700, padding: '1px 5px', borderRadius: '2px 2px 0 0' }}>
                    {det.class_name.toUpperCase()} {(det.confidence * 100).toFixed(1)}%
                  </span>
                </div>
              );
            })}

            {analysisResult && (!analysisResult.detections || analysisResult.detections.length === 0) && (
              <div style={{ position: 'absolute', top: '16px', left: '50%', transform: 'translateX(-50%)', backgroundColor: 'rgba(67, 160, 71, 0.9)', color: '#fff', padding: '6px 14px', borderRadius: '2px', fontSize: '11px', fontFamily: 'var(--font-mono)', fontWeight: 700 }}>
                ✓ NO FIRE/SMOKE DETECTION
              </div>
            )}
          </div>
        )}

      </div>

      {/* Inspector Panel */}
      <div className="ops-panel" style={{ width: '300px', padding: '12px', display: 'flex', flexDirection: 'column', gap: '10px', flexShrink: 0 }}>

        <div style={{ borderBottom: '1px solid var(--border-subtle)', paddingBottom: '6px', display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
          <span style={{ fontSize: '11px', fontWeight: 600, color: 'var(--text-primary)' }}>
            REAL YOLO26n RESULT
          </span>
          <span className="demo-tag-subtle" style={{ fontSize: '8px' }}>
            {activeMode === 'REAL_ANALYSIS' ? 'LIVE ANALYSIS' : 'DEMO PLAYBACK'}
          </span>
        </div>

        {errorMessage && (
          <div style={{ padding: '8px 10px', backgroundColor: 'rgba(229, 57, 53, 0.15)', border: '1px solid var(--color-fire)', borderRadius: '2px', color: 'var(--color-fire)', fontSize: '10px' }}>
            <div style={{ fontWeight: 700, marginBottom: '2px', display: 'flex', alignItems: 'center', gap: '4px' }}>
              <AlertCircle size={12} />
              <span>ANALYSIS ERROR</span>
            </div>
            <div>{errorMessage}</div>
          </div>
        )}

        {/* Active Result Metrics */}
        {activeResult ? (
          <ResultMetricsPanel result={activeResult} />
        ) : (
          <div style={{ color: 'var(--text-disabled)', fontSize: '11px', textAlign: 'center', padding: '30px 0' }}>
            Click "RUN YOLO" or select a sample image to execute real YOLO26n analysis.
          </div>
        )}

        {/* Model Specs Box */}
        <div style={{ padding: '8px', backgroundColor: 'var(--bg-card)', border: '1px solid var(--border-subtle)', borderRadius: '2px', marginTop: 'auto' }}>
          <span style={{ fontSize: '9px', color: 'var(--text-disabled)', fontWeight: 600, display: 'block', marginBottom: '4px' }}>
            CANONICAL YOLO26n MODEL
          </span>
          <div className="font-mono" style={{ fontSize: '9px', color: 'var(--text-secondary)', lineHeight: 1.5 }}>
            CHECKPOINT: yolo26n_dfire_best.pt<br />
            CLASSES: 0=fire, 1=smoke<br />
            RESOLUTION: 640 × 640<br />
            MODE: Real Neural Network
          </div>
        </div>

      </div>
    </div>
  );
}

function ResultMetricsPanel({ result }) {
  if (!result) return null;
  const severity = result.severity || 'LOW';
  const sevColor = getSeverityColor(severity);
  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
      <div style={{ padding: '8px 10px', backgroundColor: 'var(--bg-card)', border: '1px solid var(--border-subtle)', borderRadius: '2px' }}>
        <span style={{ fontSize: '9px', color: 'var(--text-disabled)', fontWeight: 600, display: 'block' }}>EVENT STATUS</span>
        <div style={{ fontSize: '13px', fontWeight: 700, color: result.fire_detected ? 'var(--color-fire)' : 'var(--color-safe)' }}>
          {result.status || (result.fire_detected ? 'CONFIRMED' : 'CLEAR')}
        </div>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '6px' }}>
        {[
          ['FIRE CONF', (result.fire_confidence * 100).toFixed(1) + '%', 'var(--color-fire)'],
          ['SMOKE CONF', (result.smoke_confidence * 100).toFixed(1) + '%', 'var(--color-smoke)'],
          ['RISK SCORE', (result.risk_score || 0) + ' / 100', sevColor],
          ['SEVERITY', severity, sevColor],
        ].map(([label, val, color]) => (
          <div key={label} style={{ padding: '5px 7px', backgroundColor: 'var(--bg-card)', border: '1px solid var(--border-subtle)', borderRadius: '2px' }}>
            <span style={{ fontSize: '8px', color: 'var(--text-disabled)', display: 'block' }}>{label}</span>
            <span className="font-mono" style={{ fontSize: '11px', fontWeight: 700, color }}>{val}</span>
          </div>
        ))}
      </div>

      <div style={{ padding: '5px 8px', backgroundColor: 'var(--bg-card)', border: '1px solid var(--border-subtle)', borderRadius: '2px', display: 'flex', justifyContent: 'space-between', fontSize: '10px' }}>
        <span style={{ color: 'var(--text-secondary)' }}>Inference Time:</span>
        <span className="font-mono" style={{ fontWeight: 600, color: 'var(--text-primary)' }}>
          {result.detection_result?.inference_time_ms || result.inference_time_ms || 0} ms
        </span>
      </div>
    </div>
  );
}

const seqBtnStyle = {
  padding: '4px 8px',
  backgroundColor: 'var(--bg-card)',
  border: '1px solid var(--border-main)',
  borderRadius: '2px',
  color: 'var(--text-primary)',
  cursor: 'pointer',
  display: 'flex',
  alignItems: 'center',
  gap: '4px'
};
