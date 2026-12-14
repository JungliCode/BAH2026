import React, { useEffect, useRef, useState } from 'react';
import './GridDashboard.css';
import { AlertTriangle, Activity, UploadCloud, Map, ImageIcon, Layers } from 'lucide-react';
import { useResilienceReport, useGatekeeperNodes, useSimulateNode } from '@/api/analysis.api';
import { useAppStore } from '@/store/appStore';
import { api } from '@/api/client';
import LocalImageCanvas from '@/components/tabs/map/LocalImageCanvas';
import LocalTourGuide from '@/components/LocalTourGuide';

export type LocalViewMode = 'original' | 'mask' | 'skeleton';

export interface LocalImageData {
  roadMaskB64: string | null;
  skeletonB64: string | null;
  originalImageUrl: string | null;
}

interface Props {
  onImageDataChange?: (data: LocalImageData) => void;
  selectedView: LocalViewMode;
  onViewChange: (view: LocalViewMode) => void;
}

export default function LocalImageDashboard({ onImageDataChange, selectedView, onViewChange }: Props) {
  const [sessionId, setSessionId] = useState<string>(`local_${Math.random().toString(36).substring(7)}`);
  const [isProcessing, setIsProcessing] = useState(false);
  const [logs, setLogs] = useState<string[]>([]);
  const [uploadedImage, setUploadedImage] = useState<string | null>(null);
  const [imageBounds, setImageBounds] = useState<[[number, number], [number, number]] | null>(null);
  const [roadMaskB64, setRoadMaskB64] = useState<string | null>(null);
  const [skeletonB64, setSkeletonB64] = useState<string | null>(null);

  // Reuse store for ablation mode (or we could use local state if we want strict isolation, but store works since tabs are mutually exclusive)
  const ablationMode = useAppStore(s => s.ablationMode);
  const setAblationMode = useAppStore(s => s.setAblationMode);
  const simulationResult = useAppStore(s => s.simulationResult);
  const setSimulationResult = useAppStore(s => s.setSimulationResult);
  const setAblationNode = useAppStore(s => s.setAblationNode);
  const setRoutingMode = useAppStore(s => s.setRoutingMode);

  const simulateMutation = useSimulateNode(sessionId);
  const [isSimulating, setIsSimulating] = useState(false);

  const [graphReady, setGraphReady] = useState(false);

  // Use session-aware queries — bbox=null means fetch ALL nodes (no geo filter)
  const { data: resilience } = useResilienceReport(sessionId, graphReady);
  const { data: gatekeeperData } = useGatekeeperNodes(3, null, graphReady, sessionId);

  const logsEndRef = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (logsEndRef.current) {
      logsEndRef.current.scrollIntoView({ behavior: 'smooth' });
    }
  }, [logs]);

  const processFile = async (file: File) => {
    const objectUrl = URL.createObjectURL(file);

    // Get image dimensions to set bounds
    const img = new Image();
    img.onload = () => {
      // Leaflet bounds are [[y1, x1], [y2, x2]]
      setImageBounds([[0, 0], [img.height, img.width]]);
    };
    img.src = objectUrl;

    setUploadedImage(objectUrl);
    setLogs([`Loaded image: ${file.name} (calculating dimensions...)`, 'Sending to FastAPI Backend...', 'Running Phase-2 SegFormer inference...']);
    setIsProcessing(true);

    const formData = new FormData();
    formData.append('file', file);
    formData.append('session_id', sessionId);

    try {
      const res = await api.post('/analysis/analyze-local-image', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
        timeout: 180_000,
      });
      const { message, road_mask_b64, skeleton_b64 } = res.data;
      setRoadMaskB64(road_mask_b64 || null);
      setSkeletonB64(skeleton_b64 || null);
      onImageDataChange?.({ roadMaskB64: road_mask_b64 || null, skeletonB64: skeleton_b64 || null, originalImageUrl: objectUrl });
      setGraphReady(true);
      setLogs(prev => [...prev, `SUCCESS: ${message}`, 'Constructing Cartesian Graph... Done.', 'Gatekeeper analysis running...']);
    } catch (err: any) {
      setLogs(prev => [...prev, `ERROR: ${err.message}`]);
    } finally {
      setIsProcessing(false);
    }
  };

  const handleFileUpload = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) processFile(file);
  };

  const handleLoadDemo = async () => {
    try {
      setLogs(['Fetching demo image...']);
      const res = await fetch('/demo_image.jpg');
      const blob = await res.blob();
      const file = new File([blob], "demo_image.jpg", { type: "image/jpeg" });
      processFile(file);
    } catch (err: any) {
      setLogs(prev => [...prev, `ERROR loading demo: ${err.message}`]);
    }
  };

  const handleAblateNode = (nodeId: string) => {
    if (isSimulating) return;
    setIsSimulating(true);
    setLogs(prev => [...prev, `Simulating removal of node ${nodeId.substring(0, 10)}...`]);
    simulateMutation.mutate(
      { node_id: nodeId, scenario: 'flood' },
      {
        onSuccess: (res) => {
          setSimulationResult(res);
          setLogs(prev => [...prev, `Ablation complete! Components: ${res.n_components_before} -> ${res.n_components_after}, Fiedler drop: ${(res.fiedler_drop * 100).toFixed(2)}%`]);
          setIsSimulating(false);
        },
        onError: (err) => {
          setLogs(prev => [...prev, `ERROR: Simulation failed — ${err.message}`]);
          setIsSimulating(false);
        }
      }
    );
  };

  const handleStressTest = () => {
    if (!gatekeeperData?.nodes?.length) return;
    setAblationMode(true);
  };

  const handleReset = () => {
    setSimulationResult(null);
    setAblationMode(false);
    setAblationNode(null);
    setRoutingMode(false);
  };

  const handleClearImage = () => {
    setUploadedImage(null);
    setImageBounds(null);
    setRoadMaskB64(null);
    setSkeletonB64(null);
    setLogs([]);
    setGraphReady(false);
    onViewChange('original');
    handleReset();
    setSessionId(`local_${Math.random().toString(36).substring(7)}`);
  };

  return (
    <div className="grid-dashboard">
      <LocalTourGuide />
      <div className="grid-main">
        {/* Left Column (Local Image Thumbnails) */}
        <div className="grid-left" style={{ overflowY: 'auto', paddingRight: '4px' }}>
          <div id="tour-local-views" style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
            {/* 1 ORIGINAL IMAGE */}
            <div
              style={{
                background: 'var(--bg-inset)', padding: '12px', borderRadius: '8px',
                cursor: 'pointer', border: selectedView === 'original' ? '2px solid var(--brand-blue)' : '1px solid var(--border-panel)',
                transition: 'border-color 0.2s', boxShadow: 'var(--shadow-sm)'
              }}
              onClick={() => onViewChange('original')}
            >
              <div style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '11px', color: 'var(--text-muted)', textTransform: 'uppercase', marginBottom: '10px', fontWeight: 600 }}>
                <Map size={12} color="var(--brand-blue)" />
                ① Original Image
              </div>
              {uploadedImage ? (
                <div style={{ position: 'relative', height: '100px', borderRadius: '6px', overflow: 'hidden', border: '1px solid var(--border-panel)' }}>
                  <img
                    src={uploadedImage}
                    alt="Original"
                    style={{ width: '100%', height: '100%', display: 'block', objectFit: 'cover', imageRendering: 'pixelated' }}
                  />
                  <div style={{ position: 'absolute', bottom: 0, left: 0, right: 0, background: 'linear-gradient(transparent, rgba(0,0,0,0.7))', padding: '4px 6px', fontSize: '9px', color: 'rgba(255,255,255,0.7)', fontFamily: 'monospace' }}>
                    Uploaded Image
                  </div>
                </div>
              ) : (
                <div style={{ height: '100px', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: '6px', border: '1px dashed var(--border-panel)', borderRadius: '6px', color: 'var(--text-muted)' }}>
                  <Map size={20} style={{ opacity: 0.3 }} />
                  <span style={{ fontSize: '10px' }}>Upload an image</span>
                </div>
              )}
            </div>

            {/* ② ROAD MASK */}
            <div
              style={{
                background: 'var(--bg-inset)', padding: '12px', borderRadius: '8px',
                cursor: 'pointer', border: selectedView === 'mask' ? '2px solid var(--brand-blue)' : '1px solid var(--border-panel)',
                transition: 'border-color 0.2s', boxShadow: 'var(--shadow-sm)'
              }}
              onClick={() => onViewChange('mask')}
            >
              <div style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '11px', color: 'var(--text-muted)', textTransform: 'uppercase', marginBottom: '10px', fontWeight: 600 }}>
                <ImageIcon size={12} color="var(--brand-blue)" />
                ② Road Mask
              </div>
              {roadMaskB64 ? (
                <div style={{ position: 'relative', height: '100px', borderRadius: '6px', overflow: 'hidden', border: '1px solid var(--border-panel)' }}>
                  <img
                    src={`data:image/png;base64,${roadMaskB64}`}
                    alt="Road Mask"
                    style={{ width: '100%', height: '100%', display: 'block', objectFit: 'cover', imageRendering: 'pixelated' }}
                  />
                  <div style={{ position: 'absolute', bottom: 0, left: 0, right: 0, background: 'linear-gradient(transparent, rgba(0,0,0,0.7))', padding: '4px 6px', fontSize: '9px', color: 'rgba(255,255,255,0.7)', fontFamily: 'monospace' }}>
                    SegFormer Binary Mask
                  </div>
                </div>
              ) : (
                <div style={{ height: '100px', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: '6px', border: '1px dashed var(--border-panel)', borderRadius: '6px', color: 'var(--text-muted)' }}>
                  <ImageIcon size={20} style={{ opacity: 0.3 }} />
                  <span style={{ fontSize: '10px' }}>Upload an image to see mask</span>
                </div>
              )}
            </div>

            {/* ③ SKELETON */}
            <div
              style={{
                background: 'var(--bg-inset)', padding: '12px', borderRadius: '8px',
                cursor: 'pointer', border: selectedView === 'skeleton' ? '2px solid var(--brand-blue)' : '1px solid var(--border-panel)',
                transition: 'border-color 0.2s', boxShadow: 'var(--shadow-sm)'
              }}
              onClick={() => onViewChange('skeleton')}
            >
              <div style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '11px', color: 'var(--text-muted)', textTransform: 'uppercase', marginBottom: '10px', fontWeight: 600 }}>
                <Layers size={12} color="var(--green)" />
                ③ Skeleton
              </div>
              {skeletonB64 ? (
                <div style={{ position: 'relative', height: '100px', borderRadius: '6px', overflow: 'hidden', border: '1px solid var(--border-panel)' }}>
                  <img
                    src={`data:image/png;base64,${skeletonB64}`}
                    alt="Road Skeleton"
                    style={{ width: '100%', height: '100%', display: 'block', objectFit: 'cover', imageRendering: 'pixelated' }}
                  />
                  <div style={{ position: 'absolute', bottom: 0, left: 0, right: 0, background: 'linear-gradient(transparent, rgba(0,0,0,0.7))', padding: '4px 6px', fontSize: '9px', color: 'rgba(255,255,255,0.7)', fontFamily: 'monospace' }}>
                    Morphological Skeleton
                  </div>
                </div>
              ) : (
                <div style={{ height: '100px', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: '6px', border: '1px dashed var(--border-panel)', borderRadius: '6px', color: 'var(--text-muted)' }}>
                  <Layers size={20} style={{ opacity: 0.3 }} />
                  <span style={{ fontSize: '10px' }}>Skeleton appears after analysis</span>
                </div>
              )}
            </div>
          </div>
        </div>

        {/* Center Map */}
        <div className="grid-center">
          <div id="tour-local-upload" className="widget-card map-widget">
            <div className="widget-header" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <span>Local Image Analysis</span>
              {uploadedImage && (
                <button 
                  onClick={handleClearImage}
                  style={{ background: 'rgba(239, 68, 68, 0.1)', border: '1px solid rgba(239, 68, 68, 0.3)', color: 'var(--red)', padding: '4px 10px', borderRadius: '4px', cursor: 'pointer', fontSize: '10px', textTransform: 'uppercase', fontWeight: 600, transition: 'all 0.2s' }}
                  onMouseOver={e => { e.currentTarget.style.background = 'rgba(239, 68, 68, 0.2)'; }}
                  onMouseOut={e => { e.currentTarget.style.background = 'rgba(239, 68, 68, 0.1)'; }}
                >
                  Clear Image
                </button>
              )}
            </div>
            <div className="map-container-inner" style={{ display: 'flex', flexDirection: 'column', position: 'relative', flex: 1, background: 'var(--bg-void)', alignItems: 'center', justifyContent: 'center' }}>

              {!uploadedImage ? (
                <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '16px' }}>
                  <label style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', border: '2px dashed var(--border-panel)', borderRadius: '12px', padding: '48px', cursor: 'pointer', color: 'var(--text-muted)' }}>
                    <UploadCloud size={48} style={{ marginBottom: '16px', color: 'var(--brand-blue)' }} />
                    <h3 style={{ margin: '0 0 8px 0', color: 'var(--text-primary)' }}>Upload Satellite Image</h3>
                    <p style={{ margin: 0, fontSize: '12px' }}>Drag and drop or click to browse (JPG/PNG)</p>
                    <input type="file" accept="image/png, image/jpeg" style={{ display: 'none' }} onChange={handleFileUpload} />
                  </label>
                  <button 
                    onClick={handleLoadDemo} 
                    style={{ background: 'transparent', border: '1px solid var(--brand-blue)', color: 'var(--brand-blue)', padding: '8px 16px', borderRadius: '4px', cursor: 'pointer', fontWeight: 600, fontSize: '12px', transition: 'background 0.2s' }}
                    onMouseOver={e => e.currentTarget.style.background = 'rgba(14, 165, 233, 0.1)'}
                    onMouseOut={e => e.currentTarget.style.background = 'transparent'}
                  >
                    Or Load Demo Image
                  </button>
                </div>
              ) : (
                <div style={{ width: '100%', height: '100%', position: 'relative', overflow: 'hidden', background: '#fff' }}>
                  {imageBounds && (
                    <LocalImageCanvas
                      imageUrl={
                        selectedView === 'mask' && roadMaskB64 ? `data:image/png;base64,${roadMaskB64}` :
                          selectedView === 'skeleton' && skeletonB64 ? `data:image/png;base64,${skeletonB64}` :
                            uploadedImage!
                      }
                      bounds={imageBounds}
                      sessionId={sessionId}
                      graphReady={graphReady}
                      gatekeeperData={gatekeeperData}
                      onAblateNode={handleAblateNode}
                    />
                  )}
                  {((selectedView === 'mask' && !roadMaskB64) || (selectedView === 'skeleton' && !skeletonB64)) && (
                    <div style={{ position: 'absolute', top: 0, left: 0, right: 0, bottom: 0, display: 'flex', alignItems: 'center', justifyContent: 'center', color: 'var(--text-muted)' }}>
                      Processing...
                    </div>
                  )}
                </div>
              )}

            </div>
          </div>
        </div>

        {/* Right Column */}
        <div className="grid-right">

          <div id="tour-local-logs" className="widget-card" style={{ flex: 1, display: 'flex', flexDirection: 'column' }}>
            <div className="widget-header">LOCAL PROCESSING LOGS</div>
            <div className="widget-content" style={{ flex: 1, display: 'flex', flexDirection: 'column', gap: '8px' }}>
              <div style={{ padding: '8px', background: 'var(--bg-inset)', borderRadius: '4px', fontFamily: 'monospace', fontSize: '11px', color: 'var(--text-secondary)' }}>
                Status: <span style={{ color: isProcessing ? 'var(--brand-blue)' : (uploadedImage ? 'var(--green)' : 'var(--text-muted)'), fontWeight: 'bold' }}>{isProcessing ? 'RUNNING' : (uploadedImage ? 'SUCCESS' : 'IDLE')}</span>
              </div>

              <div style={{ flex: 1, background: 'var(--bg-void)', borderRadius: '4px', border: '1px solid var(--border-panel)', padding: '12px', overflowY: 'auto', fontFamily: 'monospace', fontSize: '11px', display: 'flex', flexDirection: 'column', gap: '6px' }}>
                {logs.length === 0 && !isProcessing && (
                  <div style={{ color: 'var(--text-muted)' }}>Upload an image to begin offline analysis...</div>
                )}

                {logs.map((log, i) => (
                  <div key={i} style={{ color: log.includes('ERROR') ? 'var(--red)' : log.includes('SUCCESS') ? 'var(--green)' : 'var(--text-secondary)' }}>
                    <span style={{ color: '#6b7280' }}>[{new Date().toLocaleTimeString()}]</span> {log}
                  </div>
                ))}

                {isProcessing && (
                  <div style={{ color: 'var(--brand-blue)', animation: 'pulse 1.5s infinite' }}>_</div>
                )}
                <div ref={logsEndRef} />
              </div>
            </div>
          </div>

          <div id="tour-local-stress-test" className="widget-card" style={{ flex: 1, display: 'flex', flexDirection: 'column' }}>
            <div className="widget-header" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <span>NETWORK STRESS TEST & RANKINGS</span>
              <Activity size={14} color="var(--brand-blue)" />
            </div>

            <div className="widget-content" style={{ flex: 1, overflowY: 'auto', paddingRight: '4px', display: 'flex', flexDirection: 'column', gap: '12px' }}>

              {!simulationResult ? (
                <button
                  onClick={ablationMode ? handleReset : handleStressTest}
                  disabled={isSimulating || isProcessing || !gatekeeperData?.nodes?.length}
                  style={{
                    width: '100%', padding: '10px',
                    background: isSimulating ? 'var(--bg-void)' : (ablationMode ? 'rgba(239, 68, 68, 0.1)' : (!gatekeeperData?.nodes?.length ? 'var(--bg-void)' : 'rgba(239, 68, 68, 0.1)')),
                    color: isSimulating ? 'var(--text-muted)' : (ablationMode ? 'var(--red)' : (!gatekeeperData?.nodes?.length ? 'var(--text-muted)' : 'var(--red)')),
                    border: isSimulating ? '1px solid var(--border-panel)' : (ablationMode ? '1px solid var(--red)' : (!gatekeeperData?.nodes?.length ? '1px solid var(--border-panel)' : '1px solid rgba(239, 68, 68, 0.3)')),
                    borderRadius: '6px', fontWeight: 600, fontSize: '12px', cursor: (isSimulating || !gatekeeperData?.nodes?.length) ? 'not-allowed' : 'pointer',
                    display: 'flex', justifyContent: 'center', alignItems: 'center', gap: '8px', transition: 'all 0.2s', flexShrink: 0
                  }}>
                  {isSimulating ? '⏳ Simulating Ablation...' : ablationMode ? (
                    <><AlertTriangle size={14} /> Click Node on Map to Ablate (Cancel)</>
                  ) : (
                    <><AlertTriangle size={14} /> Run Stress Test (Node Ablation)</>
                  )}
                </button>
              ) : (
                <div style={{ background: 'var(--bg-inset)', padding: '12px', borderRadius: '8px', border: '1px solid var(--red)', flexShrink: 0 }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '6px', color: 'var(--red)', marginBottom: '12px', fontWeight: 600, fontSize: '12px' }}>
                    <AlertTriangle size={14} /> Node Ablation Active
                  </div>

                  <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '4px' }}>
                    <span style={{ fontSize: '11px', color: 'var(--text-secondary)' }}>Baseline Connectivity (Components)</span>
                    <span style={{ fontSize: '11px', color: 'var(--text-primary)', fontWeight: 600 }}>{simulationResult.n_components_before}</span>
                  </div>
                  <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '4px' }}>
                    <span style={{ fontSize: '11px', color: 'var(--text-secondary)' }}>Post-Ablation Components</span>
                    <span style={{ fontSize: '11px', color: 'var(--red)', fontWeight: 700 }}>{simulationResult.n_components_after}</span>
                  </div>
                  <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '12px' }}>
                    <span style={{ fontSize: '11px', color: 'var(--text-secondary)' }}>Fiedler Eigenvalue Drop</span>
                    <span style={{ fontSize: '11px', color: 'var(--red)', fontWeight: 700 }}>{(simulationResult.fiedler_drop * 100).toFixed(2)}%</span>
                  </div>

                  <div style={{ height: '4px', background: 'var(--bg-void)', borderRadius: '2px', overflow: 'hidden', marginBottom: '8px' }}>
                    <div style={{ width: `${Math.min(100, Math.max(10, simulationResult.path_length_increase_pct))}%`, height: '100%', background: 'var(--red)' }} />
                  </div>
                  <div style={{ fontSize: '10px', color: 'var(--text-muted)', lineHeight: 1.4 }}>
                    Path lengths increased by {simulationResult.path_length_increase_pct.toFixed(1)}%.
                    {simulationResult.disconnected_nodes?.length > 0 ? ` ${simulationResult.disconnected_nodes.length} nodes fully disconnected.` : ' Network remains contiguous.'}
                  </div>

                  <button onClick={handleReset} style={{ width: '100%', marginTop: '12px', padding: '6px', background: 'var(--bg-void)', border: '1px solid var(--border-panel)', color: 'var(--text-primary)', borderRadius: '4px', fontSize: '11px', cursor: 'pointer', fontWeight: 600 }}>
                    Reset Simulation
                  </button>
                </div>
              )}

              <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                <div style={{ fontSize: '10px', color: 'var(--text-muted)', marginBottom: '4px' }}>Top 3 Critical Nodes Identified</div>
                {!gatekeeperData?.nodes?.length ? (
                  <div style={{ color: 'var(--text-muted)', fontSize: '11px', padding: '12px', textAlign: 'center' }}>
                    {graphReady ? 'Computing rankings...' : 'Upload an image to identify critical nodes.'}
                  </div>
                ) : (
                  gatekeeperData.nodes.map((node, i) => (
                    <div
                      key={node.node_id}
                      style={{ background: 'var(--bg-inset)', padding: '10px', borderRadius: '6px', borderLeft: i < 3 ? '3px solid var(--red)' : '3px solid var(--border-panel)', cursor: (isSimulating || !!simulationResult) ? 'default' : 'pointer', transition: 'background 0.2s', opacity: isSimulating ? 0.6 : 1 }}
                      onClick={() => !isSimulating && !simulationResult && handleAblateNode(node.node_id)}
                      title={simulationResult ? 'Reset simulation first' : isSimulating ? 'Simulation running...' : 'Click to ablate this node'}
                      onMouseOver={e => { if (!isSimulating && !simulationResult) e.currentTarget.style.background = 'var(--bg-card)'; }}
                      onMouseOut={e => e.currentTarget.style.background = 'var(--bg-inset)'}
                    >
                      <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '4px' }}>
                        <span style={{ fontSize: '12px', fontWeight: 'bold', color: 'var(--text-primary)' }}>Rank #{node.rank}</span>
                        <span style={{ fontSize: '10px', color: i < 3 ? 'var(--red)' : 'var(--text-muted)', fontWeight: 600 }}>{!simulationResult ? '⚡ Click to Ablate' : ''}</span>
                      </div>
                      <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '11px' }}>
                        <span style={{ color: 'var(--text-secondary)' }}>Centrality: <span style={{ color: 'var(--red)', fontWeight: 'bold' }}>{node.betweenness.toFixed(3)}</span></span>
                        <span style={{ color: 'var(--text-muted)', fontFamily: 'monospace', fontSize: '9px' }}>{node.node_id.substring(0, 10)}...</span>
                      </div>
                    </div>
                  ))
                )}
              </div>

            </div>
          </div>

        </div>
      </div>
    </div>
  );
}
